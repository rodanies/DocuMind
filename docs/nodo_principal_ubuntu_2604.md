# Montaje del nodo principal — Ubuntu 26.04 LTS + ROCm + Ollama + Tailscale

Nodo: Ryzen 7 5800X3D · 32 GB DDR4 · RX 7900XTX 24 GB (gfx1100, Navi 31).
Responsable: Daniel (rol A). Ejecutable por Ángela como mitigación del punto único de fallo.

Este documento acompaña al enunciado v3 (`documind.md`) y alimenta el entregable 6
("guía de reproducción del entorno").

---

## 0. Supuestos y decisiones

**Supuestos de montaje:**

- Ubuntu **26.04 LTS (Resolute Raccoon)**, instalación limpia, kernel de serie.
  Se usó la **instalación mínima**, así que faltan herramientas que una instalación
  normal trae: hay que instalar a mano `amd-smi` (§2), `nano` (§4) y `ufw` (§5.3).
  En 26.04 el driver `amdgpu` del kernel es suficiente: no hace falta DKMS ni el
  instalador externo de AMD, que era la principal fuente de fricción en 24.04.
- ROCm **7.1.0**, la versión que Canonical integró en el archivo de Ubuntu 26.04.
  Ollama exige ROCm v7 en Linux, así que 7.1 cumple el mínimo.
- La RX 7900XTX es **gfx1100**, arquitectura soportada oficialmente. No se usa
  `HSA_OVERRIDE_GFX_VERSION` en ningún punto (ver §8).

Las versiones realmente instaladas en el nodo se registran con §9, no aquí. En el
benchmark de la Semana 1 el servidor corría **Ollama 0.34.1**.

**Decidido:**

| Decisión | Valor | Dónde se justifica |
|---|---|---|
| Modelo | `qwen2.5:14b-instruct-q4_K_M` (digest `7cdf5a0187d5…`) | `documind.md`, "Decisión de modelo" |
| Exposición del servicio | `OLLAMA_HOST=0.0.0.0:11434` + firewall obligatorio (§5.3) | §4.1 |

**Abierto — corresponde al equipo:**

- Vía de salida estructurada (JSON Schema vs tool calling). §6.3 incluye un smoke
  test con `format` solo para verificar que el servidor responde, no como elección.
- `num_ctx` de producción. Los valores que hay hoy en `src/` son provisionales y no
  se usarán en las métricas finales.
- Tamaño de la muestra de la comparativa local vs. referencia.

---

## 1. Preparación del sistema

```bash
sudo apt update && sudo apt full-upgrade -y
sudo reboot
```

Tras el reinicio, confirmar hardware y kernel:

```bash
uname -r
lspci -nn | grep -i -E 'vga|display'    # debe salir Navi 31 [1002:744c]
```

Permisos de acceso a la GPU para tu usuario:

```bash
sudo usermod -aG render,video "$USER"
```

Cierra sesión y vuelve a entrar (o reinicia) para que los grupos apliquen.
Verifica con `id | grep -E 'render|video'`.

> Si el equipo tiene Secure Boot activo, en 26.04 no es un problema: el `amdgpu`
> del kernel viene firmado por Canonical. Solo daría guerra si alguien instala un
> módulo DKMS por su cuenta — no lo hagáis.

---

## 2. ROCm 7.1 desde el archivo de Ubuntu

```bash
sudo apt install -y rocm
```

Esto trae la suite completa (varios GB). Si el disco va justo, `rocm-hip-runtime`
cubre lo que Ollama necesita, pero para el proyecto es preferible la suite entera:
`rocminfo` y `amd-smi` se usan en todas las verificaciones y en el benchmark.

**`amd-smi` no viene con `rocm`**: el metapaquete no lo arrastra, hay que instalarlo
aparte (si no, §2.1 falla con `command not found`):

```bash
sudo apt install -y amd-smi
```

**No mezclar con `amdgpu-install`.** Si alguien ejecutó antes el instalador de AMD,
hay que purgarlo antes de instalar el paquete del archivo; las dos rutas ponen
librerías en sitios distintos (`/opt/rocm` vs rutas del sistema) y el conflicto se
manifiesta más tarde como fallos raros de HIP, no como un error de apt.

### 2.1 Verificación

```bash
which rocminfo                     # confirma dónde quedó instalado
rocminfo | grep -i gfx             # debe aparecer gfx1100
amd-smi static -g 0 | head -n 20
amd-smi monitor                    # Ctrl-C para salir
```

