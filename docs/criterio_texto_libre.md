# Criterio de puntuación de los campos de texto libre

**Proyecto:** DocuMind · **Autor:** Antonio (rol C) · **Fecha:** 26/09/2026
**Estado:** congelado antes de ejecutar ninguna medición de la Semana 3.

---

## 1. Por qué existe este documento

De los siete campos del esquema, cuatro se puntúan solos porque su valor sale de
una lista cerrada: `categoria`, `prioridad` y `sentimiento` son enums, y la validez
del JSON es un sí o un no. En esos casos la comparación con el ground truth es
igualdad exacta de cadenas y no admite interpretación.

Los otros tres campos —`resumen`, `producto` y `accion`— son texto redactado.
Dos respuestas correctas casi nunca coinciden carácter a carácter: "app móvil" y
"aplicación móvil" describen lo mismo, y dos resúmenes válidos del mismo ticket
pueden no compartir ni una frase. Puntuar por igualdad exacta daría un 0 % casi
garantizado y no mediría nada útil.

Por eso hace falta una regla escrita **antes** de ver los resultados. Si se define
después, cualquiera puede sospechar —con razón— que se ajustó para que el número
saliera como convenía.

Los campos de `meta` (`evidencia` y `omitidos`) no se puntúan como extracción: el
propio esquema los define como datos de depuración del pipeline. Su comprobación
se hace aparte (ver apartado 6).

---

## 2. Escala

Cada campo de texto libre se puntúa por ticket con uno de estos tres valores:

| Nota | Significado |
|---|---|
| **1** | Correcto. Dice lo mismo que el ground truth, aunque con otras palabras. |
| **0,5** | Parcial. Acierta el fondo pero se queda corto, se pasa de largo o incumple una regla de forma del esquema. |
| **0** | Incorrecto. Dice otra cosa, se inventa datos que no están en el ticket, o deja el campo vacío o de relleno. |

La precisión del campo es la **media de las 30 notas**, expresada en porcentaje.
Ejemplo: 22 unos, 5 medios y 3 ceros → (22 + 2,5) / 30 = **81,7 %**.

---

## 3. Regla por campo

### 3.1 `resumen`

El esquema pide: síntesis en 1-2 frases, en tercera persona, con redacción propia,
recogiendo qué ocurre y el dato que más condiciona la gestión (plazo, alcance o
impacto), sin saludos ni firmas.

- **1** — Recoge el problema y el dato que condiciona la gestión, en tercera persona.
- **0,5** — Recoge el problema pero le falta el dato que condiciona la gestión, o
  copia frases literales del ticket, o se va a la primera persona, o se alarga
  hasta convertirse en una transcripción.
- **0** — Describe otro problema, o añade información que no está en el ticket, o
  está vacío.

**Ejemplos (ticket 05 — exportación a PDF en blanco):**

| Respuesta | Nota | Por qué |
|---|---|---|
| "La exportación de informes a PDF desde el panel de analíticas genera archivos en blanco desde hace un par de días, al parecer tras la última actualización; la exportación a Excel funciona. El usuario necesita resolverlo pronto porque envía estos informes a su equipo cada semana" | 1 | Problema, matiz de la causa y plazo. Es el propio GT. |
| "El usuario no puede exportar informes a PDF porque salen en blanco" | 0,5 | Correcto pero se deja el plazo semanal y que Excel sí funciona. |
| "Cuando intento exportar cualquier informe a PDF, el archivo se descarga pero aparece en blanco" | 0,5 | Correcto de fondo, pero es copia literal y en primera persona. |
| "El usuario no puede exportar informes a Excel" | 0 | Dice lo contrario de lo que pone el ticket. |

