"""
Reintentos de transporte en _post_chat(): qué fallos de red o de servidor se
reintentan, cuáles no, y cuánto se espera entre intentos.
"""

import pytest
import requests

from llm_client import REINTENTOS_TRANSPORTE, LLMConnectionError, _post_chat
from servidor_falso import error_http, ok

# _post_chat se llama directamente, sin pasar por extraer(): aquí solo
# interesa qué hace con los fallos de red, no qué contiene la petición. Por
# eso basta un payload mínimo y una URL que no existe (nadie llega a
# conectarse: el servidor falso intercepta requests.post).
URL = "http://ollama-falso:11434"
PAYLOAD = {"model": "falso", "messages": []}


def test_error_500_se_reintenta(servidor):
    servidor.responde(error_http(500), ok({"a": 1}))
    _post_chat(URL, PAYLOAD)
    assert len(servidor.peticiones) == 2


def test_error_de_conexion_se_reintenta(servidor):
    servidor.responde(requests.ConnectionError(), ok({"a": 1}))
    _post_chat(URL, PAYLOAD)
    assert len(servidor.peticiones) == 2


def test_timeouts_se_reintentan_hasta_el_limite(servidor):
    # [x] * 3 construye una lista con x repetido tres veces, y el * delante
    # la "desempaqueta": responde(a, b, c) en vez de responde([a, b, c]).
    # Se usa REINTENTOS_TRANSPORTE en vez de un 3 fijo para que el test siga
    # valiendo si algún día se cambia el número de reintentos.
    servidor.responde(*[requests.Timeout()] * (REINTENTOS_TRANSPORTE + 1))
    # `match` busca ese texto en el mensaje de la excepción: comprueba que se
    # lanzó LLMConnectionError y además que fue por el timeout, no por otra cosa.
    with pytest.raises(LLMConnectionError, match="Timeout"):
        _post_chat(URL, PAYLOAD)
    # Una petición original más REINTENTOS_TRANSPORTE reintentos, ni una más.
    assert len(servidor.peticiones) == REINTENTOS_TRANSPORTE + 1


def test_error_400_no_se_reintenta(servidor):
    # Un 4xx es una petición mal construida: repetirla da el mismo error.
    servidor.responde(error_http(400), ok({"a": 1}))
    with pytest.raises(LLMConnectionError, match="HTTP 400"):
        _post_chat(URL, PAYLOAD)
    assert len(servidor.peticiones) == 1


def test_la_espera_entre_reintentos_se_duplica(servidor):
    servidor.responde(*[requests.Timeout()] * (REINTENTOS_TRANSPORTE + 1))
    with pytest.raises(LLMConnectionError):
        _post_chat(URL, PAYLOAD)
    # Se espera entre intentos, no después del último: 2 esperas para 3 intentos.
    assert servidor.esperas == [1.0, 2.0]
