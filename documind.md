# DocuMind — Asistente Documental Inteligente
 
**Extracción estructurada sobre tickets de soporte · Proyecto FullStack · Empresa colaboradora: 4i Intelligent Insights · NLP aplicado sin desarrollo web**
 
`⏱ 4 semanas` · `👥 3 personas` · `🐍 Python 3.11+` · `🖥 Inferencia local (Ollama)` · `🤖 Claude API como oráculo` · `📄 Salida estructurada` · `🚫 Sin web / sin API REST`
 
> **Versión 2 — adaptada.** Este documento sustituye al enunciado original. El cambio principal es de arquitectura: el motor de producción pasa a ser un **modelo local servido con Ollama sobre hardware propio**, y Claude conserva un papel acotado de **oráculo de referencia**. El registro completo de cambios está al final.
 
---
 
## 🎯 Objetivo del proyecto
 
Construir un pipeline de procesamiento de lenguaje natural que reciba **tickets de soporte técnico** sin estructura, los analice usando un LLM como motor de razonamiento, y devuelva información estructurada y verificable (JSON + informe legible).
 
El proyecto no es una web ni una API REST: la IA es el núcleo funcional, no un asistente pegado a un CRUD.
 
A esto se añade un segundo objetivo, propio de esta versión: **medir con criterio dónde un modelo local basta y dónde no**, comparándolo contra un modelo de referencia sobre el mismo dataset.
 
## 🏢 Por qué encaja con 4i
 
4i desarrolla sistemas conversacionales multimodales y soluciones NLP orientadas a fiabilidad, precisión y ausencia de sesgo. Este proyecto trabaja justo esa capa: extracción robusta de información con lenguaje natural, control de calidad de las salidas del modelo y despliegue sin dependencia de interfaz web.
 
La arquitectura local refuerza el encaje en lugar de debilitarlo. En vez de consumir una API cerrada, el equipo asume la ingeniería completa: servir el modelo, forzar el esquema, detectar los fallos y **cuantificar la degradación frente a un modelo de referencia**. Eso es exactamente criterio de ingeniería sobre LLMs, no consumo de una API.
 
---
 
## Alcance funcional
 
El sistema es una aplicación de línea de comandos / script orquestador que procesa un lote de tickets y produce resultados.
 
**Dominio fijado: tickets de soporte técnico.** No se amplía a otros dominios durante las 4 semanas.
 
### ✅ Incluido (núcleo)
 
- Ingesta de documentos (`.txt`, `.pdf`) desde una carpeta.
- Extracción de campos estructurados vía LLM local (entidades, resumen, categoría, prioridad, sentimiento…).
- Mecanismo de **salida estructurada forzada** (JSON Schema o tool calling) con la fiabilidad como criterio de elección.
- Validación de las salidas (esquema JSON, campos obligatorios).
- Generación de informe final (JSON + resumen en texto/Markdown).
- Batería de casos de prueba y evaluación de calidad.
- **Servidor de inferencia local compartido** accesible por los tres integrantes.
- **Comparativa local vs. modelo de referencia (Claude)** sobre una muestra del dataset.
### 🚫 Fuera de alcance
 
- Frontend web, Angular, HTML de interfaz.
- API REST / endpoints / Spring Boot.
- Base de datos relacional como protagonista (basta con ficheros o SQLite si acaso).
- Autenticación de usuarios, despliegue en producción, Docker complejo.
- Fine-tuning o entrenamiento de modelos propios.
- Cuantización propia de modelos: se usan cuantizaciones publicadas.
---
 
## Infraestructura
 
Dos nodos de inferencia, ambos administrados por **Daniel**.
 
| Nodo | Hardware | SO / backend | Papel |
|---|---|---|---|
| **Servidor principal** | Ryzen 7 5800X3D · 32 GB DDR4 · **RX 7900XTX 24 GB** | Linux · ROCm | Servidor Ollama del equipo. Corridas del lote completo y de las métricas oficiales. |
| **Nodo secundario** | MacBook (Apple Silicon, M2 Max) | macOS · MLX/llama.cpp | Iteración de Daniel y respaldo si el principal cae. |
 
**Acceso remoto: Tailscale.** Los tres integrantes acceden al servidor por la red privada. Ollama **no tiene autenticación integrada**, por lo que el puerto 11434 no se expone a internet bajo ninguna circunstancia.
 
Configuración del servidor:
 
