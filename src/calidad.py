"""
calidad.py
----------

Indicadores de calidad de una extracción que se pueden comprobar **sin
ground truth**, solo con el ticket original delante.

Por qué existe este módulo aparte: con `format`, Ollama restringe la
generación por gramática, así que el modelo no puede devolver un enum
inválido ni saltarse un campo obligatorio. La validación de esquema deja
de encontrar fallos, y lo que queda son salidas bien formadas pero malas:
una evidencia parafraseada en vez de copiada, una acción que dice "N/A".
Eso es lo que miden estas funciones.

Lo usan dos sitios y tienen que medir exactamente igual en ambos, o las
tablas del informe no se podrían comparar con lo que hace producción:
  - benchmarks/benchmark_model.py, para las métricas.
  - src/llm_client.py, para decidir si merece la pena reintentar.
"""

from __future__ import annotations

from typing import Any

# Todas estas variantes de comilla cuentan como la misma. Un modelo que
# escribe «así» o 'así' en vez de "así" no se está inventando nada: está
# evitando escapar comillas dobles dentro de un JSON.
_COMILLAS_EQUIVALENTES = "“”«»„‘’'`´"
_A_COMILLA_DOBLE = str.maketrans({c: '"' for c in _COMILLAS_EQUIVALENTES})

# Valores que el esquema prohíbe explícitamente en "accion" ("Nunca valores
# vacíos o de relleno como 'N/A' o 'ninguna'"). La gramática no puede
# impedirlos porque son cadenas válidas, así que se comprueban aquí.
_RELLENO = {
    "",
    "n/a",
    "na",
    "-",
    "ninguna",
    "ninguno",
    "nada",
    "no aplica",
    "none",
    "null",
}

# Signos que se recortan de los extremos de un valor antes de compararlo.
# El modelo tiende a entrecomillar lo que copia o a cerrarlo con un punto, y
# eso no cambia el contenido. Solo afecta a los extremos: por dentro no se
# toca nada.
#
# No hace falta incluir las comillas simples ni las tipográficas porque este
# recorte se aplica siempre DESPUÉS de normalizar(), que ya las ha convertido
# todas en comilla doble.
_SIGNOS_EN_LOS_EXTREMOS = ' ".,;:'


def normalizar(texto: str) -> str:
    """Deja el texto en la forma en que se comparan evidencia y ticket.

    Tres pasos, en este orden: unificar las comillas, colapsar espacios y
    saltos de línea a un único espacio, y quitar la distinción de
    mayúsculas.

    Lo que NO toca, a propósito: tildes, erratas y orden de las palabras.
    Detectar que el modelo ha parafraseado o "corregido" el ticket en vez
    de copiarlo es justo para lo que existe meta.evidencia; si se
    normalizara eso también, el indicador dejaría de indicar nada.
    """
    comillas_unificadas = texto.translate(_A_COMILLA_DOBLE)
    espacios_colapsados = " ".join(comillas_unificadas.split())
    return espacios_colapsados.casefold()


def evidencia_literal(evidencia: str, ticket: str) -> bool:
    """¿El fragmento de `evidencia` aparece tal cual dentro de `ticket`?"""
    # El recorte se aplica solo al fragmento, no al ticket: se busca el
    # fragmento DENTRO del ticket, así que un punto final de más en el
    # fragmento rompería la búsqueda aunque el contenido esté copiado bien.
    fragmento = normalizar(evidencia).strip(_SIGNOS_EN_LOS_EXTREMOS)
    return bool(fragmento) and fragmento in normalizar(ticket)


def evaluar_calidad(extraido: Any, ticket: str) -> dict[str, bool]:
    """Los tres indicadores, en un diccionario.

        evidencia_literal    meta.evidencia está copiada del ticket.
        accion_relleno       accion es "N/A", "ninguna"... (el esquema lo prohíbe).
        accion_una_palabra   accion es un verbo suelto sin objeto; el esquema
                             pide "verbo + objeto" ("revisar los permisos"),
                             así que una sola palabra es sospechosa.

    Ninguno invalida la salida: son señales. Quién decide qué hacer con
    ellas es quien llama (el benchmark las cuenta; el cliente decide si
    reintenta).
    """
    # `extraido` puede no ser un diccionario: None si la respuesta no parseó,
    # o incluso una lista si el modelo devolvió otra cosa. En esos casos se
    # trabaja sobre diccionarios vacíos y los tres indicadores salen False.
    datos = extraido if isinstance(extraido, dict) else {}
    meta = datos.get("meta") if isinstance(datos.get("meta"), dict) else {}

    evidencia = meta.get("evidencia")
    accion = datos.get("accion") if isinstance(datos.get("accion"), str) else ""
    es_relleno = normalizar(accion).strip(_SIGNOS_EN_LOS_EXTREMOS) in _RELLENO

    return {
        "evidencia_literal": isinstance(evidencia, str)
        and evidencia_literal(evidencia, ticket),
        # El `bool(datos)` evita contar como "relleno" una salida que no
        # parseó: "" está en _RELLENO, pero ahí el fallo es otro y ya se
        # cuenta aparte. Sin esta guarda, cada respuesta rota inflaría
        # además el contador de acciones de relleno.
        "accion_relleno": bool(datos) and es_relleno,
        # Excluyente con el anterior: "ninguna" es una palabra, pero el
        # problema que tiene es ser relleno, no ser corta.
        "accion_una_palabra": not es_relleno and len(accion.split()) == 1,
    }