**Criterio de paso:** `rocminfo` lista `gfx1100` y `amd-smi` reporta ~24 GB de VRAM.
Si `rocminfo` no ve la GPU, casi siempre son los grupos `render`/`video` sin aplicar
(§1) o un reinicio pendiente. La versión exacta de ROCm se registra en §9.

---

## 3. Ollama

### 3.1 Instalación

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

El script detecta la GPU AMD e instala el backend ROCm además del binario. Deja el
servicio systemd `ollama` creado y arrancado, corriendo como usuario `ollama`.

Ruta manual equivalente, si preferís no ejecutar el script:

```bash
curl -fsSL https://ollama.com/download/ollama-linux-amd64.tar.zst | sudo tar x -C /usr
curl -fsSL https://ollama.com/download/ollama-linux-amd64-rocm.tar.zst | sudo tar x -C /usr
```

(La ruta manual no crea el servicio; habría que escribir la unit a mano.)

### 3.2 El usuario del servicio necesita la GPU

Paso que se olvida y provoca el fallo más común del montaje: Ollama corre como
usuario `ollama`, no como tú. Tus grupos no le sirven.

```bash
sudo usermod -aG render,video ollama
sudo systemctl restart ollama
```

### 3.3 Verificación básica

```bash
ollama -v
systemctl status ollama --no-pager
journalctl -u ollama -n 50 --no-pager | grep -i -E 'rocm|gpu|gfx'
```

En el log debe verse que ha encontrado la GPU AMD. Si aparece que no hay GPUs
compatibles y cae a CPU, ir a §8 antes de seguir.

---

## 4. Configuración del servicio

Las variables del enunciado (`OLLAMA_HOST`, `OLLAMA_NUM_PARALLEL`,
`OLLAMA_MAX_LOADED_MODELS`, `OLLAMA_KEEP_ALIVE`) **no tienen efecto como `export`** en
una shell: el demonio systemd no hereda tu entorno. Van en un override.

La instalación mínima no trae editor por defecto y `systemctl edit` falla sin uno.
Instalad `nano` antes:

```bash
sudo apt install -y nano
sudo systemctl edit ollama
```

Contenido (configuración de uso normal del equipo):

```ini
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
Environment="OLLAMA_NUM_PARALLEL=3"
Environment="OLLAMA_MAX_LOADED_MODELS=1"
Environment="OLLAMA_KEEP_ALIVE=30m"
```

Aplicar:

```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
systemctl show ollama --property=Environment    # comprobar que están las cuatro
```

**Ese último comando no es opcional.** Es la única prueba de que las corridas
oficiales se hicieron con la configuración que dice el enunciado.

### 4.1 `0.0.0.0` y `NUM_PARALLEL=3`

`0.0.0.0` escucha en **todas** las interfaces, no solo en la de Tailscale. El
enunciado exige que el 11434 no llegue a internet; con esta variable eso depende
enteramente del firewall de §5.3, que por tanto es **obligatorio**, no recomendable.

Se descartó la alternativa más estricta, `OLLAMA_HOST=<IP-tailscale>:11434`. Obliga
a que `tailscaled` arranque antes que `ollama` (`After=` y `Wants=tailscaled.service`
en el override) y a que la IP del tailnet no cambie. Es más segura por defecto, pero
más frágil ante reinicios, y eso pesa más en un nodo que Ángela debe poder levantar
sola.

`OLLAMA_NUM_PARALLEL=3` reserva KV cache para tres peticiones simultáneas. Con el 14B
Q4 (9.5 GB en VRAM) hay margen de sobra en 24 GB, así que es la configuración de uso
normal. Para medir se baja a `1` temporalmente (§7): con peticiones concurrentes los
tiempos por documento no son comparables.

---

## 5. Tailscale

### 5.1 Instalación

Ubuntu no distribuye Tailscale; hay que añadir su repositorio. El codename de
26.04 es `resolute`:

```bash
sudo apt install -y curl ca-certificates
sudo mkdir -p --mode=0755 /usr/share/keyrings

curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/resolute.noarmor.gpg \
  | sudo tee /usr/share/keyrings/tailscale-archive-keyring.gpg >/dev/null

curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/resolute.tailscale-keyring.list \
  | sudo tee /etc/apt/sources.list.d/tailscale.list

sudo apt update && sudo apt install -y tailscale
```

Usad `resolute`, no `lsb_release -cs` copiado de una guía vieja. Si en algún momento
actualizáis el SO desde otra versión, el actualizador de Ubuntu desactiva los
repositorios de terceros y deja el fichero apuntando al codename antiguo: hay que
rehacer estos dos `curl`.

### 5.2 Alta en el tailnet

```bash
sudo tailscale up
tailscale ip -4          # anotad esta IP: es el endpoint del equipo
tailscale status
```

