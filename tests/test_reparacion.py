"""
Clasificación y reparación de respuestas que no parsean.

Cada fixture de tests/fixtures/salidas_rotas/ es el texto crudo que habría
devuelto el modelo. Todos se construyeron a partir de salidas reales (el
ground truth de ticket_03) salvo json_malformado_32b_real.txt, que es el
único fallo de parseo que se ha visto de verdad en el proyecto.
"""

import json

import pytest

from llm_client import RAIZ, cargar_schema, validar_esquema
from reparacion import TIPOS_DE_FALLO, clasificar_fallo_parseo, reparar

FIXTURES = RAIZ / "tests" / "fixtures" / "salidas_rotas"

# fichero -> (done_reason que diría Ollama, tipo de fallo, técnica que lo repara)
# Técnica None significa que NO se debe reparar. Es tan importante como las
# demás: un irreparable que "se repara" es que se está inventando contenido.
CASOS = {
    "envuelto_en_markdown.txt": (None, "envuelto_en_markdown", "desenvolver_markdown"),
    "markdown_y_texto_detras.txt": (None, "envuelto_en_markdown", "desenvolver_markdown"),
    "texto_antes_del_json.txt": (None, "texto_antes_del_json", "recortar_alrededor_del_objeto"),
    "texto_despues_del_json.txt": (None, "texto_despues_del_json", "recortar_alrededor_del_objeto"),
    "llave_dentro_de_cadena.txt": (None, "texto_despues_del_json", "recortar_alrededor_del_objeto"),
    "json_malformado_32b_real.txt": (None, "json_malformado", None),
    "truncado_num_predict.txt": ("length", "truncado_num_predict", None),
    "respuesta_vacia.txt": (None, "respuesta_vacia", None),
}


def leer(fichero: str) -> str:
    return (FIXTURES / fichero).read_text(encoding="utf-8")


def test_hay_un_caso_por_fixture():
    # Si alguien añade un fixture sin su fila en CASOS, no se probaría nunca.
    en_disco = {p.name for p in FIXTURES.glob("*.txt")}
    assert en_disco == set(CASOS)


def test_todos_los_tipos_tienen_al_menos_un_fixture():
    cubiertos = {tipo for _, tipo, _ in CASOS.values()}
    assert cubiertos == set(TIPOS_DE_FALLO)


# parametrize ejecuta el mismo test una vez por cada entrada de CASOS; en el
# informe de pytest cada una sale como un test aparte, con el nombre del fichero.
# Recorrer un diccionario da sus claves, así que `fichero` recibe cada nombre
# de fichero y la fila de datos se busca después con CASOS[fichero].
@pytest.mark.parametrize("fichero", CASOS)
def test_el_fixture_esta_roto_de_verdad(fichero):
    # Un fixture que parsea no probaría la reparación de nada.
    # `with pytest.raises(E):` hace que el test FALLE si el bloque de dentro
    # no lanza E. Es la forma de afirmar "esto tiene que dar error".
    with pytest.raises(json.JSONDecodeError):
        json.loads(leer(fichero))


@pytest.mark.parametrize("fichero", CASOS)
def test_clasificacion(fichero):
    # El `_` recoge la técnica de reparación, que este test no usa.
    done_reason, tipo_esperado, _ = CASOS[fichero]
    texto = leer(fichero)
    # clasificar_fallo_parseo necesita el error que dio json.loads, porque
    # distingue casos por su mensaje. `as info` guarda la excepción capturada
    # y `info.value` es el propio JSONDecodeError.
    with pytest.raises(json.JSONDecodeError) as info:
        json.loads(texto)
    assert clasificar_fallo_parseo(texto, info.value, done_reason) == tipo_esperado


@pytest.mark.parametrize("fichero", CASOS)
def test_reparacion(fichero):
    done_reason, _, tecnica_esperada = CASOS[fichero]
    datos, tecnica = reparar(leer(fichero), done_reason)

    if tecnica_esperada is None:
        assert datos is None and tecnica is None
    else:
        assert tecnica == tecnica_esperada
        # Reparado no basta: tiene que salir un objeto que cumpla el esquema.
        assert validar_esquema(datos, cargar_schema()) == []


def test_el_recorte_no_se_confunde_con_llaves_dentro_de_cadenas():
    # El recorte cuenta llaves para saber dónde acaba el objeto. Si contara
    # también las de dentro de las cadenas, este resumen, que contiene
    # "{status: 500}", se cortaría a mitad o saldría incompleto.
    datos, _ = reparar(leer("llave_dentro_de_cadena.txt"))
    assert '"{status: 500}"' in datos["resumen"]
