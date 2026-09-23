"""
huella_prompt(): qué tiene que distinguir la huella del prompt y qué no.

El caso que la motivó: entre las corridas 20260920-2254 y -2257 del
benchmark solo cambió describir_campos(), no el fichero de la plantilla.
"""

import copy
import re

from llm_client import RUTA_PROMPT, cargar_schema, huella_prompt

SCHEMA = cargar_schema()
PLANTILLA = RUTA_PROMPT.read_text(encoding="utf-8")


def test_formato_como_el_resto_de_huellas():
    # Mismo formato que huella() del benchmark, para que se lean igual en
    # los JSON de resultados.
    assert re.fullmatch(r"[0-9a-f]{12}", huella_prompt(SCHEMA, PLANTILLA))


def test_misma_entrada_misma_huella():
    assert huella_prompt(SCHEMA, PLANTILLA) == huella_prompt(SCHEMA, PLANTILLA)


def test_cambia_si_cambia_la_plantilla():
    otra = PLANTILLA + "\nRegla adicional."
    assert huella_prompt(SCHEMA, otra) != huella_prompt(SCHEMA, PLANTILLA)


def test_cambia_si_cambia_una_description_del_esquema():
    # Lo que el modelo lee del esquema son las description: si una cambia,
    # el prompt es otro aunque la plantilla sea el mismo fichero.
    otro = copy.deepcopy(SCHEMA)
    otro["properties"]["accion"]["description"] += " Sé breve."
    assert huella_prompt(otro, PLANTILLA) != huella_prompt(SCHEMA, PLANTILLA)