```bash
export OLLAMA_HOST=0.0.0.0          # escuchar en la interfaz de red, no solo localhost
export OLLAMA_NUM_PARALLEL=3        # una petición simultánea por integrante
export OLLAMA_MAX_LOADED_MODELS=1   # un solo modelo cargado: clave para la consistencia
export OLLAMA_KEEP_ALIVE=30m        # evita recargar el modelo entre peticiones
```
 
### ⚠️ Dos advertencias que condicionan las métricas
 
1. **Mismo modelo y misma cuantización en ambos nodos.** Si un integrante mide con 14B y otro con 32B, la tabla de resultados estará midiendo hardware y modelos distintos, no calidad del pipeline.
2. **Los dos nodos usan backends distintos** (MLX/llama.cpp vs. ROCm/HIP). La misma cuantización puede dar salidas ligeramente diferentes por precisión numérica. Toda métrica publicada debe indicar en qué nodo se generó; por defecto, las oficiales se generan en el servidor AMD.
---
 
## Stack técnico
 
| Área | Herramienta | Notas |
|---|---|---|
| Lenguaje | Python 3.11+ | Sin frameworks web. Script + módulos. |
| Servidor de inferencia | **Ollama** | Servido sobre ROCm en Linux. Endpoint por variable de entorno, nunca hardcodeado. |
| Modelo | **Qwen2.5-14B-Instruct Q4** (`qwen2.5:14b-instruct-q4_K_M`) | **Decidido al cierre de la Semana 1.** Ver "Decisión de modelo" abajo. |
| Salida estructurada | **JSON Schema (`format` de Ollama)** | **Decidido al cierre de la Semana 1.** Ver "Decisión de la vía de salida estructurada" abajo. |
| Modelo de referencia | Claude API (Sonnet) | Solo ground truth y validación cruzada. No es motor de producción. |
| Red | Tailscale | Acceso privado entre los tres equipos. |
| Lectura PDF | `pdfplumber` / `pypdf` | Extracción de texto de los documentos de entrada. |
| Validación | `pydantic` v2 | Garantizar que la salida cumple el esquema. |
| Informe | Markdown → PDF (opcional) | Salida legible además del JSON. |
| Entorno | VS Code + venv | IDE universal del curso. |
 
### Criterio de elección del modelo (decisión al cierre de la Semana 1)
 
Sobre los mismos 3 tickets y el mismo prompt, se mide:
 
- **Tasa de JSON válido a la primera** (sin reintento ni reparación) — criterio dominante.
- **Precisión aparente** de los campos frente al resultado esperado escrito a mano.
- **Velocidad** (tokens/s y tiempo por documento) — importa porque determina cuántas iteraciones caben en 4 semanas.
Si 14B alcanza una fiabilidad suficiente, se elige 14B: la velocidad de iteración vale más que un margen pequeño de precisión.

### ✅ Decisión de modelo (cierre de la Semana 1): Qwen2.5-14B-Instruct Q4

Benchmark en el servidor AMD (`benchmarks/benchmark_model.py`), sobre los **10 tickets** con ground truth revisado a mano (más que los 3 del criterio original), mismo prompt y esquema, `temperature=0`, `seed=42`, modelo 100 % en GPU. Cifras del modo forzado (`format`), que es el de producción:

| | 14B (`7cdf5a0187d5`) | 32B (`9f13ba1299af`) |
|---|---|---|
| JSON válido a la primera | 10/10 | 10/10 |
| Precisión `categoria` / `prioridad` / `sentimiento` | 100 % / 90 % / 70 % | 100 % / 80 % / 70 % |
| Evidencia literal en el ticket | 9/10 | 8/10 |
| Tiempo medio por documento | 2,6 s | 4,7 s |
| Velocidad | 68,9 tok/s | 34,6 tok/s |

**Razonamiento.** El criterio dominante (JSON válido a la primera) empata al 100 % en ambos, así que no discrimina. En precisión, el 32B no mejora al 14B (con `n = 10`, una diferencia de un ticket son 10 puntos: no es una señal significativa, pero desde luego no favorece al 32B). En velocidad, el 14B es 1,8 veces más rápido. Aplicando la regla del propio criterio —*si el 14B alcanza fiabilidad suficiente, se elige el 14B*— se elige el **14B**.

**Limitaciones que conviene recordar.** El modo forzado deja de discriminar entre modelos porque la gramática restringe la sintaxis; por eso el benchmark mide también el modo libre (también 10/10 en ambos). `sentimiento` (70 %) es el campo más débil en los dos modelos: es el primero a vigilar en la Semana 3. Todas las cifras son del nodo AMD y con `num_ctx = 4096`, que es el valor fijado en la Semana 2.