Nota sobre la reserva: si el ticket expresa una sospecha ("creo que después de la
última actualización") y la respuesta la convierte en un hecho ("el fallo lo causó
la actualización"), es **0,5**: afirma más de lo que dice el texto.

### 3.2 `producto`

El esquema pide: el componente concreto afectado, tan específico como permita el
texto, la función o el módulo antes que la aplicación entera, en 2-5 palabras.

- **1** — Señala el mismo componente que el ground truth, aunque lo nombre distinto.
- **0,5** — Señala el sistema entero cuando el ticket permitía concretar más, o al
  revés, concreta más de lo que el ticket sostiene. También si describe el fallo en
  lugar de nombrar el componente.
- **0** — Señala otro componente, o se inventa un nombre de producto que no aparece
  en el ticket.

**Ejemplos (ticket 12 — lector de códigos de barras):**

| Respuesta | Nota | Por qué |
|---|---|---|
| "lector de códigos Zebra DS2208" | 1 | Es el GT. |
| "Zebra DS2208" · "lector de códigos de barras" | 1 | Mismo componente, otro nombre. |
| "almacén" · "Windows" | 0,5 | Se va al contexto o al sistema operativo, no al dispositivo del ticket. |
| "fallo de detección USB del lector" | 0,5 | Describe el síntoma en vez de nombrar el componente. |
| "impresora de etiquetas" | 0 | Otro dispositivo. |

Equivalencias que cuentan como **1** en este dataset: mayúsculas y minúsculas,
singular y plural, "app"/"aplicación", "correo"/"email", y la presencia o ausencia
de la marca cuando el modelo ya identifica el aparato.

### 3.3 `accion`

El esquema pide: el siguiente paso concreto del equipo de soporte, en infinitivo
seguido de su objeto, describiendo qué hacer y no el síntoma, sin valores de relleno.

- **1** — Propone el mismo paso que el ground truth, aunque lo redacte distinto.
- **0,5** — Va en la dirección correcta pero es genérica ("revisar la aplicación"),
  o encadena varias acciones sin que el ticket las pida, o repite el síntoma en vez
  de decir qué hacer.
- **0** — Propone un paso que no corresponde, da por hecho un diagnóstico que el
  ticket no sostiene, o devuelve "N/A", "ninguna" o el campo vacío.

**Ejemplos (ticket 19 — la tablet de firmas se apaga sola):**

| Respuesta | Nota | Por qué |
|---|---|---|
| "diagnosticar los apagados espontáneos de la tablet de firmas" | 1 | Es el GT. |
| "investigar por qué la tablet se apaga sola" | 1 | Mismo paso, otra redacción. |
| "revisar la tablet" | 0,5 | Correcta de dirección pero no dice qué revisar. |
| "reiniciar la tablet y actualizar el sistema" | 0 | El ticket dice que eso ya se probó. |
| "sustituir la tablet" | 0 | Da por cerrado un diagnóstico que nadie ha hecho. |
| "N/A" | 0 | Valor de relleno, prohibido por el esquema. |

Caso especial: en los tickets que no piden intervención técnica (agradecimientos
del 06, 17, 24, 38; sugerencias del 02 y 31), la acción correcta es la gestión que
corresponde —"trasladar la felicitación al equipo", "estudiar la sugerencia"—. Un
"ninguna" o un campo vacío es **0**, no un acierto.

---

## 4. Cómo se puntúa en la práctica

1. Las salidas de los dos modelos se juntan en una sola hoja, **mezcladas y sin
   etiqueta de origen**, en orden aleatorio.
2. Se puntúa fila a fila aplicando la tabla del apartado 3, sin saber qué modelo
   produjo cada una.
3. Solo al terminar se revela el origen y se agregan las notas por modelo y campo.

Esto no es formalismo: el borrador del ground truth se generó con Claude, así que
quien puntúa sabiendo qué respuesta es de Claude tiende a ser más benévolo con ella.
Puntuar a ciegas es la forma barata de quitarse ese sesgo de encima.

**Casos dudosos.** Si una respuesta no encaja con claridad en 1, 0,5 o 0, se anota
en `docs/casos_dudosos.md` con el ticket, el campo, las dos opciones y la decisión
tomada. La regla no se modifica a mitad de la medición: los casos dudosos alimentan
la versión siguiente del criterio, en la Semana 4.

---

## 5. Sesgo declarado

El ground truth de los 30 tickets partió de un borrador generado con Claude y
revisado a mano después. Eso significa que **Claude compite contra una referencia
que ayudó a escribir**, sobre todo en los campos de texto libre, donde la redacción
del GT conserva el estilo del borrador.

En consecuencia, la diferencia de precisión entre Claude y el modelo local en
`resumen`, `producto` y `accion` es una cota superior a favor de Claude, no una
medida limpia. Los campos de enum (`categoria`, `prioridad`, `sentimiento`) están
mucho menos afectados, porque su valor sale de una lista cerrada y fue revisado
contra los criterios del esquema.

Esta advertencia va en la tabla comparativa, no solo aquí.

---

## 6. Comprobaciones automáticas aparte de la puntuación

Estas no llevan nota, pero se cuentan y se informan:

- **JSON válido a la primera**, sin reintento ni reparación.
- **Conformidad con el esquema**: los 7 campos presentes y los tres enums dentro de
  su lista.
- **`meta.evidencia` literal**: se comprueba por script que la cadena aparece
  carácter a carácter en el `.txt` del ticket. No puntúa, pero un modelo que
  parafrasea la evidencia lo está incumpliendo y conviene decirlo.
- **Tiempo por documento** y tokens por segundo.

---

## 7. Aviso sobre el reparto del dataset

En los 30 tickets, `sentimiento` es `neutro` en 24 casos, con un solo `hostil` y un
solo `frustrado`; y `conexion` aparece una sola vez en `categoria`.

Por tanto, un modelo que respondiera siempre "neutro" sacaría un 80 % en
`sentimiento` sin haber entendido nada. La precisión de ese campo debe leerse junto
a esta cifra, y conviene acompañarla de la matriz de confusión o, al menos, del
acierto en las seis filas no neutras.
