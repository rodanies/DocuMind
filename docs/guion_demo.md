# Guion de la demo — DocuMind (≈ 10 min)

Demo en directo ante 4i, **miércoles 7/10** (hito, presencial). El mismo guion sirve para la presentación final del **miércoles 14/10**. **Borrador de Antonio (rol C): el reparto de quién habla es una propuesta, hay que acordarlo entre los tres.** Las salidas que se citan son las del ensayo del 7/10 (`output/demo_ensayo/`). **Ensayo y demo con el servidor en exclusiva (`NUM_PARALLEL=1`): la salida es determinista y el directo repite el ensayo. Aun así no se promete ningún valor concreto de los enums: se enseña lo que salga en el ensayo.**

## Idea que queremos que se lleven

1. Un modelo local (Qwen2.5-14B, en hardware propio) extrae tickets estructurados en ~2,5 s por documento, con JSON siempre válido.
2. Lo medimos contra Claude como referencia, con sus sesgos declarados.
3. Sabemos dónde falla (`prioridad: media`) y lo enseñamos, no lo escondemos.

## Guion minuto a minuto

| Min | Bloque | Quién (propuesta) | Qué se hace / se dice |
| --- | --- | --- | --- |
| 0:00–1:00 | **Problema** | Antonio | Los tickets llegan en texto libre (`.txt`, `.pdf`). Queremos un JSON con siete campos (`resumen`, `categoria`, `prioridad`, `producto`, `accion`, `sentimiento`, `meta`) sin que nadie lo teclee. |
| 1:00–2:30 | **Arquitectura** | Daniel | Modelo local Qwen2.5-14B Q4 vía Ollama en el servidor AMD, acceso por Tailscale, nada sale a internet. Claude no es el motor: es la referencia con la que comparamos. Una frase sobre por qué 14B y no 32B (misma validez, 2× más rápido). |
| 2:30–5:30 | **Demo en directo** | Ángela lanza, Antonio comenta | Ver «Demo en directo» abajo. |
| 5:30–7:00 | **El caso honesto: `prioridad: media`** | Antonio | Ver «Caso `media`» abajo. |
| 7:00–8:30 | **Resultados de la semana 3** | Antonio | Tabla de abajo, con los sesgos dichos en voz alta. |
| 8:30–9:30 | **Límites y siguientes pasos** | Daniel | Lo que no se midió y lo que se probó: una descripción más estricta de `media` en el esquema no mejora el resultado (ver «Caso `media`»). |
| 9:30–10:00 | **Cierre y preguntas** | Todos | |

## Demo en directo (2:30–5:30)

Comandos (ya con el venv activo y las variables `DOCUMIND_OLLAMA_URL` y `DOCUMIND_MODEL` exportadas). **Justo antes de lanzar, se descarga el modelo:** con el servidor en exclusiva y el modelo recién cargado, el directo sale idéntico al ensayo, carácter a carácter (comprobado el 7/10: 6/6 salidas iguales). Si se lanza con el modelo ya cargado, cambia el texto de `accion` del primer ticket; los enums no.

```bash
curl http://<host>:11434/api/generate -d '{"model": "qwen2.5:14b-instruct-q4_K_M", "keep_alive": 0}'
python src/batch_runner.py data/demo/tickets --salida output/demo
python src/informe.py output/demo
```

Son 6 tickets, unos 20 s el lote (el primero tarda más porque incluye la carga del modelo). Salida del ensayo del 7/10, que es la que debe repetirse:

| Ticket | `categoria` | `prioridad` | `sentimiento` | Frente al ground truth |
| --- | --- | --- | --- | --- |
| `demo_01` | `acceso` | `alta` | `frustrado` | GT `media` y `neutro` |
| `demo_02` | `hardware` | `media` | `neutro` | GT `baja` |
| `demo_03` (PDF) | `hardware` | `critica` | `frustrado` | ✓ |
| `demo_04` | `facturacion` | `baja` | `neutro` | GT `media` |
| `demo_05` | `facturacion` | `baja` | `neutro` | GT `consulta` |
| `demo_06` | `software` | `media` | `frustrado` | GT `conexion`; `media` ✓ |

Después se abre `output/demo/` y se enseña:

1. `demo_03.pdf` → su JSON. Es el ticket que entra como PDF: se ve el PDF y el JSON al lado. Ticket urgente (TPV caído); en el ground truth es `critica`.
2. `demo_05.json` → una pregunta sin urgencia (licencias e importes del plan); en el ground truth es `consulta` · `baja`. **Mensaje:** «distingue una urgencia (`demo_03`) de una pregunta sin urgencia (`demo_05`)», es decir, el contraste está en `prioridad`. Si en el ensayo `demo_05` sale con otra categoría (por ejemplo `facturacion` en lugar de `consulta`), contarlo con naturalidad: pregunta por licencias e importes, así que es una confusión razonable; no se enseña como «distingue pregunta de incidencia». En el ensayo del 7/10 salió `facturacion`, así que se usa el contraste en `prioridad`.
3. `informe.md` → lo que se entrega: contadores del lote, prioridad por categoría, degradados, descartados y una tabla por ticket. Se abre ya desplazado hasta «Resumen del lote»: la cabecera lleva la dirección del servidor, que no se proyecta (tampoco en capturas).

