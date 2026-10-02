# Comparación: modelo local vs. referencia (Claude)

**Fecha:** 29/09/2026 · **Autor:** Antonio (rol C)

**Actualización 2/10/2026:** revisado el ground truth de los tickets 13, 20 y 27 (el 13 y el 27 pasan de `media` a `alta`; el 20 se confirma en `media`). Las cifras de `prioridad` de este documento están recalculadas con ese GT sobre las mismas salidas. Las originales del 28/9 eran 86,7 % (Claude) y 70,0 % (local).

Comparación sobre los 30 tickets del dataset, con el prompt `extraccion_v1.txt` y el
`documind_schema.json` de main (hash `aa21a8c0ad16`, el mismo en ambos lados).

- **Modelo local:** `qwen2.5:14b-instruct-q4_K_M`, Ollama en ROCm, temperatura 0, seed 42,
  resultados de `benchmarks/results_qwen2.5_14b-instruct-q4_K_M_amd_extraccion_v1_20260928-2105.json`.
  Se usa el modo **forzado** (schema como gramática), que es el de producción.
- **Referencia:** Claude (Sonnet, ver `output/claude/README.md`) en Claude Desktop, un chat
  nuevo por ticket, sin schema forzado.

## Resultados

### Campos de lista cerrada (igualdad exacta con el ground truth, 30 tickets)

| Campo | Claude | Local (forzado) | Local (libre) |
|---|---|---|---|
| `categoria` | 30/30 (100 %) | 28/30 (93,3 %) | 28/30 (93,3 %) |
| `prioridad` | 28/30 (93,3 %) | 23/30 (76,7 %) | 23/30 (76,7 %) |
| `sentimiento` | 30/30 (100 %) | 24/30 (80,0 %) | 23/30 (76,7 %) |

Errores del local: `prioridad` sube a `alta` lo que el GT marca `media` (tickets 05, 07, 15,
20, 21, 28) y baja el 29 a `baja`; `sentimiento` marca `frustrado` donde el GT dice
`neutro` (01, 05, 11, 14, 15; en libre también el 18) y en el 03 pone `frustrado` en vez de
`hostil`; `categoria` confunde `otros` con `consulta` en los tickets 06 y 17. Claude falla solo `prioridad` en 20 (`alta` por `media`) y 25 (`critica` por `alta`).

### Campos de texto libre (puntuación a ciegas, criterio en `docs/criterio_texto_libre.md`)

| Campo | Claude | Local (forzado) |
|---|---|---|
| `resumen` | 95,0 % | 85,0 % |
| `producto` | 98,3 % | 83,3 % |
| `accion` | 95,0 % | 90,0 % |
| **Media** | **96,1 %** | **86,1 %** |

Distribución de notas (1 / 0,5 / 0) sobre 30 tickets: Claude `resumen` 28/1/1,
`producto` 29/1/0, `accion` 27/3/0; local `resumen` 23/5/2, `producto` 22/6/2, `accion` 25/4/1.
Con 30 tickets, un ticket pesa 3,3 puntos porcentuales, así que diferencias de uno o dos
tickets en un campo no son concluyentes. La diferencia global (unos 10 puntos de media)
equivale a unas 9 notas de 90 y es más difícil de atribuir al azar.

### Validez, calidad y tiempo

| Medida | Claude | Local (forzado) |
|---|---|---|
| JSON válido a la primera | 30/30 | 30/30 |
| `evidencia` literal en el ticket | 30/30 | 29/30 |
| Tiempo medio por ticket | no medido (chat manual) | 2,48 s (máx. 3,19 s) |

La validez de JSON **no es comparable**: el local va con schema forzado por gramática y Claude
no. Frente al modo `libre` del local (sin gramática) el resultado es también 30/30 y 29/30.

## Sesgos y límites

1. **El GT se generó con ayuda de Claude.** Los 30 borradores del GT los generó Claude y se
   revisaron a mano. Las cifras lo muestran: Claude saca 100 % en `categoria` y `sentimiento`,
   y sus `evidencia` miden de media 15,8 palabras (mediana 16), casi igual que las del GT
   (16,9; mediana 17,5), mientras que el local escribe 28,6 (mediana 27). La ventaja de
   Claude es, por tanto, una **cota superior** y no una medida limpia de calidad.
2. **`sentimiento` está desbalanceado:** 24 de 30 tickets son `neutro`, así que ese campo
   discrimina poco.
3. **Claude corrió en Claude Desktop, no por API.** La aplicación añade sus propias
   instrucciones de sistema y el prompt iba como adjunto, no como system. Preferencias
   personales vacías y memoria desactivada (comprobado el 29/09, ver `output/claude/README.md`). Una sola corrida,
   sin control de temperatura; el local es determinista.
4. **Muestra pequeña:** 30 tickets, una corrida por modelo.
5. **Puntuación de texto libre** hecha por una sola persona (Antonio) con el criterio
   congelado el 28/09 y 60 elementos mezclados sin etiquetar (orden aleatorio, semilla 42).
   Tras la primera pasada se revisaron cinco notas (elementos 02, 09, 17, 28 y 57, todas
   bajadas de 1 a 0,5) antes de conocer el resultado por modelo; se conservan las dos versiones
   en `puntuacion_ciega/`. Diferencia entre pasadas: media Claude 96,7 → 96,1, local
   88,3 → 86,1; el sentido del resultado no cambia.

## Material

`puntuacion_ciega/`: hoja de puntuación (primera pasada y revisada), documento mezclado,
clave de desmezclado y script generador.
