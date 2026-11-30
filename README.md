# DocuMind — Asistente Documental Inteligente

Pipeline de NLP que extrae información estructurada de tickets de soporte técnico usando un modelo servido localmente con Ollama. Claude actúa como modelo de referencia (ground truth y comparativa), no como motor de producción.

Proyecto FullStack · Empresa colaboradora: 4i Intelligent Insights.

> **Estado: proyecto cerrado (noviembre 2026).** Proyecto de fin de curso, mentorizado y desarrollado en equipo con la colaboración de 4i Intelligent Insights. Sin mantenimiento activo.
>
> **Reproducirlo:** el servidor Ollama del proyecto ya no está disponible. Instala [Ollama](https://ollama.com), ejecuta `ollama pull qwen2.5:14b-instruct-q4_K_M` y apunta `DOCUMIND_OLLAMA_URL` a tu instancia (`http://localhost:11434`). Los tests (`python -m pytest`) no necesitan servidor.
>
> **Licencia:** MIT (ver [`LICENSE`](LICENSE)). El modelo Qwen2.5-14B-Instruct se distribuye con su propia licencia (Apache-2.0).

---

## 1. Qué hace

Recibe tickets de soporte técnico sin estructurar (`.txt`, `.pdf`) desde una carpeta y devuelve, por cada uno, un JSON validado según el esquema del proyecto más un informe legible (Markdown). No es una web ni una API REST: el motor de razonamiento es el LLM.

Todos los tickets del repositorio (`data/`) son **sintéticos**: se redactaron para el proyecto y no contienen datos reales de clientes ni de la empresa colaboradora.

## 2. Arquitectura

| Componente | Elección |
| --- | --- |
| Modelo de producción | Qwen2.5-14B-Instruct Q4 (`qwen2.5:14b-instruct-q4_K_M`) — elegido en la Semana 1 y confirmado en la Semana 2 al re-medir con el prompt real de producción: mismo 100 % de JSON válido que el 32B, precisión equivalente (el 32B solo gana un ticket en `categoria`) y 2,0× más rápido (2,6 s vs 5,0 s). Sin gramática es además **más** fiable que el 32B: 10/10 frente a 9/10. Detalle en `documind.md` |
| Vía de salida estructurada | JSON Schema (`format` de Ollama) — elegida en la Semana 1 por su menor coste en tokens (≈ −46 % de entrada frente a tool calling en la primera llamada) |
| Servidor de inferencia | Ollama, servidor principal (Ryzen 7 5800X3D · RX 7900XTX 24GB · Linux/ROCm) |
| Nodo secundario | MacBook M2 Max (macOS · MLX/llama.cpp) — iteración y respaldo |
| Acceso remoto | Tailscale (red privada; puerto 11434 nunca expuesto a internet) |
| Modelo de referencia | Claude Sonnet 5, en Claude Desktop (no por API) — borrador del ground truth y referencia de la comparativa (sección 8) |

## 3. Esquema de extracción

El esquema vive en [`documind_schema.json`](documind_schema.json) (JSON Schema, draft 2020-12) y es la única fuente de verdad: el prompt, el validador y el modelo local lo leen de ahí. Cada ticket produce un objeto con **siete campos**, todos obligatorios, sin campos adicionales:

| Campo | Tipo | Valores / contenido |
| --- | --- | --- |
| `resumen` | texto | Síntesis del ticket en 1-2 frases, en tercera persona y con redacción propia |
| `categoria` | enum | `acceso`, `hardware`, `software`, `conexion`, `facturacion`, `consulta`, `otros` |
| `prioridad` | enum | `baja`, `media`, `alta`, `critica` |
| `producto` | texto | Producto, equipo o funcionalidad afectada |
| `accion` | texto | Acción que debería emprenderse |
| `sentimiento` | enum | `positivo`, `neutro`, `frustrado`, `hostil` |
| `meta` | objeto | `evidencia` (fragmento literal del ticket que justifica el problema o la petición) y `omitidos` (lista de campos que el ticket no permite deducir) |

Todos los valores se deducen del texto del ticket; no se inventan datos que no aparezcan en él. Las descripciones completas de cada campo, con sus criterios, están en el propio `documind_schema.json`.

Ejemplo (ticket `data/demo/tickets/demo_03.pdf`, ground truth en `data/demo/ground_truth/demo_03.json`):

```json
{
  "resumen": "El TPV de la tienda de Valencia rechaza todos los pagos con tarjeta con el error \"Terminal no disponible\" desde hace veinte minutos, solo se puede cobrar en efectivo y se están perdiendo ventas. Solicita una resolución inmediata",
  "categoria": "hardware",
  "prioridad": "critica",
  "producto": "TPV de la tienda de Valencia",
  "accion": "restablecer de inmediato el servicio de cobro con tarjeta del TPV",
  "sentimiento": "frustrado",
  "meta": {
    "evidencia": "el TPV de la tienda de Valencia rechaza todos los pagos con tarjeta con el error \"Terminal no disponible\"",
    "omitidos": []
  }
}
```
## 4. Instalación

Requisitos: **Python 3.13** (probado con 3.13.13 y 3.13.16), `git` y un servidor Ollama alcanzable con el modelo descargado. El servidor original del proyecto ya no está disponible; la forma más sencilla de reproducirlo es una instancia propia (ver más abajo). Para ejecutar el pipeline no hace falta GPU en la máquina cliente si el servidor está en otra máquina; en local, ten en cuenta que el modelo de 14B cuantizado necesita unos 10-12 GB de memoria.

```bash
git clone https://github.com/rodanies/DocuMind.git
cd DocuMind

python3 -m venv .venv
source .venv/bin/activate          # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Dependencias (`requirements.txt`): `pdfplumber` y `pdfminer.six` (lectura de PDF), `jsonschema` y `pydantic` (validación), `requests` (cliente HTTP de Ollama) y `pytest` (tests).

El cliente necesita saber a qué servidor y con qué modelo hablar. Se indica con dos variables de entorno; sin ellas el programa se detiene con un `ConfigError`:

```bash
export DOCUMIND_OLLAMA_URL=http://<host>:11434
export DOCUMIND_MODEL=qwen2.5:14b-instruct-q4_K_M
```

**Con Ollama en local:**

```bash
ollama pull qwen2.5:14b-instruct-q4_K_M
export DOCUMIND_OLLAMA_URL=http://localhost:11434
export DOCUMIND_MODEL=qwen2.5:14b-instruct-q4_K_M
```

`<host>` es la dirección del servidor Ollama, que tiene que ser alcanzable desde el cliente, en LAN o por VPN. El equipo usó Tailscale para trabajar en remoto (sección 7). El puerto 11434 no debe exponerse a internet, porque Ollama no tiene autenticación.

Las métricas de este README se midieron en el hardware de la sección 2; en otro equipo los tiempos serán distintos y, por la sección 7, el texto libre puede variar.

**Comprobación.** Los tests no usan servidor ni red, así que sirven para saber si la instalación es correcta:

```bash
python -m pytest
```

## 5. Uso

El pipeline procesa una carpeta de tickets (`.txt` y `.pdf`):

```bash
python src/batch_runner.py <carpeta> [--salida SALIDA] [--prompt PROMPT] [--max-reintentos N]
```

| Opción | Qué hace |
| --- | --- |
| `carpeta` | Carpeta con los tickets `.txt` / `.pdf` (obligatoria) |
| `--salida` | Carpeta donde se escriben los resultados (por defecto `output/lote`) |
| `--prompt` | Plantilla de prompt; por defecto la de producción (`prompts/extraccion_v1.txt`) |
| `--max-reintentos` | Reintentos máximos por ticket cuando la salida no es válida |

Ejemplos:

```bash
# Los 30 tickets del dataset
python src/batch_runner.py data/tickets --salida output/lote

# Los tickets de la demo (incluye un PDF)
python src/batch_runner.py data/demo/tickets --salida output/demo
```

En la carpeta de salida se escribe un `<ticket>.json` por cada ticket procesado: `ok` (JSON válido, también si hizo falta un reintento o la reparación) o `degradado` (válido, pero con un aviso de calidad o con la salida truncada), un `descartados.json` con la etapa, el motivo y la respuesta del modelo de los tickets que no se pudieron procesar, y un `resumen_lote.json` con los contadores del lote. El programa termina con código 0 si todo el lote se procesó, aunque haya descartes.

Con el lote procesado, el informe legible se genera a partir de la carpeta de salida:

```bash
python src/informe.py output/demo
```

El resultado se guarda por el nombre del fichero sin extensión: `ticket_01.txt` y `ticket_01.pdf` darían el mismo `ticket_01.json`. No pongas dos ficheros con el mismo nombre base en la carpeta.

*Aviso conocido:* el modelo local no suele asignar `prioridad: media`; tiende a subirla a `alta` (ver sección 8). Es una limitación medida, no un fallo de instalación.

## 6. Decisión de arquitectura

**El motor de producción es un modelo local (Qwen2.5-14B-Instruct Q4) servido con Ollama en hardware propio. Claude se usa solo como referencia para medir. Con un JSON siempre válido, el modelo local basta para estructurar los tickets, clasificarlos y citar la evidencia. No basta para graduar la prioridad: no distingue `media` de `alta`.**

### Por qué local

- **Los tickets no salen de la infraestructura del equipo en producción.** El servidor solo es accesible por Tailscale y el puerto 11434 no se expone a internet (sección 7).
- **Sin coste por llamada**, a unos 2,5 s por documento en una RX 7900XTX (2,73 s de media con reintentos incluidos en el lote de 30 del 4/10).
- **El 14B frente al 32B:** el mismo 100 % de JSON válido, una precisión equivalente y el doble de rápido (2,55 s frente a 5,01 s). Sin gramática, el 14B fue más fiable (10/10 frente a 9/10). Detalle en `documind.md`.
- **JSON Schema (`format`) frente a tool calling:** un 46 % menos de tokens de entrada en la misma llamada. Además, 0 JSON inválidos en todas las corridas de 30 tickets, también sin gramática, así que la alternativa no ha hecho falta.
- **El coste de ir en local es la capa de robustez**, que con una API comercial sería más fina: reparación de JSON, puerta de calidad (evidencia literal, acción no vacía), reintentos con corrección y estados `ok` / `degradado` / `descartado`. En el lote de 30 del 4/10: 30/30 `ok`, con 2 tickets recuperados por reintento.

### Dónde se apoya en Claude

Claude no procesa tickets en producción. Interviene en dos puntos, siempre fuera del pipeline:

1. **Borrador del ground truth.** Claude propuso una primera versión, que se revisó y corrigió a mano. La referencia es la versión revisada, no el borrador.
2. **Referencia de la comparativa.** Claude procesó los mismos 30 tickets con exactamente el mismo esquema y el mismo prompt que el modelo local (huella `aa21a8c0ad16`), para que la comparación mida el modelo y no las instrucciones.

### Qué dice la comparativa

Cifras completas y sesgos en la sección 8. Lo esencial:

| 30 tickets | Local (producción) | Claude |
| --- | --- | --- |
| JSON válido a la primera | 30/30 | 30/30 |
| `categoria` | 93,3 % | 100 % |
| `prioridad` | 76,7 % | 93,3 % |
| `sentimiento` | 80,0 % | 100 % |
| Evidencia literal | 29/30 | 30/30 |

- **La única diferencia sólida es `prioridad`.** Con tres variantes neutras del prompt, el modelo local cambia hasta 2 tickets en `prioridad` y hasta 3 en `sentimiento`; la distancia con Claude en `prioridad` supera ese margen, con al menos 3 tickets en todas las versiones. Con el prompt de producción, el modelo no devuelve `media` en ninguno de los 7 tickets que la tienen, y en un sondeo una descripción más estricta de `media` no lo corrigió.
- **La ventaja de Claude es una cota superior:** el ground truth partió de un borrador suyo.
- **Consecuencia práctica:** en una cola de soporte, una `alta` del modelo local puede ser una `media`. Los tickets `baja` y `critica` del dataset se aciertan todos (11/11 y 1/1), aunque una `baja` del modelo también puede ser una `media` (`ticket_29`).

## 7. Infraestructura — guía de reproducción del entorno

El montaje completo del nodo principal (Ubuntu 26.04 + ROCm + Ollama + Tailscale), con verificación, protocolo de benchmark, problemas frecuentes y arranque/recuperación, está en [`docs/nodo_principal_ubuntu_2604.md`](docs/nodo_principal_ubuntu_2604.md). El registro del entorno real está en `docs/entorno_nodo_principal.txt`.

Estado de verificación (Semana 1):

- El servidor respondía por Tailscale desde los equipos de Ángela y Antonio.
- Ángela ejecutó el runbook, con lo que el procedimiento no dependía solo de Daniel.

`num_ctx` = **4096**, mismo valor en el cliente y en el benchmark (Semana 2). El prompt más largo medido ocupa 1678 tokens con el esquema actual y la salida ronda los 200, así que con `num_predict = 1024` el techo son ~2700 y sobra margen; la guarda `truncado_sospechoso` avisa si un ticket nuevo se acerca al límite, y ese ticket queda como `degradado`, no como bueno. Hace falta: con `num_ctx = 512` el modelo vio 258 de los 1630 tokens del prompt de entonces y aun así devolvió un JSON conforme al esquema. No se sube a 8192 porque no hace falta, no por VRAM: el KV cache pasaría de 2,25 a 4,50 GiB (el coste por token se paga tres veces, una por slot de `OLLAMA_NUM_PARALLEL=3`) y aun así cabría en los 24 GB. Medición en el runbook, §7.1.

### Concordancia entre nodos (Semana 2)

El enunciado advierte que los dos nodos usan backends distintos (ROCm/HIP en el AMD, Metal/llama.cpp en el Mac) y que "la misma cuantización puede dar salidas ligeramente diferentes por precisión numérica". Medido: el mismo modelo (digest `7cdf5a0187d5`), el mismo prompt, los mismos 10 tickets, `temperature = 0` y `seed = 42` en ambos.

| Concordancia Mac vs AMD, modo forzado | Valor |
| --- | --- |
| `categoria` / `prioridad` / `sentimiento` | 1,00 / 1,00 / 1,00 |
| `producto` / `accion` / `resumen` | 0,90 / 0,60 / 0,30 |
| Salida idéntica carácter a carácter | 0,30 |
| Tiempo medio por ticket | 10,24 s en el Mac frente a 2,55 s en el AMD |

**Los campos que se puntúan coinciden al 100 %; el texto libre diverge en 7 de cada 10 tickets.** La precisión medida es idéntica en los dos nodos (`categoria` 0,90 · `prioridad` 0,80 · `sentimiento` 0,90) y también lo son la tasa de JSON válido (10/10) y la evidencia literal (9/10).

La asimetría es estructural: un enum es una elección entre pocas opciones discretas y una diferencia de precisión numérica rara vez cambia la ganadora, mientras que el texto libre encadena cientos de decisiones y basta con que una se resuelva distinto para que la frase entera cambie. "Rara vez" no es "nunca": en un ticket límite, un enum también puede cambiar.

`temperature = 0` y `seed = 42` garantizan la misma salida **con el servidor en las mismas condiciones**, no entre nodos y ni siquiera dentro de un nodo si cambia su estado: fijan el muestreo, no la aritmética del backend. En el propio AMD, cambiar `OLLAMA_NUM_PARALLEL` o recibir peticiones simultáneas cambió el `sentimiento` de un ticket (runbook, §7.1).

Consecuencias prácticas:

- Las métricas oficiales se generan en el AMD y **con el protocolo del runbook** (§7): `NUM_PARALLEL=1` y nadie más usando el servidor. Entre nodos, los enums coincidieron al 100 % en esta medición, pero no es una garantía (ver el párrafo anterior).
- Cualquier cifra sobre `resumen`, `producto` o `accion` debe indicar en qué nodo se generó.
- El Mac sirve de respaldo funcional —mismas decisiones, misma calidad— a cambio de multiplicar por cuatro el tiempo por documento.

*Limitación de esta medición:* el Mac corría Ollama 0.34.0 y el AMD 0.34.1. Ollama empaqueta su propio llama.cpp, así que la divergencia observada no se puede atribuir en exclusiva al backend sin igualar antes las versiones. Corridas: `benchmarks/results_qwen2.5_14b-instruct-q4_K_M_mac_20260920-2329.json` y su referencia `..._amd_20260920-2257.json`.

## 8. Métricas y comparativa local vs. referencia

**El modelo local devuelve JSON válido en los 30 tickets y acierta la categoría en 28 de 30. Donde se queda claramente por detrás de Claude es en `prioridad` (76,7 % frente a 93,3 %), y el fallo es sistemático: no devuelve `media` en ningún ticket. Acierta los 23 tickets `baja`, `alta` o `critica` y falla los 7 `media`.**

| Métrica (30 tickets) | Local, forzado (producción) | Local, libre (sin gramática) | Claude (referencia) |
| --- | --- | --- | --- |
| JSON válido a la primera | 30/30 | 30/30 | 30/30 |
| `categoria` | 93,3 % | 93,3 % | 100 % |
| `prioridad` | 76,7 % | 76,7 % | 93,3 % |
| `sentimiento` | 80,0 % | 76,7 % | 100 % |
| `resumen` / `producto` / `accion` (a ciegas) | 85,0 / 83,3 / 90,0 % | — | 95,0 / 98,3 / 95,0 % |
| Evidencia literal en el ticket | 29/30 | 29/30 | 30/30 |
| Tiempo medio por documento | 2,48 s (máx. 3,19 s) | 2,41 s | no medido (chat manual) |

**Condiciones.** Local: `qwen2.5:14b-instruct-q4_K_M` en el nodo AMD, con el protocolo del runbook (§7: `NUM_PARALLEL=1` y servidor en exclusiva), `temperature = 0`, `seed = 42`, el 28/9/2026. Corrida: `benchmarks/results_qwen2.5_14b-instruct-q4_K_M_amd_extraccion_v1_20260928-2105.json`. Referencia: Claude Sonnet 5 en Claude Desktop, un chat nuevo por ticket, el 28/9/2026 (`output/claude/`). Las dos partes reciben el mismo esquema y el mismo prompt (`prompts/extraccion_v1.txt`, huella `aa21a8c0ad16`). La tasa de JSON inválido es del 0 % en todas las columnas. La del modo forzado no dice nada, porque la gramática la garantiza. La que vale para comparar con Claude es la del modo libre. Los campos de texto libre se puntúan con el criterio de `docs/criterio_texto_libre.md` (1 / 0,5 / 0). El detalle, ticket a ticket, está en [`docs/comparacion_local_vs_claude.md`](docs/comparacion_local_vs_claude.md).

**Dónde basta el modelo local:** en la validez del JSON (también sin gramática), en `categoria` (falla dos agradecimientos, que clasifica como `consulta` en vez de `otros`), en `accion` y en la evidencia literal. Todo ello a unos 2,5 s por documento en hardware propio.

**Dónde no basta:**
- **`prioridad`.** El modelo local no usa el nivel `media`. De los 7 tickets `media` del dataset, sube 6 a `alta` y baja 1 a `baja`, mientras que acierta los 23 restantes. Para ordenar una cola de soporte, el nivel intermedio es justo el que importa. En la Semana 4, en un sondeo, se probó una descripción más estricta de `media` y no mejora (22/30 frente a 23/30 con el GT revisado): el modelo no aplica un criterio que ya está escrito. El detalle está en `documind.md`, en la sección de `prioridad: media`.
- **`sentimiento`.** Su 80 % coincide con lo que sacaría un modelo que respondiera siempre `neutro` (24 de los 30 tickets lo son). No es su caso: acierta 5 de los 6 tickets no neutros. Sus errores van en la dirección contraria, porque ve frustración en 5 tickets neutros.

**Revisión del ground truth (2/10/2026).** Los GT de los tickets 13, 20 y 27 estaban pendientes de revisión humana. El 13 y el 27 pasan de `media` a `alta` y el 20 se confirma en `media`. Las cifras de `prioridad` de esta tabla están recalculadas con ese GT sobre las mismas salidas, sin volver a ejecutar los modelos. Los ficheros de resultados originales del 28/9 conservan las cifras con el GT anterior (70,0 % en local y 86,7 % en Claude).

**Sensibilidad al prompt (4/10/2026).** Con el protocolo §7 la salida es determinista: el 4/10 la v1 se volvió a ejecutar y sus 60 salidas (30 tickets × 2 modos) salieron idénticas carácter a carácter a las del 28/9. Repetir una corrida no mide nada, así que se midieron tres variantes neutras del prompt. Cada una cambia una sola cosa respecto a la v1 y ninguna cambia lo que se pide:

| Modo forzado, 30 tickets | Huella | `categoria` | `prioridad` | `sentimiento` | Evidencia literal |
| --- | --- | --- | --- | --- | --- |
| v1 (producción) | `aa21a8c0ad16` | 93,3 % | 76,7 % | 80,0 % | 29/30 |
| Orden: la regla de `prioridad` y `sentimiento`, al final | `33ff44442fb0` | 93,3 % | 83,3 % | 80,0 % | 28/30 |
| Formato: viñetas en vez de números | `d78121a4fc2b` | 93,3 % | 76,7 % | 80,0 % | 29/30 |
| Paráfrasis: el mismo contenido con otras palabras | `d67081e114fb` | 93,3 % | 80,0 % | 76,7 % | 29/30 |

- **`categoria` no cambia en ningún ticket.** `prioridad` cambia en 2: el 21 pasa a `media` con la variante de orden, y el 28 con las de orden y paráfrasis, como dice el GT y `sentimiento` en 3 (el 05, el 18 y el 19, en las dos direcciones). Son siempre los mismos tickets límite. Los tres de `sentimiento` ya cambiaban entre los prompts v0 y v1 el 28/9.
- **Lo que mueve un prompt neutro no es una señal:** hasta 2 tickets en `prioridad` y hasta 3 en `sentimiento` (la paráfrasis, en modo forzado). En cambio, la distancia con Claude en `prioridad` supera ese margen: al menos 3 tickets con las cuatro versiones (de 3 a 5, también en modo libre).
- **No se adopta la variante de orden** aunque saque más en `prioridad`. Elegir un prompt por su resultado en el mismo conjunto con el que se evalúa sería ajustarlo a estos 30 tickets.

Corridas: `benchmarks/results_qwen2.5_14b-instruct-q4_K_M_amd_extraccion_v1*_20261004-*.json`. Para compararlas: `python benchmarks/benchmark_model.py --comparar <corridas>`.

**Cómo leer la ventaja de Claude.** Es una cota superior, no una medida limpia:
- **El ground truth partió de un borrador de Claude**, revisado a mano después. Se nota en las cifras: Claude saca un 100 % en `categoria` y `sentimiento`, y sus evidencias miden de media 15,8 palabras, frente a 16,9 en el ground truth y 28,6 en el modelo local.
- **La puntuación a ciegas lo es solo en parte.** Cada ticket aparece dos veces, y el estilo de Claude es el del ground truth.
- **Las condiciones no son iguales.** Claude corrió en una app con sus propias instrucciones de sistema, en una sola corrida y sin control de temperatura, mientras que el modelo local es determinista.
- **La muestra es pequeña.** Con 30 tickets, un ticket son 3,3 puntos porcentuales, así que diferencias de uno o dos tickets en un campo no son concluyentes. Las de `prioridad` (5 tickets) y la media de texto libre (unas 9 notas de 90) sí se sostienen.

**Lote completo por el pipeline (4/10/2026).** Los 30 tickets pasaron por `batch_runner.py` (lectura, modelo, reintento, validación pydantic) en la ventana de medición, con el servidor en exclusiva y `main` en `5d40a55`. Prompt v1, huella `aa21a8c0ad16`: la misma del benchmark y de la referencia de Claude. Resultado (`output/lote/resumen_lote.json`):

- 30 `ok`, 0 `degradado`, 0 descartados.
- 2 tickets reintentados (`ticket_09` y `ticket_23`), y los dos se recuperaron.
- Tiempo medio por ticket: 2,73 s, con reintentos incluidos (máx. 5,24 s). Lote completo: 81,9 s.
- Los 28 tickets que salieron bien a la primera tardaron 2,6 s de media. Esa cifra no es comparable con los 2,48 s del benchmark: aquella es la media de una sola llamada sobre los 30 tickets, y esta es la de los 28 que no necesitaron reintento.

`ok` significa JSON válido, conforme al esquema y sin avisos de calidad. No significa que el contenido sea correcto: en `prioridad` el lote da 17 `alta`, 12 `baja`, 1 `critica` y ninguna `media`, que es la limitación conocida de arriba.

**Lo que no se midió:** la precisión de este lote contra el ground truth no se recalculó. Las cifras de precisión de la tabla son las del benchmark del 28/9, con el mismo prompt y el mismo esquema.

El refinado del esquema de la Semana 3 y su efecto medido están en `documind.md`, "Semana 3: esquema v1 y medición oficial".

## 9. Estructura del repositorio

```text
documind/
├── src/            # Código del pipeline
├── data/           # Tickets sintéticos + ground truth revisado a mano
├── benchmarks/     # Benchmark 14B vs 32B y decisión de modelo
├── docs/           # Guía de infraestructura
└── tests/          # Tests de reparación y reintentos, sin GPU ni red
```

Los tests se lanzan desde la raíz con `python -m pytest` (110 tests, menos de un segundo). No necesitan el servidor: sustituyen Ollama por un servidor falso (`tests/servidor_falso.py`).

## 10. Equipo

| Rol | Persona | Responsabilidad |
| --- | --- | --- |
| A — Integración LLM e infraestructura | Daniel | Servidor de inferencia, cliente, salida estructurada, esquema |
| B — Pipeline y datos | Ángela | Ingesta, orquestación del lote, validación, informe |
| C — Prompts, pruebas y documentación | Antonio | Dataset, prompts, ground truth, casos de validación, README, demo |

## 11. Licencia

Código y documentación bajo licencia [MIT](LICENSE), © 2026 los autores del proyecto (sección 10). El modelo Qwen2.5-14B-Instruct no forma parte del repositorio y se rige por su propia licencia (Apache-2.0); las dependencias de `requirements.txt` conservan las suyas.

---

*Proyecto cerrado — última revisión: 30/11/2026. El contenido técnico y las mediciones corresponden al estado de la Semana 4 (6/10/2026).*