> ⚠️ **Estas cifras quedaron invalidadas en la Semana 2.** El benchmark no medía el pipeline real: usaba su propio prompt (con el esquema JSON incrustado), otro endpoint y enviaba el esquema sin limpiar. La tabla de arriba se conserva porque es el dato con el que se tomó la decisión, no porque siga siendo válida. Las cifras vigentes están en "Re-medición de la Semana 2", más abajo.

### 🔁 Re-medición de la Semana 2 (prompt de producción)

Una vez el benchmark pasó a construir sus peticiones con las mismas piezas que `src/llm_client.py` (mismo prompt, mismo endpoint `/api/chat`, mismo esquema enviado como `format`, mismas opciones), se repitió la medición sobre los mismos 10 tickets y el mismo ground truth.

| Modo forzado (el de producción) | 14B | 32B |
|---|---|---|
| JSON válido a la primera | 10/10 | 10/10 |
| Precisión `categoria` / `prioridad` / `sentimiento` | 90 % / 80 % / 90 % | 100 % / 80 % / 90 % |
| Evidencia literal | 9/10 | 9/10 |
| Tiempo medio por documento | 2,55 s | 5,01 s |
| Velocidad | 69,1 tok/s | 34,6 tok/s |

| Modo libre (sin gramática) | 14B | 32B |
|---|---|---|
| JSON válido a la primera | 10/10 | 9/10 (1 `json_malformado`) |
| Evidencia literal | 9/10 | 8/10 |

**La decisión no cambia, y el argumento mejora.** En la Semana 1 el 14B ganaba por velocidad con la precisión empatada. Ahora se añade que, al quitarle la gramática, el 14B es **más** fiable que el 32B (10/10 frente a 9/10): el único fallo de parseo de todo el proyecto lo produjo el modelo grande, que se dejó la comilla de apertura de un valor. El 32B solo aventaja al 14B en un ticket de `categoria`, que con `n = 10` no es señal, y cuesta el doble de tiempo.

**Lo que sí se movió: `sentimiento` sube del 70 % al 90 %** en ambos modelos. El campo señalado como el más débil del proyecto lo era, en parte, por el prompt con el que se medía.

**Un fallo que la gramática tapaba.** Al re-medir salió que `describir_campos()` aplanaba los campos anidados a `meta.evidencia` y `meta.omitidos`, sin decir en ningún sitio que fueran un objeto. En modo libre el modelo obedecía al pie de la letra y devolvía claves de primer nivel llamadas literalmente `"meta.evidencia"`: 0/10 conformes al esquema. En producción no se notaba nunca porque `format` impone la estructura correcta. Corregido para que el prompt describa el anidamiento. La corrida que lo destapó es `benchmarks/results_qwen2.5_14b-instruct-q4_K_M_amd_20260920-2254.json`, que se conserva como evidencia y **no debe usarse como métrica**.

### ✅ Decisión de la vía de salida estructurada: JSON Schema (`format`)

Se usa el parámetro `format` de Ollama con el esquema del proyecto, no tool calling.

- **Coste en tokens.** En la primera llamada sobre `ticket_05` (mismo prompt, mismo modelo), `format` consumió 1.585 tokens de entrada frente a 2.928 con `tools`: unos 1.350 tokens menos (−46 %). Con `tools`, el esquema completo (con sus `description`) viaja además como definición de la herramienta, lo que explica probablemente la diferencia; no se ha medido por separado.
- **Fiabilidad.** Ambas vías devolvieron JSON válido y conforme al esquema en esa llamada, y `format` restringe la generación por gramática. La tasa de JSON válido no desempata entre vías (10/10 del 14B en el benchmark, también en modo libre).
- **Alcance de la evidencia.** La comparación de coste sale de **un solo ticket**; la de fiabilidad, del benchmark en modo forzado. Si en las Semanas 2-3 aparecieran fallos atribuibles a la gramática, se reabre la decisión con datos.

### 🔁 Semana 3: esquema v1 y medición oficial (30 tickets)

**El fallo de partida estaba en el esquema, no en el modelo.** La descripción de `meta.evidencia` pedía a la vez que el fragmento justificara categoría, prioridad y acción, y que fueran frases seguidas del ticket. En `ticket_01` y `ticket_20` lo que justifica cada cosa está en párrafos distintos, así que el modelo unía frases separadas y el reintento no lo arreglaba. La v1 del esquema pide **un único fragmento continuo que muestre el problema o la petición**, como ya hacía el ground truth. El tipo del campo no cambia. El prompt v1 (`prompts/extraccion_v1.txt`) solo cambia la regla 6, para que diga lo mismo.