La IP resultante (rango `100.x.y.z`) es el endpoint que usan los clientes. **Nunca
hardcodeada en el código ni en ficheros versionados.** Todos los clientes del proyecto
la leen de una única variable:

```bash
export DOCUMIND_OLLAMA_URL="http://<IP-tailscale>:11434"
```

`src/llm_client.py` y `src/primera_llamada.py` necesitan además `DOCUMIND_MODEL`.
`benchmarks/benchmark_model.py` recibe el modelo con `--model` y acepta `--host` para
sobrescribir la URL puntualmente.

No confundir con `OLLAMA_HOST`: esa es la variable **del servidor** (§4), que indica
en qué interfaz escucha Ollama. En los equipos cliente no se usa.

Recomendable, para que la IP no baile: fijarla como dirección estable en la consola
de Tailscale y usar además el nombre MagicDNS del host.

### 5.3 Firewall (obligatorio con `OLLAMA_HOST=0.0.0.0`)

La instalación mínima no incluye `ufw`; se instala primero:

```bash
sudo apt install -y ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow in on tailscale0 to any port 22 proto tcp
sudo ufw allow in on tailscale0 to any port 11434 proto tcp
sudo ufw enable
sudo ufw status verbose
```

Comprobación de que el puerto **no** está accesible desde la LAN: desde otro equipo
de la red local, fuera del tailnet, `curl` al 11434 de la IP LAN del servidor debe
dar timeout o conexión rechazada. Si responde, el firewall no está aplicando y el
montaje no cumple el enunciado.

---

## 6. Verificación de extremo a extremo

### 6.1 Que el modelo corre en GPU, no en CPU

```bash
ollama pull qwen2.5:14b-instruct-q4_K_M
ollama run qwen2.5:14b-instruct-q4_K_M "responde solo: ok"
ollama ps
```

`ollama ps` debe indicar **100% GPU**. Cualquier porcentaje de CPU significa que algo
no encajó en VRAM o que el backend ROCm no cargó. En paralelo, `amd-smi monitor` en
otra terminal debe mostrar uso de GPU y VRAM durante la generación.

Comprobad también que el digest coincide con el del benchmark (`7cdf5a0187d5…`):

```bash
curl -s localhost:11434/api/tags \
  | python3 -c "import sys,json; [print(m['name'], m['digest']) for m in json.load(sys.stdin)['models']]"
```

### 6.2 Desde los equipos de Ángela y Antonio

Requisito de la Semana 1: no basta con que funcione en el servidor.

```bash
export DOCUMIND_OLLAMA_URL="http://<IP-tailscale>:11434"
curl -s "$DOCUMIND_OLLAMA_URL/api/tags" | head
```

### 6.3 Smoke test de salida estructurada

Solo para confirmar que el servidor acepta el parámetro `format` y devuelve JSON.
No es el esquema del proyecto ni prejuzga la vía elegida.

```bash
curl -s "$DOCUMIND_OLLAMA_URL/api/generate" -d '{
  "model": "qwen2.5:14b-instruct-q4_K_M",
  "prompt": "El usuario no puede acceder al correo desde ayer. Es urgente.",
  "stream": false,
  "format": {
    "type": "object",
    "properties": {
      "categoria": {"type": "string"},
      "prioridad": {"type": "string", "enum": ["baja","media","alta"]}
    },
    "required": ["categoria","prioridad"]
  }
}' | python3 -c "import sys,json; print(json.loads(sys.stdin.read())['response'])"
```

Si esto devuelve un JSON parseable, el servidor está listo. La prueba completa con el
esquema del proyecto, desde la raíz del repositorio:

```bash
export DOCUMIND_MODEL=qwen2.5:14b-instruct-q4_K_M
python src/primera_llamada.py data/tickets/ticket_05.txt    # código de salida 0 = conforme
```

---

## 7. Protocolo de benchmark

El benchmark 14B vs 32B se ejecutó sobre los 10 tickets con ground truth; los
resultados están en `benchmarks/` y la decisión, en `documind.md`. Este
protocolo sigue vigente para cualquier corrida que vaya a publicarse: repetir
el 14B, comparar AMD vs Mac o medir tras un cambio de versión de ROCm u Ollama.

**Antes de medir:**

```bash
sudo systemctl edit ollama                        # OLLAMA_NUM_PARALLEL=1
sudo systemctl restart ollama
systemctl show ollama --property=Environment      # confirmar el 1
ollama stop qwen2.5:14b-instruct-q4_K_M           # partir de modelo recién cargado
```

