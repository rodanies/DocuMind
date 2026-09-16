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
| Modelo de producción | Qwen2.5-14B-Instruct Q4 (`qwen2.5:14b-instruct-q4_K_M`) — elegido en la Semana 1: mismo 100 % de JSON válido que el 32B, precisión no inferior y 1,8× más rápido (2,6 s vs 4,7 s por ticket). Detalle en `documind.md` |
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

Pendiente de decisión: `num_ctx`. El benchmark usó 4096 y el cliente (`src/llm_client.py`) usa 8192; se decide la próxima semana.

## 8. Métricas y comparativa local vs. referencia

`<TBD — Semana 3>`

## 9. Estructura del repositorio

```text
documind/
├── src/            # Código del pipeline
├── data/           # Tickets de ejemplo + ground truth revisado a mano
├── benchmarks/     # Benchmark 14B vs 32B y decisión de modelo
├── docs/           # Guía de infraestructura
└── tests/          # Batería de casos de prueba (Semana 3)
```

## 10. Equipo

| Rol | Persona | Responsabilidad |
| --- | --- | --- |
| A — Integración LLM e infraestructura | Daniel | Servidor de inferencia, cliente, salida estructurada, esquema |
| B — Pipeline y datos | Ángela | Ingesta, orquestación del lote, validación, informe |
| C — Prompts, pruebas y documentación | Antonio | Dataset, prompts, ground truth, casos de validación, README, demo |

---

*Documento vivo — última revisión: Semana 1.*