Medición en el nodo AMD con el protocolo del runbook (§7), 30 tickets y el mismo ground truth. La línea base usa el esquema de la Semana 2, restaurado desde el tag `semana-2`:

| Modo | Métrica | Base: esquema S2 + prompt v0 | Esquema S3 + prompt v0 | Esquema S3 + prompt v1 |
|---|---|---|---|---|
| forzado | Evidencia literal | 27/30 | 29/30 | 29/30 |
| forzado | `categoria` / `prioridad` / `sentimiento` | 93 / 73 / 87 % | 93 / 70 / 80 % | 93 / 70 / 80 % |
| libre | Evidencia literal | 28/30 | 29/30 | 29/30 |
| libre | `categoria` / `prioridad` / `sentimiento` | 93 / 77 / 83 % | 93 / 73 / 80 % | 93 / 70 / 77 % |
| ambos | JSON válido a la primera · tiempo medio | 30/30 · ~2,5 s | 30/30 · ~2,5 s | 30/30 · ~2,4 s |

Huellas del prompt montado: `f687d56823d0`, `85c9ff408a4a` y `aa21a8c0ad16`. Corridas: `benchmarks/results_qwen2.5_14b-instruct-q4_K_M_amd_extraccion_v*_20260928-*.json`. En la columna central, "prompt v0" es la plantilla v0 con el esquema nuevo: el bloque de campos del prompt se genera desde el esquema, así que no es la v0 de la Semana 2.

- **El esquema v1 arregla la evidencia de `ticket_01` y `ticket_19`.** La de `ticket_20` salía bien también con el esquema anterior en estas condiciones: su fallo de la Semana 2 dependía de las condiciones del lote, con el servidor compartido. `ticket_09` falla en las tres corridas, porque une el asunto con una subordinada del cuerpo. Queda para la Semana 4.
- **La regla 6 del prompt v1 no cambia nada medible** respecto a la v0. Aun así la v1 pasa a producción: rinde igual y es la que se usó en la referencia de Claude, así que producción ejecuta lo que se ha medido.
- **Coste en los enums.** Frente a la línea base, con el prompt v1, hay 7 cambios contando los dos modos *(corregido en la Semana 4: aquí ponía 8)*. En todos, la base acertaba y el esquema nuevo falla, y siempre hacia más gravedad: `neutro` pasa a `frustrado` 4 veces (tickets 01, 05 y 18) y `media` a `alta` 3 veces (tickets 21 y 28). Con una sola corrida por configuración no se puede distinguir de la sensibilidad del modelo a cualquier cambio de prompt. *Medido en la Semana 4: es sobre todo esa sensibilidad (ver "Semana 4: medición del 4/10").*
- **Decisión: se mantiene el esquema v1.** Que la evidencia sea literal se comprueba de forma mecánica contra el ticket, así que un fallo ahí es un defecto del pipeline. Los enums dependen del criterio del modelo, y eso es lo que se compara con Claude, que recibe el mismo esquema. La comparación sigue siendo justa.

La comparativa con Claude está en el README, sección 8.

### ✅ Vía de salida estructurada (Semana 3): se mantiene `format`; la alternativa no se prueba

El enunciado pide probar la alternativa (tool calling) solo si la vía elegida no rinde. **No se ha dado el caso.** Hay 0 JSON inválidos en todas las corridas de la Semana 3: 30/30 en modo forzado y también en modo libre, sin gramática, con las tres configuraciones. No ha aparecido ningún fallo atribuible a la gramática, y tool calling costaba un 85 % más de tokens de entrada (Semana 1: 2.928 frente a 1.585). Se reabriría si los tickets nuevos de la demo produjeran fallos de estructura.

### ⚠️ Semana 4: `prioridad: media`, limitación conocida (se mantiene el esquema v1)

**El modelo local no devuelve `media` en ningún ticket.** En la medición oficial del 28/9 (esquema S3 y prompt v1, forzado y libre igual), recalculada con el ground truth revisado el 2/10, de los 7 tickets `media` sube 6 a `alta` y baja 1 (`ticket_29`) a `baja`; los otros 23 los acierta todos (76,7 %). Claude, con el mismo esquema y el mismo prompt, acierta 6 de los 7 `media` (28/30 en total).

El criterio ya está escrito en el esquema: "media: existe una alternativa". El fallo es que el modelo no lo aplica. En `ticket_05` ("la exportación a Excel sí funciona") y en `ticket_21` ("en Chrome funciona") la alternativa aparece literalmente, y aun así responde `alta`.