Mostrar siempre el campo `meta.evidencia`: el fragmento literal del ticket que justifica la extracción. Es lo que permite comprobar que no se inventa nada.

## Caso `media` (5:30–7:00)

Los tickets `demo_01`, `demo_04` y `demo_06` tienen `prioridad: media` en el ground truth. En la medición oficial (30 tickets) el modelo local **no devolvió `media` en ninguno de los 7 tickets que la tenían**: subió 6 a `alta` y bajó 1 a `baja`. Eso es en los 30 tickets: **en la demo puede acertar alguno** (en la prueba del sábado acertó `demo_06`, y puso `media` en `demo_02`, cuyo ground truth es `baja`). No se dice «falla siempre»; se enseña lo que salga en el ensayo, frente al ground truth:

| Ticket | Ground truth | Salida del modelo local |
| --- | --- | --- |
| `demo_01` | `media` | `alta` |
| `demo_04` | `media` | `baja` |
| `demo_06` | `media` | `media` ✓ |

Qué decir: «en los 30 tickets falla de forma sistemática, y esto importa porque `media` es el nivel que ordena una cola de soporte. En un sondeo con una descripción más estricta de `media` no mejora (22/30 frente a 23/30 con el ground truth revisado): el modelo no aplica un criterio que ya está escrito». Si en el ensayo acierta alguno, decirlo igual y recordar que con 3 tickets no se concluye nada.

## Resultados de la semana 3 (7:00–8:30)

Los mismos 30 tickets, el mismo prompt (huella `aa21a8c0ad16`). Cifras de `prioridad` recalculadas con el GT revisado el 2/10 (tickets 13 y 27 pasan de `media` a `alta`), sobre las mismas salidas:

| Métrica | Local, forzado | Claude (referencia) |
| --- | --- | --- |
| JSON válido a la primera | 30/30 | 30/30 |
| `categoria` | 93,3 % | 100 % |
| `prioridad` | 76,7 % | 93,3 % |
| `sentimiento` | 80,0 % | 100 % |
| `resumen` / `producto` / `accion` (puntuación a ciegas) | 85,0 / 83,3 / 90,0 % | 95,0 / 98,3 / 95,0 % |
| Tiempo medio por documento | 2,48 s | no medido (chat manual) |

Decir siempre, junto a la tabla:

- El ground truth partió de un borrador de Claude, revisado a mano: la ventaja de Claude es una **cota superior**.
- Claude corrió en Claude Desktop, una sola vez, sin control de temperatura; el local es determinista.
- 30 tickets: un ticket son 3,3 puntos porcentuales. Lo sólido es `prioridad` (5 tickets de diferencia): en tres variantes neutras del prompt, `prioridad` se mueve hasta 2 tickets y `sentimiento` hasta 3, y la diferencia con Claude en `prioridad` (≥3 tickets) se mantiene en todas.

## Antes de la demo (lista de comprobación)

- [ ] Servidor AMD en exclusiva y Tailscale conectado en el portátil de la demo.
- [ ] Venv activado, variables `DOCUMIND_OLLAMA_URL` y `DOCUMIND_MODEL` exportadas (probar con un solo ticket).
- [ ] `python -m pytest` en verde.
- [x] Ensayo completo y salida guardada en `output/demo_ensayo/` (para el plan B), con su `informe.md`. Hecho el 7/10; la tabla de `media` y el ejemplo de `demo_05` salen de ahí.
- [ ] Descargar el modelo justo antes de lanzar el lote (ver «Demo en directo»).
- [ ] Al terminar, devolver el servidor a `NUM_PARALLEL=3` y avisar al grupo.
- [ ] Terminal con letra grande, un solo comando preparado para pegar.
- [ ] Este guion impreso o en el móvil.

## Si algo falla en directo

| Qué falla | Qué se hace |
| --- | --- |
| El servidor no responde (`ConfigError` o error de conexión) | Decir qué es. Cambiar a la salida guardada del ensayo (`output/demo_ensayo/`) y seguir contando. Si se puede, probar el nodo Mac (≈ 10 s por ticket, 1 o 2 tickets en vivo). |
| Va lento | Lanzar un solo ticket en directo (`demo_03`) y abrir los demás ya procesados del ensayo. |
| El PDF no se lee | Usar `data/demo/fuentes/demo_03.txt` (el mismo ticket en texto; está fuera de `data/demo/tickets/` para que no pise la salida del PDF) y decir que el lector de PDF es una de las etapas del pipeline y que aquí se ha aislado. |
| Un ticket sale `degradado` o descartado | No es un fallo: es el pipeline funcionando. Abrir `descartados.json` y enseñar etapa y motivo. |
| La salida difiere de lo esperado en un enum | Decirlo con naturalidad, comparar con el ground truth y enlazar con el bloque de límites. |
| Alguien pregunta algo que no sabemos | «No lo hemos medido»: ya hay un apartado en el README (sección 8, «Lo que no se midió»). |

## Pendiente de cerrar entre los tres

- Quién habla en cada bloque (la tabla es una propuesta).
- Si se enseña el nodo Mac como plan B en vivo o solo se menciona.
- No hay schema v2: los números de «Resultados» son los de v1 con el ground truth revisado.
- Formato del informe final (Ángela) para añadir un minuto de «qué se entrega».
