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