**Sondeo de una descripción v2 (1/10).** Se reescribió la descripción de `prioridad` con un orden de decisión explícito, una definición de plazo ("hoy o mañana"; "lo antes posible" no es un plazo) y la regla "si algo sí funciona, es `media`". El criterio de adopción se fijó antes de correr, con el ground truth de entonces (9 tickets `media`): acertar al menos 3 de los 9 y perder como mucho 1 acierto en los otros 21. Se corrieron la v1 y la v2 alternando en cada ticket, con el servidor en configuración normal. Es un indicio, no una medición oficial, aunque la v1 reprodujo exactamente la matriz del 28/9. Huellas del prompt montado: v1 `aa21a8c0ad16` (la de producción), v2 `d22c8580aa35`.

| | v1 | v2 |
|---|---|---|
| Total, GT del 1/10 | 21/30 | 24/30 |
| `media` acertados, GT del 1/10 (9) | 0 | 6 |
| Resto, GT del 1/10 (21) | 21 | 18: `ticket_04` y `ticket_08` pasan de `baja` a `media`, `ticket_25` de `alta` a `critica` |
| **Total, GT revisado el 2/10** | **23/30** | **22/30**: `ticket_13` y `ticket_27`, que la v2 pasaba a `media`, son `alta` |

**Decisión (1/10): no se adopta la v2 y se queda la v1.** La v2 mejoraba el total, pero no cumplía el criterio fijado, y la mejora no era robusta:
- Las regresiones en `baja` las provoca la propia regla nueva sobre cobros y solicitudes. Una duda sobre una factura que dice "No es urgente" pasa a `media`.
- `ticket_05` y `ticket_15` siguen en `alta` aunque la v2 lo excluye de forma explícita.
- Seguir retocando la descripción sobre estos 30 tickets sería ajustarla al mismo conjunto con el que se evalúa, y la demo es con tickets nuevos.

Con el ground truth revisado, la v2 queda por debajo de la v1, así que la decisión se confirma. Con la v1, la comparativa con Claude sigue siendo válida sin repetir su referencia.

**Lectura para el usuario del sistema:** en el modelo local, `alta` agrupa lo que el ground truth separa en `alta` y `media`. Los tickets `baja` y `critica` del ground truth los acierta todos (11/11 y 1/1), aunque una `baja` predicha puede ser una `media` (`ticket_29`). En `ticket_20` ("antes de fin de mes") los dos modelos dicen `alta`; el ground truth, revisado el 2/10, se mantiene en `media`.

### 🔁 Semana 4: medición del 4/10 (sensibilidad al prompt y lote completo)

Medición en el nodo AMD con el protocolo del runbook (§7), con el código congelado en `main` (`5d40a55`) y el ground truth revisado el 2/10.

**La salida es reproducible.** La v1 se volvió a ejecutar y sus 60 salidas (30 tickets × 2 modos) salieron idénticas carácter a carácter a las del 28/9: misma huella, mismo esquema, mismo digest del modelo y Ollama 0.34.1.

**Sensibilidad al prompt.** Como repetir una corrida no mide nada, se midieron tres variantes neutras de la v1. Cada una cambia una sola cosa: la regla de `prioridad` y `sentimiento` al final, viñetas en vez de números, o el mismo contenido con otras palabras (`prompts/extraccion_v1_*.txt`).

| Modo forzado, 30 tickets | Huella | `categoria` | `prioridad` | `sentimiento` | Evidencia literal |
|---|---|---|---|---|---|
| v1 (producción) | `aa21a8c0ad16` | 93,3 % | 76,7 % | 80,0 % | 29/30 |
| Orden | `33ff44442fb0` | 93,3 % | 83,3 % | 80,0 % | 28/30 |
| Formato | `d78121a4fc2b` | 93,3 % | 76,7 % | 80,0 % | 29/30 |
| Paráfrasis | `d67081e114fb` | 93,3 % | 80,0 % | 76,7 % | 29/30 |

