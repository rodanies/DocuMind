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
from typing import Any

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


# ---------------------------------------------------------------------------
# Reparación
# ---------------------------------------------------------------------------
# Regla que ordena todo lo de abajo: se puede QUITAR lo que el modelo añadió
# de más, nunca AÑADIR lo que le faltó. Rellenar un JSON truncado sería
# inventarse contenido y presentarlo como extraído del ticket.


def _desenvolver_markdown(texto: str) -> str | None:
    """Quita la valla de markdown que envuelve al objeto: ```json ... ```

    Devuelve None si el texto no empieza por una valla, para que quien llama
    sepa que esta técnica no aplica y pruebe la siguiente.
    """
    t = texto.strip()
    if not t.startswith("```"):
        return None
    # La primera línea es la valla de apertura (```json, ```JSON o ```) y se
    # descarta entera. Del resto se corta por la última valla de cierre.
    if "\n" not in t:
        return None
    cuerpo = t.split("\n", 1)[1]
    return cuerpo.rsplit("```", 1)[0].strip() or None


def _recortar_alrededor_del_objeto(texto: str) -> str | None:
    """Se queda con el primer objeto JSON completo que aparezca en el texto.

    Cubre los dos casos de texto sobrante: "Aquí tienes el resultado: {...}"
    y "{...} Espero que te sirva".

    Cuenta llaves para encontrar dónde cierra el objeto, pero ignorando las
    que estén dentro de una cadena: la evidencia copia texto del ticket, y un
    ticket puede contener perfectamente una llave. Sin esa precaución el
    recorte cortaría por el sitio equivocado.
    """
    inicio = texto.find("{")
    if inicio == -1:
        return None

    profundidad = 0
    en_cadena = False
    escapado = False
    for i, c in enumerate(texto[inicio:], start=inicio):
        if escapado:            # este carácter va escapado: no se interpreta
            escapado = False
        elif c == "\\":
            escapado = True
        elif c == '"':
            en_cadena = not en_cadena
        elif not en_cadena:
            if c == "{":
                profundidad += 1
            elif c == "}":
                profundidad -= 1
                if profundidad == 0:
                    return texto[inicio : i + 1]
    return None  # nunca cerró: el objeto está incompleto, no recortable


# En orden de aplicación. Se aplican en cascada sobre el texto ya retocado,
# porque un caso real puede acumular dos problemas (una valla de markdown y
# además una frase detrás del objeto).
TECNICAS = (
    ("desenvolver_markdown", _desenvolver_markdown),
    ("recortar_alrededor_del_objeto", _recortar_alrededor_del_objeto),
)


def reparar(texto: str, done_reason: str | None = None) -> tuple[Any, str | None]:
    """Intenta sacar un objeto JSON de una respuesta que no parseó.

    Devuelve (datos, tecnicas_aplicadas) o (None, None) si no hay arreglo
    honesto. Las técnicas se devuelven unidas por "+" para poder contar
    después cuál hizo falta y cuántas veces.

    Dos casos se declaran irreparables de entrada, y es una decisión, no una
    limitación:
      - respuesta vacía: no hay nada que reparar.
      - truncada por num_predict: falta contenido. Cerrar las llaves a mano
        produciría un JSON válido con campos inventados o ausentes, que es
        peor que un fallo declarado.
    """
    if done_reason == "length" or not texto.strip():
        return None, None

    aplicadas: list[str] = []
    actual = texto
    for nombre, tecnica in TECNICAS:
        resultado = tecnica(actual)
        if resultado is None:
            continue
        actual = resultado
        aplicadas.append(nombre)
        try:
            return json.loads(actual), "+".join(aplicadas)
        except json.JSONDecodeError:
            continue  # sigue rota; prueba la siguiente técnica encima
    return None, None