Y nadie más usando el servidor mientras corre.

Estas condiciones no son solo por los tiempos: **la propia salida del modelo
depende del estado del servidor**. En la Semana 2, el mismo ticket con la misma
semilla dio un `sentimiento` distinto según `NUM_PARALLEL` y la carga del
momento (§7.1). Una corrida sin este protocolo no es una métrica.

**Medir** (desde la raíz del repositorio, en cualquier equipo del tailnet):

```bash
export DOCUMIND_OLLAMA_URL="http://<IP-tailscale>:11434"
python benchmarks/benchmark_model.py --model qwen2.5:14b-instruct-q4_K_M --nodo amd
```

El script ya hace lo que antes había que hacer a mano:

- Calienta el modelo con el ticket más largo, de modo que el tiempo de carga no cae
  en el primer ticket medido.
- Aborta si el modelo no está 100% en VRAM (spill a CPU) o si el prompt más largo no
  cabe en el contexto (Ollama truncaría sin avisar).
- Usa las mismas opciones de generación en todos los modelos y nodos, y registra la
  versión de Ollama, el digest y la VRAM en el JSON de resultados.
- Mide cada ticket en modo *forzado* (`format`) y *libre* (sin gramática).

**Después de medir:** devolver `OLLAMA_NUM_PARALLEL=3` en el override, reiniciar el
servicio y confirmar con `systemctl show`.

**Comparación AMD vs Mac** (advertencia 2 de `documind.md`, medida en la Semana 2;
resultados en el README, "Concordancia entre nodos"):

```bash
python benchmarks/benchmark_model.py --model qwen2.5:14b-instruct-q4_K_M --nodo mac \
  --host http://127.0.0.1:11434 \
  --referencia benchmarks/results_qwen2.5_14b-instruct-q4_K_M_amd_20260920-2257.json
```

En el Mac, Ollama tiene que arrancarse también con `OLLAMA_NUM_PARALLEL=1`. Si se
instaló con Homebrew y corre como servicio (`brew services`), se para con
`brew services stop ollama` y se lanza a mano con las variables delante.

**Recalcular precisión** tras corregir el ground truth, sin volver a llamar al modelo:

```bash
python benchmarks/benchmark_model.py --rescore benchmarks/results_<...>.json
```

### 7.1 Uso compartido con `NUM_PARALLEL=3` (medido en la Semana 2)

Con el servicio en su configuración normal y el 14B, desde el tailnet:

**VRAM.** 8,82 GiB con `NUM_PARALLEL=1` y 10,43 GiB con `NUM_PARALLEL=3`. La
diferencia (1,61 GiB) es casi exactamente el KV cache de los dos slots de más:
48 capas × 8 cabezas KV × 128 dimensiones × 2 (K y V) × 2 bytes = 192 KiB por
token, 768 MiB por slot de 4096 tokens, 1,50 GiB para dos slots. El resto son
búferes de cálculo. Subir `num_ctx` a 8192 llevaría el KV cache de 2,25 a
4,50 GiB: el doble, no el triple, y cabría en la tarjeta.

**Latencia y rendimiento.** Tres tickets seguidos: 8,55 s en total, ~2,6 s cada
uno. Los mismos tres a la vez: 6,09 s en total, pero ~5,7 s cada uno. Con tres
personas a la vez, cada una espera algo más del doble que si estuviera sola,
pero ninguna espera en cola a que acaben las demás, y el servidor procesa 1,4
veces más tickets por segundo. El modelo siguió al 100 % en VRAM.

**Reproducibilidad.** El mismo `ticket_01`, con `seed=42` y `temperature=0` y
una sola llamada cada vez:

| Condiciones | Salida | `sentimiento` |
|---|---|---|
| Benchmark (`NUM_PARALLEL=1`, servidor en exclusiva) | A | neutro |
| `NUM_PARALLEL=3`, petición sola | B | frustrado |
| `NUM_PARALLEL=3`, tres peticiones a la vez | C | neutro |
| `NUM_PARALLEL=3`, cuatro peticiones solas seguidas | D, D, D, D | frustrado |

En las mismas condiciones la salida se repite exacta (D, cuatro veces). Al
cambiar las condiciones cambia, y no solo en el texto libre: el ground truth de
`ticket_01` dice `neutro`, así que según cómo estuviera el servidor el mismo
ticket cuenta como acierto o como fallo. `seed` y `temperature` fijan el
muestreo, no la aritmética; el número de slots, las peticiones que se procesan
juntas y la caché de prefijos de Ollama sí la cambian.