- **`categoria` no cambia en ningún ticket.** En `prioridad` cambian el 21 (con la variante de orden) y el 28 (con orden y paráfrasis), los dos hacia `media`, como dice el GT. En `sentimiento` cambian el 05, el 18 y el 19, en las dos direcciones. En modo libre se mueven los mismos tickets, salvo el 21.
- **Respuesta a la pregunta de la Semana 3.** Los cambios del esquema S3 frente a la base de la Semana 2 tocaron 5 tickets: 01, 05 y 18 en `sentimiento`, y 21 y 28 en `prioridad`. Cuatro de los cinco (05, 18, 21 y 28) se mueven también con un prompt neutro. El coste que se atribuyó al esquema es, sobre todo, la sensibilidad del modelo en tickets límite, no un efecto propio del esquema. Que entonces fuera siempre hacia más gravedad no se puede separar del azar con 7 cambios; con las variantes neutras, `prioridad` se movió en sentido contrario.
- **Lo que mueve un prompt neutro no es una señal:** hasta 2 tickets en `prioridad` y hasta 3 en `sentimiento` (la paráfrasis, en modo forzado). La distancia con Claude en `prioridad` sí lo es: supera ese margen, con 3 a 5 tickets en las cuatro versiones y en los dos modos.
- **No se adopta la variante de orden** aunque saque más en `prioridad`: elegirla por su resultado en el mismo conjunto con el que se evalúa sería ajustar el prompt a estos 30 tickets.

**Evidencia de `ticket_09` y lote completo.** El reintento no corregía el 09: con su respuesta anterior en la conversación, el modelo la repetía carácter a carácter (anclaje), aunque el feedback le citara los dos trozos mal unidos. Desde `f0d3983`, el reintento ya no incluye la respuesta anterior y el feedback dice que el asunto y el cuerpo son partes separadas del ticket. El lote de 30 del 4/10 (`batch_runner.py`, en la misma ventana) da 30/30 `ok`, sin `degradado` ni descartes. Se reintentaron 2 tickets (el 09 y el 23) y se recuperaron los dos. El tiempo medio fue de 2,73 s por ticket, con la huella `aa21a8c0ad16`. El benchmark sigue en 29/30 de evidencia literal porque mide solo la primera llamada.

Corridas: `benchmarks/results_qwen2.5_14b-instruct-q4_K_M_amd_extraccion_v1*_20261004-*.json` (se comparan con `--comparar`) y `output/lote/`.

**Máquina limpia (6/10).** Se siguió solo el README en el Mac de Daniel, con un venv nuevo en Python 3.13.16 y sin cachés ni variables de entorno previas. Los 13 paquetes de `requirements.txt` se instalaron con la versión exacta. Un clon nuevo desde GitHub (`9b897c0`) pasa los 103 tests. Sobre los tickets de la demo, el lote da 6/6 `ok` (PDF incluido) e `informe.py` genera el informe. Lo único que el README no puede dar es la dirección del servidor, que depende de la red de cada uno; se aclaró que basta con que sea alcanzable desde el cliente. Linux y Windows están cubiertos por los entornos de desarrollo de Ángela y de Antonio.
 
---
 
## Reparto de roles
 
> **⚠️ Diseño pensado para nivelar el equipo.** El reparto aísla el núcleo crítico (integración LLM + salida estructurada) del trabajo periférico de alto valor y baja dependencia. Así el integrante de menor nivel aporta trabajo real y visible sin ser cuello de botella.
 
| Rol | Persona | Responsabilidad principal | Tareas |
|---|---|---|---|
| **A** — Integración LLM e infraestructura | **Daniel** | Núcleo: servidor de inferencia, cliente, salida estructurada, esquema. | Levantar Ollama+ROCm y exponerlo por Tailscale, benchmark de modelos, diseño del schema, llamadas al modelo, manejo de errores y reintentos, parseo y reparación de respuesta. |
| **B** — Pipeline y datos | **Ángela** | Ingesta, orquestación del lote, validación y generación de informe. | Lectura de carpeta, extracción de texto de PDFs, recorrido del lote, validación pydantic, informe final. |
| **C** — Prompts, pruebas y documentación | **Antonio** | Calidad del sistema y entregables de comunicación. | Dataset de tickets, diseño y ajuste de prompts, ground truth revisado a mano, casos de validación, medición de aciertos, README y guion de la demo. |
 
### 💡 Sobre el rol C
 
Es un rol ideal para aprender mucho sin bloquear a nadie: preparar los tickets de ejemplo, probar variantes de prompt y documentar cuáles funcionan mejor, y montar la demo. Aprende prompting real, criterio sobre LLMs y comunicación técnica. A medida que avance, puede asumir parte de la validación (rol B) en pareja.
 
En esta versión el rol C gana peso: es quien **produce la tabla comparativa local vs. Claude**, que es uno de los resultados más presentables del proyecto ante 4i.
 
### ⚠️ Riesgo de reparto a vigilar
 