# ---------------------------------------------------------------------------
# Puerta de calidad: de indicadores a decisión
# ---------------------------------------------------------------------------

# Lo que se le dice al modelo en el reintento cuando un indicador falla. Es
# texto que va dentro de la conversación, así que habla en segunda persona y
# describe el arreglo, no el diagnóstico.
FEEDBACK_POR_AVISO = {
    # Semana 3: desde la v1, el esquema pide un único fragmento continuo que
    # muestre el problema, y ya no que justifique categoría, prioridad y
    # acción a la vez (esa doble exigencia obligaba a pegar párrafos
    # separados: ticket_01, ticket_20). El texto cubre también el otro fallo
    # del lote de la Semana 2: en ticket_19 el principio y el final estaban
    # bien copiados, pero faltaba una subordinada de en medio.
    # La frase del asunto y el cuerpo es por ticket_09: el modelo unía el
    # asunto con una subordinada del cuerpo, y como cada trozo estaba bien
    # copiado, "no juntes frases separadas" no le bastaba. Sin esa frase el
    # reintento no lo corrige (2/10).
    "evidencia_literal": (
        "El fragmento que has puesto en meta.evidencia no aparece literalmente "
        "en el ticket. Cópialo tal cual del texto original, carácter a carácter, "
        "sin reescribirlo, parafrasearlo, resumirlo ni corregir su ortografía. "
        "No omitas palabras de en medio del fragmento ni juntes frases que en el "
        "original están separadas: elige un único trozo, aunque sea más corto."
        " El asunto y el cuerpo del mensaje son partes separadas del ticket: el "
        "fragmento debe salir entero de una sola de ellas, sin combinar texto del "
        "asunto con texto del cuerpo, aunque cada parte por separado esté bien "
        "copiada. Si el cuerpo describe el problema, toma el fragmento del cuerpo; "
        "usa el asunto solo cuando el problema no esté descrito en ningún otro sitio."
    ),
    "accion_relleno": (
        "El campo accion no puede ser un valor vacío ni de relleno como 'N/A' o "
        "'ninguna'. Indica la gestión concreta que corresponde, aunque el ticket "
        "no requiera intervención técnica."
    ),
    "accion_una_palabra": (
        "El campo accion debe ser un verbo en infinitivo seguido de su objeto "
        "(por ejemplo, 'revisar los permisos del usuario'). Un verbo suelto no "
        "describe qué hay que hacer."
    ),
}


def avisos_de(calidad: dict[str, bool]) -> list[str]:
    """Nombres de los indicadores que han salido mal.

    Cuidado con el sentido de cada uno, porque no es el mismo: en
    `evidencia_literal` lo bueno es True (la evidencia está copiada), mientras
    que en `accion_relleno` y `accion_una_palabra` lo bueno es False (no hay
    relleno, no es una sola palabra). Escribir esto con un bucle sobre el
    diccionario obligaría a recordar la polaridad de cada clave; explícito es
    más largo y no se equivoca.
    """
    avisos = []
    if not calidad.get("evidencia_literal"):
        avisos.append("evidencia_literal")
    if calidad.get("accion_relleno"):
        avisos.append("accion_relleno")
    if calidad.get("accion_una_palabra"):
        avisos.append("accion_una_palabra")
    return avisos


def justifican_reintento(avisos: list[str]) -> list[str]:
    """De los avisos detectados, cuáles merecen gastar otra llamada al modelo.

    Devuelve el subconjunto de `avisos` por el que sí se reintenta. Si
    devuelve una lista vacía, la salida se entrega como está (con los avisos
    anotados). El feedback del reintento se construye a partir de los avisos
    devueltos, en el orden en que se devuelvan.

    Decisión (Semana 2): se reintenta por los tres avisos.
      - evidencia_literal falla en 1 de cada 10 tickets (14B, modo forzado,
        nodo AMD). En un lote de 30 son ~3 reintentos, unos 8 s de GPU, y
        compensa: meta.evidencia es lo que hace verificable la extracción.
        Un resumen correcto con la evidencia parafraseada funciona, pero no
        se puede auditar.
      - accion_relleno y accion_una_palabra no se han disparado nunca (0 de
        10), pero son violaciones explícitas del esquema ("nunca valores de
        relleno", "un verbo suelto no es válido"). Reintentar por ellas es
        barato precisamente porque casi no ocurren.

    El filtro por FEEDBACK_POR_AVISO hace que solo se reintente por lo que se
    le sabe explicar al modelo. Si se añade un indicador nuevo en avisos_de()
    sin su texto de feedback, la salida queda como "degradado" con el aviso
    anotado, en vez de reintentar a ciegas o de fallar con KeyError.
    """
    return [aviso for aviso in avisos if aviso in FEEDBACK_POR_AVISO]