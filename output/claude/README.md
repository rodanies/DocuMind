# Salidas de referencia (Claude)

Salidas de Claude para los 30 tickets de `data/tickets/`, usadas como referencia en la comparación "local vs. Claude" (Semana 3).

## Condiciones de ejecución

| Elemento | Valor |
|---|---|
| Modelo | Claude Sonnet 5 (selector de la app) |
| Esfuerzo | Medio (igual en los 30) |
| Fecha | 2026-09-28 |
| Prompt | `prompts/extraccion_v1.txt` (congelado, el de main), campos insertados con `describir_campos` |
| Schema | `documind_schema.json` de main (incluye la descripción actual de `evidencia`, commit 632fbe8) |
| Hash del prompt | `aa21a8c0ad16` (`huella_prompt`), el mismo que la medición oficial del modelo local |
| Procedimiento | Un chat nuevo por ticket, fuera del proyecto "proyecto de fin de curso 4i" (sin documentos adjuntos) |
| Entrada | Prompt montado + ticket, pegado como adjunto "Texto pegado.txt" (igual en los 30) |
| Reintentos | Ninguno en esta tanda. Una primera tanda con el schema anterior a 632fbe8 se descartó y se repitió completa; sigue en el historial (commit b369ae5) |

## Limitaciones a tener en cuenta

- **Sin salida estructurada forzada.** El modelo local usa un schema como gramática vía Ollama (modo `forzado`); Claude en el chat no. La comparación de validez y calidad es justa frente al modo `libre` del benchmark, no frente al `forzado`.
- **Sesgo declarado.** El borrador del GT se generó con ayuda de Claude y se revisó a mano, así que la ventaja de Claude en la comparación es una cota superior.
- **Desbalance de `sentimiento`.** 24 de 30 tickets son `neutro`; la exactitud de ese campo apenas discrimina.
- **Puntuación a ciegas** de los campos de texto libre (resumen, producto, acción), según `docs/criterio_texto_libre.md`.
- **Claude corrió en Claude Desktop, no por API.** La aplicación añade sus propias
  instrucciones de sistema, y nuestro prompt iba como adjunto en el mensaje del
  usuario, no como system. Comprobado el 29/09/2026: las instrucciones personales
  para Claude estaban vacías y la memoria (buscar en chats anteriores y generar
  memoria) desactivada. Es una sola corrida y no se controla la temperatura,
  mientras que el modelo local es determinista (temperatura 0, seed 42).

## Validación de formato (sin juzgar contenido)

Comprobado en los 30 ficheros: JSON válido, siete campos, enums válidos, claves de `meta` correctas y `evidencia` literal en el texto del ticket. Sin incidencias.

Observación: en `ticket_24.json`, `omitidos` contiene `"producto"` aunque el campo tiene valor. Válido según el schema.

## Contenido

`ticket_01.json` … `ticket_30.json`: salida original de Claude, sin edición.