Consecuencia práctica: **las métricas oficiales se miden solo con el protocolo
de §7.** Un lote normal, con el equipo usando el servidor, sirve para procesar
tickets, no para medir precisión.

*Limitación:* es un solo ticket y no separa los tres mecanismos. La salida B y
la D se obtuvieron ambas "solas" con `NUM_PARALLEL=3`, en momentos distintos, y
difieren; la explicación más probable es el estado de la caché de prefijos o
la carga de otro usuario en ese instante, pero no está medido.

---

## 8. Problemas frecuentes

**Ollama cae a CPU.**
Por orden de probabilidad: el usuario `ollama` no está en `render`/`video` (§3.2);
falta reiniciar tras añadir grupos; ROCm no instalado o instalado por la ruta de
`amdgpu-install` en conflicto con la del archivo. Diagnóstico:
`journalctl -u ollama -n 200 | grep -i -E 'rocm|gpu|library'`.

**No pongáis `HSA_OVERRIDE_GFX_VERSION`.**
Aparece en casi todas las guías de Ollama+AMD, pero es para GPUs *no* soportadas
oficialmente. La 7900XTX es gfx1100, soportada. Ponerlo aquí no arregla nada y puede
hacer que ROCm cargue kernels de otra arquitectura.

**`rocminfo` no encuentra agentes.**
Grupos sin aplicar, o `/dev/kfd` y `/dev/dri/renderD*` con permisos que tu usuario no
alcanza. `ls -l /dev/kfd /dev/dri/` y comprobar el grupo propietario.

**El modelo carga pero va lentísimo.**
Casi seguro spill a RAM. Confirmar con `ollama ps` y `amd-smi`. Con el 14B no debería
ocurrir; si ocurre, sospechad de otro modelo cargado (`OLLAMA_MAX_LOADED_MODELS` no
aplicado) o de un contexto muy grande por petición multiplicado por `NUM_PARALLEL`.

**`benchmark_model.py` aborta por spill.**
En el AMD, casi siempre `OLLAMA_NUM_PARALLEL=1` no está aplicado o falta el
`restart` (§7). No uséis `--ignorar-spill` en corridas que vayan a publicarse.

**Tras `apt upgrade` deja de funcionar.**
ROCm ahora se actualiza por apt como cualquier paquete, así que una actualización
puede cambiar la versión bajo vuestros pies. Si van a salir métricas oficiales esa
semana, registrad la versión antes y después (§9). Si algo se rompe, el sospechoso
número uno es un salto de versión de ROCm.

---

## 9. Registro del entorno (para las métricas y el README)

El enunciado exige que toda métrica publicada indique en qué nodo se generó. El JSON
del benchmark ya guarda la versión de Ollama, el digest y la VRAM, pero no el kernel,
ROCm ni la configuración del servicio. Volcad el estado del nodo, desde la raíz del
repositorio clonado en el servidor:

```bash
{
  echo "== fecha ==";      date -Is
  echo "== host ==";       hostnamectl | head -n 3
  echo "== kernel ==";     uname -r
  echo "== gpu ==";        rocminfo | grep -i gfx | head
  echo "== rocm ==";       apt list --installed 2>/dev/null | grep -i '^rocm'
  echo "== amd-smi ==";    amd-smi version
  echo "== ollama ==";     ollama -v
  echo "== modelos ==";    ollama list
  echo "== env ==";        systemctl show ollama --property=Environment
  echo "== tailscale ==";  tailscale version
} > docs/entorno-nodo-principal.txt
```

Ese fichero va al repositorio y se regenera cada vez que se publiquen métricas.

---

## 10. Arranque y recuperación

Procedimiento mínimo para levantar el nodo. Es la mitigación del punto único de
fallo que señala el enunciado.

```bash
# ¿está vivo?
systemctl status ollama --no-pager
systemctl status tailscaled --no-pager
tailscale status

# reinicio ordenado
sudo systemctl restart tailscaled
sudo systemctl restart ollama

# comprobación
curl -s http://localhost:11434/api/tags | head
ollama ps
systemctl show ollama --property=Environment    # NUM_PARALLEL=3 salvo benchmark en curso

# arranque automático tras corte de luz
sudo systemctl enable ollama tailscaled
```

Después, desde otro equipo del tailnet, repetir §6.2.

Si el nodo principal no vuelve, el respaldo es el MacBook de Daniel, que sirve el
mismo 14B. Recordad que usa otro backend (MLX/llama.cpp frente a ROCm/HIP) y que,
según el enunciado, las métricas oficiales se generan en el servidor AMD. Una
corrida de emergencia en el Mac se lanza con `--nodo mac` y se etiqueta como tal en
la tabla de resultados.
