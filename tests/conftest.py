"""
conftest.py
-----------

pytest carga este fichero solo, antes que los tests, y las funciones marcadas
con @pytest.fixture quedan disponibles para cualquier test que las pida por
nombre como parámetro. Un test que declara `def test_x(servidor):` recibe el
ServidorFalso ya instalado, sin importarlo ni montarlo a mano.
"""

import pytest

import llm_client
from servidor_falso import ServidorFalso


@pytest.fixture
def servidor(monkeypatch):
    """Sustituye Ollama por un ServidorFalso durante un test.

    monkeypatch cambia requests.post y time.sleep solo mientras dura el test
    y los restaura al acabar, aunque el test falle. Anular time.sleep hace
    que la espera exponencial entre reintentos no cueste tiempo real, y a la
    vez deja apuntados los segundos pedidos para poder comprobarlos.
    """
    falso = ServidorFalso()
    monkeypatch.setattr(llm_client.requests, "post", falso.post)
    monkeypatch.setattr(llm_client.time, "sleep", falso.esperas.append)
    return falso
