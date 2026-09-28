# Salidas de referencia (Claude)

Salidas de Claude para los 30 tickets de `data/tickets/`, usadas como referencia en la comparación "local vs. Claude" (Semana 3).

## Condiciones de ejecución

| Elemento | Valor |
|---|---|
| Modelo | Claude Sonnet 5 (selector de la app). **Pendiente de confirmar para el ticket 02** |
| Esfuerzo | Medio (igual en los 30) |
| Fecha | 2026-09-28 |
| Prompt | `prompts/extraccion_v1.txt` (congelado), hash `4410d40b6511` |
| Schema | `documind_schema.json` (versión detallada), campos insertados con `describir_campos` |
| Procedimiento | Un chat nuevo por ticket, fuera del proyecto "proyecto de fin de curso 4i" (sin documentos adjuntos) |
| Entrada | Prompt montado + ticket, pegado como adjunto "Texto pegado.txt" (igual en los 30) |
| Reintentos | Ninguno, salvo el ticket 01 (primer intento con otro modelo, descartado) y el ticket 02 (repetido tras usar por error otro modelo) |

## Limitaciones a tener en cuenta

- **Sin salida estructurada forzada.** El modelo local usa un schema como gramática vía Ollama; Claude en el chat no. Por eso la tasa de JSON válido **no es comparable** entre ambos.
- **Sesgo declarado.** El borrador del GT se generó con ayuda de Claude y se revisó a mano, así que la ventaja de Claude en la comparación es una cota superior.
- **Desbalance de `sentimiento`.** 24 de 30 tickets son `neutro`; la exactitud de ese campo apenas discrimina.
- **Puntuación a ciegas** de los campos de texto libre (resumen, producto, acción), según `docs/criterio_texto_libre.md`.

## Validación de formato (sin juzgar contenido)

Comprobado en los 30 ficheros: JSON válido, siete campos, enums válidos, claves de `meta` correctas y `evidencia` literal en el texto del ticket.

Incidencia registrada, sin corregir:
- `ticket_25.json`: `evidencia` no literal. Claude unió dos párrafos separados por una línea en blanco en el ticket original.

Observación: en `ticket_27.json`, `omitidos` contiene `"prioridad"` aunque el campo tiene valor. Válido según el schema.

## Contenido

`ticket_01.json` … `ticket_30.json`: salida original de Claude, sin edición.
