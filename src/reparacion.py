"""
reparacion.py
-------------

Qué hacer cuando la respuesta del modelo no es JSON parseable.

De momento solo clasifica el fallo; la reparación en sí llega después
(paso 7 del plan de la Semana 2). El orden es deliberado: primero hay que
poder nombrar los fallos para saber cuáles merece la pena reparar.

Dato que conviene tener presente al leer esto: en el benchmark de la
Semana 1, sobre 40 llamadas (10 tickets x 2 modos x 2 modelos), **no hubo
ni un solo fallo de parseo**. Ni siquiera en modo libre, sin gramática.
Así que esta capa no se escribe porque el modelo falle, sino porque el
pipeline tiene que aguantar sin caerse el día que falle — y para poder
decir con números cuántas veces se ha activado.
"""

from __future__ import annotations

import json

# Los tipos de fallo, de más concreto a más genérico. El orden en el que se
# comprueban importa: una respuesta truncada también empieza por "{", así
# que si se mirase primero el "{" se clasificaría mal.
TIPOS_DE_FALLO = (
    "truncado_num_predict",  # se alcanzó el tope de generación
    "respuesta_vacia",  # el modelo no devolvió nada
    "envuelto_en_markdown",  # ```json { ... } ```
    "texto_antes_del_json",  # "Aquí tienes el resultado: { ... }"
    "texto_despues_del_json",  # "{ ... } Espero que te sirva"
    "json_malformado",  # empieza bien pero está roto por dentro
)


def clasificar_fallo_parseo(
    texto: str, error: json.JSONDecodeError, done_reason: str | None
) -> str:
    """Nombra por qué no parseó una respuesta. Devuelve uno de TIPOS_DE_FALLO.

    La clasificación no es cosmética: decide si el fallo es reparable. Un
    JSON envuelto en backticks es trivial de arreglar; uno truncado no lo
    es, porque falta información y completarla sería inventarla.
    """
    t = texto.strip()

    # Lo dice Ollama, no se deduce del texto: done_reason == "length"
    # significa que la generación se cortó al llegar a num_predict.
    if done_reason == "length":
        return "truncado_num_predict"
    if not t:
        return "respuesta_vacia"
    if t.startswith("```"):
        return "envuelto_en_markdown"
    if not t.startswith(("{", "[")):
        return "texto_antes_del_json"
    # Llegados aquí el texto empieza por "{" o "[", así que el JSON arranca
    # bien. "Extra data" es el mensaje que usa la librería estándar cuando
    # ha parseado un valor completo y todavía queda texto detrás.
    # Depende de la redacción de CPython: si algún día cambia, este caso
    # caería en "json_malformado" y habría que actualizarlo aquí.
    if error.msg.startswith("Extra data"):
        return "texto_despues_del_json"
    return "json_malformado"
