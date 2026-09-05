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
| Modelo de producción | `<TBD — Qwen2.5-14B-Instruct Q4 o Qwen2.5-32B-Instruct Q4, decisión de cierre de Semana 1>` |
| Vía de salida estructurada | `<TBD — JSON Schema (format de Ollama) o tool calling>` |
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

`<TBD — levantar nodo principal y documentar proceso para mitigar PUF>`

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