Daniel concentra la integración LLM **y** la administración de los dos nodos. Es un punto único de fallo: si su semana se complica, el equipo entero se queda sin servidor. Mitigación mínima: dejar documentado el procedimiento de arranque del servidor en la Semana 1 (no en la 4) y que Ángela lo haya ejecutado al menos una vez.
 
---
 
## Planificación por semanas
 
### Semana 1 · Arranque, infraestructura y prueba de concepto
 
- **Todos** — Definir los campos a extraer del ticket. Pocos y bien elegidos: 6-8 como máximo.
- **Daniel (A)** — Instalar Linux + ROCm en el equipo AMD, levantar Ollama en modo servidor, exponerlo por Tailscale y **verificar que responde desde los equipos de Ángela y Antonio**.
- **Daniel (A)** — Benchmark 14B vs 32B sobre 3 tickets. **Decisión de modelo antes de cerrar la semana.**
- **Daniel (A)** — Primera llamada al modelo local que devuelva JSON válido conforme al esquema para un ticket.
- **Ángela (B)** — Lectura de un documento desde disco (`.txt` y `.pdf`).
- **Antonio (C)** — Reunir 8-10 tickets de ejemplo. Escribir **a mano** el resultado esperado de 2 de ellos.
> 🎯 **Hito:** procesar 1 ticket de principio a fin contra el servidor local, con el modelo ya elegido.
>
> ⏱ **Reservad medio día extra** para el setup de ROCm. Si va bien son 1-2 horas; si hay fricción de drivers puede comerse una jornada. Hacerlo el primer día, no la víspera del hito.
 
### Semana 2 · Pipeline en lote
 
- **Ángela (B)** — Recorrer una carpeta completa y procesar todos los tickets.
- **Daniel (A)** — Manejo de errores, reintentos y reparación de JSON malformado. Con modelo local esta capa es más gruesa que con una API comercial: presupuestad tiempo real para ella.
- **Antonio (C)** — Ajuste de prompts para mejorar precisión; ampliar el dataset a 20-30 tickets.
- **Antonio (C)** — Generar con Claude un **primer borrador del ground truth** del dataset y **revisarlo y corregirlo a mano**. El borrador automático no es la referencia: la referencia es la versión revisada por una persona.
> 🎯 **Hito:** lote completo procesado y JSON guardados + dataset con ground truth revisado.
 
### Semana 3 · Validación y calidad
 
- **Ángela (B)** — Validación con pydantic; descartar y registrar salidas inválidas.
- **Antonio (C)** — Batería de casos de prueba con resultado esperado; medir % de aciertos **por campo**.
- **Antonio (C)** — Pasar por Claude la misma muestra y construir la **tabla comparativa local vs. referencia**.
- **Daniel (A)** — Refinar schema y prompt según los fallos detectados; si la vía elegida de salida estructurada no rinde, probar la alternativa.
> 🎯 **Hito:** métrica de calidad sobre el dataset (precisión por campo, tasa de JSON inválido, tiempo por documento) **y** tabla local vs. referencia.
 
### Semana 4 · Informe, documentación y demo
 
- **Ángela (B)** — Generación del informe final (JSON + resumen legible).
- **Antonio (C)** — README completo, guion y ensayo de la demo.
- **Daniel (A)** — Limpieza de código, revisión final, pruebas de robustez. Verificar que el pipeline arranca en una máquina limpia siguiendo solo el README.
- **Todos** — Redactar la **sección de decisión de arquitectura** del README: por qué local, dónde se apoya en Claude, y qué dice la comparativa.
> 🎯 **Hito:** demo en vivo procesando tickets nuevos ante 4i.
 
---
 
## Entregables
 
| # | Entregable | Formato |
|---|---|---|
| 1 | Repositorio con el pipeline funcional | Git (código Python + requirements.txt) |
| 2 | Dataset de tickets de prueba **con ground truth revisado a mano** | Carpeta con ejemplos + fichero de resultados esperados |
| 3 | Salidas generadas (JSON + informe) | Ficheros de ejemplo |
| 4 | Batería de pruebas y métrica de calidad | Script + tabla de resultados |
| 5 | **Tabla comparativa: modelo local vs. modelo de referencia** | Tabla con precisión por campo, tasa de JSON inválido y tiempo por documento |
| 6 | Documentación técnica | `README.md`: instalación, uso, **decisión de arquitectura** y **guía de reproducción del entorno** (Ollama + ROCm + Tailscale) |
| 7 | Demo en vivo | Presentación ~10 min ante 4i |
 
---
 
## Criterios de evaluación
 
### Técnico (60%)
 
