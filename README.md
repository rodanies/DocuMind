# DocuMind — Asistente Documental Inteligente

Pipeline de NLP que extrae información estructurada de tickets de soporte técnico usando un modelo servido localmente con Ollama. Claude actúa como modelo de referencia (ground truth y comparativa), no como motor de producción.

Proyecto FullStack · Empresa colaboradora: 4i Intelligent Insights.

> 📌 Este README se completa de forma incremental a lo largo de las 4 semanas. Las secciones marcadas `<TBD>` se rellenan cuando el equipo cierre la decisión correspondiente (ver `documind.md`, apartado "Decisiones aún abiertas").

---

## 1. Qué hace

Recibe tickets de soporte técnico sin estructurar (`.txt`, `.pdf`) desde una carpeta y devuelve, por cada uno, un JSON validado según el esquema del proyecto más un informe legible (Markdown). No es una web ni una API REST: el motor de razonamiento es el LLM.

## 2. Arquitectura

| Componente | Elección |
| --- | --- |
| Modelo de producción | Qwen2.5-14B-Instruct Q4 (`qwen2.5:14b-instruct-q4_K_M`) — elegido en la Semana 1 y confirmado en la Semana 2 al re-medir con el prompt real de producción: mismo 100 % de JSON válido que el 32B, precisión equivalente (el 32B solo gana un ticket en `categoria`) y 2,0× más rápido (2,6 s vs 5,0 s). Sin gramática es además **más** fiable que el 32B: 10/10 frente a 9/10. Detalle en `documind.md` |
| Vía de salida estructurada | JSON Schema (`format` de Ollama) — elegida en la Semana 1 por su menor coste en tokens (≈ −46 % de entrada frente a tool calling en la primera llamada) |
| Servidor de inferencia | Ollama, servidor principal (Ryzen 7 5800X3D · RX 7900XTX 24GB · Linux/ROCm) |
| Nodo secundario | MacBook M2 Max (macOS · MLX/llama.cpp) — iteración y respaldo |
| Acceso remoto | Tailscale (red privada; puerto 11434 nunca expuesto a internet) |
| Modelo de referencia | Claude API (Sonnet) — ground truth y validación cruzada |

## 3. Esquema de extracción

`<TBD – decidir en equipo el esquema JSON>`

## 4. Instalación

`<TBD — completar una vez se verifique que el pipeline en una máquina limpia>`

## 5. Uso

`<TBD — completar con las opciones reales una vez exista run_batch.py>`

## 6. Decisión de arquitectura

`<TBD — Semana 4>`

## 7. Infraestructura — guía de reproducción del entorno

El montaje completo del nodo principal (Ubuntu 26.04 + ROCm + Ollama + Tailscale), con verificación, protocolo de benchmark, problemas frecuentes y arranque/recuperación, está en [`docs/nodo_principal_ubuntu_2604.md`](docs/nodo_principal_ubuntu_2604.md). El registro del entorno real está en `docs/entorno_nodo_principal.txt`.

Estado de verificación (Semana 1):

- El servidor responde por Tailscale desde los equipos de Ángela y Antonio.
- Ángela ha ejecutado el runbook, con lo que el procedimiento ya no depende solo de Daniel.

`num_ctx` = **4096**, mismo valor en el cliente y en el benchmark (Semana 2). El prompt más largo medido ocupa 1630 tokens y la salida ronda los 200, así que con `num_predict = 1024` el techo son ~2650 y sobra margen; la guarda `truncado_sospechoso` avisa si un ticket nuevo se acerca al límite, y ese ticket queda como `degradado`, no como bueno. Hace falta: con `num_ctx = 512` el modelo vio 258 de 1630 tokens y aun así devolvió un JSON conforme al esquema. No se sube a 8192 porque no hace falta, no por VRAM: el KV cache pasaría de 2,25 a 4,50 GiB (el coste por token se paga tres veces, una por slot de `OLLAMA_NUM_PARALLEL=3`) y aun así cabría en los 24 GB. Medición en el runbook, §7.1.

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

`<TBD — Semana 3>`

## 9. Estructura del repositorio

```text
documind/
├── src/            # Código del pipeline
├── data/           # Tickets de ejemplo + ground truth revisado a mano
├── benchmarks/     # Benchmark 14B vs 32B y decisión de modelo
├── docs/           # Guía de infraestructura
└── tests/          # Tests de reparación y reintentos, sin GPU ni red
```

Los tests se lanzan desde la raíz con `python -m pytest` (41 tests, menos de un segundo). No necesitan el servidor: sustituyen Ollama por un servidor falso (`tests/servidor_falso.py`).

## 10. Equipo

| Rol | Persona | Responsabilidad |
| --- | --- | --- |
| A — Integración LLM e infraestructura | Daniel | Servidor de inferencia, cliente, salida estructurada, esquema |
| B — Pipeline y datos | Ángela | Ingesta, orquestación del lote, validación, informe |
| C — Prompts, pruebas y documentación | Antonio | Dataset, prompts, ground truth, casos de validación, README, demo |

---

*Documento vivo — última revisión: Semana 2.*