- Salida estructurada fiable, con la vía elegida justificada.
- Robustez del pipeline (errores, casos límite, reintentos, reparación de JSON).
- Validación real de las salidas.
- **Infraestructura de inferencia reproducible**: que otra persona pueda levantarla siguiendo la documentación.
- Calidad y organización del código.
### Producto y comunicación (40%)
 
- Métrica de calidad presentada con criterio.
- **Lectura honesta de la comparativa local vs. referencia**: dónde el modelo local basta y dónde no, dicho con datos.
- Claridad de la documentación.
- Demo convincente ante la empresa.
- Reparto equilibrado y aportación de todos.
---
 
## 🧭 Consejo para el equipo
 
Empezad por lo pequeño: un solo ticket de principio a fin en la Semana 1. La tentación es diseñar un esquema enorme; es preferible **pocos campos bien extraídos y verificados** que muchos campos poco fiables. La fiabilidad de la salida es exactamente lo que valora una empresa como 4i.
 
Y un añadido propio de esta versión: **no escondáis la degradación del modelo local, medidla**. Un informe que dice "en categoría acertamos el 94%, en prioridad el 71%, y aquí está por qué" vale más ante 4i que uno que afirma que todo funciona.
 
---
 
## 📋 Registro de cambios respecto al enunciado original
 
| Área | Original | Versión 2 |
|---|---|---|
| Motor LLM | Claude API (tool use) como motor de producción | Modelo local vía Ollama; Claude acotado a oráculo de referencia y borrador de ground truth |
| Dominio | A elegir entre tickets o actas | **Fijado: tickets de soporte técnico** |
| Infraestructura | No contemplada | Dos nodos (7900XTX/Linux/ROCm como principal, Mac como secundario), acceso por Tailscale |
| Salida estructurada | "Tool use / function calling" | Tool use **o** JSON Schema, eligiendo el más fiable con el modelo local y justificando la decisión |
| Semana 1 | Primera llamada a Claude + lectura de fichero | Se añade el montaje del servidor y el **benchmark 14B vs 32B con decisión de modelo** |
| Semana 2 | Ajuste de prompts y ampliación del dataset | Se añade la generación y **revisión manual** del ground truth |
| Semana 3 | % de aciertos | Se añade la **comparativa local vs. referencia** como tabla propia |
| Entregables | 6 | 7 — se añade la tabla comparativa; el README incorpora decisión de arquitectura y guía de entorno |
| Evaluación | 60/40 | Mismos pesos; se añade "infraestructura reproducible" (técnico) y "lectura honesta de la comparativa" (producto) |
| Fuera de alcance | — | Se añade explícitamente la cuantización propia de modelos |
 
**Decisiones cerradas en la Semana 1:** modelo (Qwen2.5-14B-Instruct Q4) y vía de salida estructurada (JSON Schema con `format`).

**Decisiones cerradas en la Semana 2:** `num_ctx = 4096`, el mismo valor en el cliente y en el benchmark. El prompt más largo ocupa 1630 tokens y la salida ronda los 200; con `num_predict = 1024` el techo son ~2650 tokens. La razón es que no hace falta más, no la VRAM: subir a 8192 duplicaría el KV cache (de 2,25 a 4,50 GiB con los tres slots de `OLLAMA_NUM_PARALLEL=3`), que aún cabría en la 7900XTX. Se reabre si algún ticket del dataset ampliado se acerca a los 3000 tokens de prompt. **Re-verificado con los 30 tickets:** el más largo sigue siendo `ticket_03` (612 caracteres; ninguno de los 20 nuevos lo supera), que ocupa 1630 tokens de prompt, y el lote completo se procesó sin que saltara la guarda de truncado. No se reabre. **Actualización (Semana 4):** con el esquema de la Semana 3, más largo en sus descripciones, el mismo ticket ocupa 1678 tokens (benchmarks del 28/9 y del 4/10) y el techo sube a ~2700. La decisión no cambia.

**Decisiones cerradas en las Semanas 3 y 4:** esquema v1 de siete campos (`documind_schema.json`, `schema_sha` `c3cd0cd06e9b`), prompt v1 en producción (huella `aa21a8c0ad16`), muestra de 30 tickets con ground truth revisado (el 2/10 en los tickets 13 y 27) y sin esquema v2 para `prioridad: media`.

**Decisiones aún abiertas:** ninguna para el hito de la Semana 4.
 
---
 
*Proyecto FullStack · Empresa colaboradora: 4i Intelligent Insights · Documento de enunciado adaptado — versión 2*