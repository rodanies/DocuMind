"""
La capa de reintentos de extraer_ticket(): cuándo vuelve a preguntar, qué le
dice al modelo al hacerlo y en qué estado deja el resultado.

Todos los casos usan como salida buena el ground truth de ticket_03, revisado
a mano, y como ticket su texto real.
"""

import copy
import json

import pytest

from calidad import FEEDBACK_POR_AVISO
from llm_client import OPCIONES_GENERACION, RAIZ, extraer, extraer_ticket
from servidor_falso import ok

TICKET = (RAIZ / "data" / "tickets" / "ticket_03.txt").read_text(encoding="utf-8")
BUENA = json.loads((RAIZ / "data" / "ground_truth" / "ticket_03.json").read_text(encoding="utf-8"))

# deepcopy y no una copia normal: "meta" es un diccionario dentro de BUENA.
# Con dict(BUENA) o BUENA.copy() se copiaría solo el primer nivel, las dos
# variables compartirían el mismo "meta", y cambiar aquí la evidencia la
# cambiaría también en BUENA, rompiendo en silencio todos los demás tests.
PARAFRASEADA = copy.deepcopy(BUENA)
PARAFRASEADA["meta"]["evidencia"] = "el servicio lleva 40 minutos caído"

# Todos los campos de BUENA menos "meta": una salida que no cumple el esquema.
SIN_META = {k: v for k, v in BUENA.items() if k != "meta"}


def procesar(**kwargs):
    """extraer_ticket() contra el servidor falso, con URL y modelo inventados
    para no depender de las variables de entorno.

    **kwargs recoge cualquier argumento con nombre y lo pasa tal cual, de
    modo que procesar(max_reintentos=0) llega como extraer_ticket(...,
    max_reintentos=0).
    """
    return extraer_ticket(TICKET, url="http://ollama-falso", modelo="falso", **kwargs)


def mensajes(peticion):
    return peticion["messages"]


def test_salida_perfecta_no_reintenta(servidor):
    servidor.responde(ok(BUENA))
    res = procesar()
    assert res.estado == "conforme"
    assert len(res.intentos) == 1
    assert res.datos == BUENA


def test_evidencia_parafraseada_se_corrige_con_un_reintento(servidor):
    servidor.responde(ok(PARAFRASEADA), ok(BUENA))
    res = procesar()

    assert res.estado == "conforme"
    assert len(res.intentos) == 2

    # El reintento continúa la conversación: la respuesta mala del modelo
    # como mensaje suyo, y a continuación qué tiene que corregir.
    # Desempaquetado con asterisco: `anterior` y `correccion` se quedan con
    # los dos ÚLTIMOS mensajes y `*_` recoge todos los de delante (el system
    # y el ticket), que aquí no interesan.
    *_, anterior, correccion = mensajes(servidor.peticiones[1])
    assert anterior["role"] == "assistant"
    assert json.loads(anterior["content"]) == PARAFRASEADA
    assert correccion["role"] == "user"
    assert FEEDBACK_POR_AVISO["evidencia_literal"] in correccion["content"]


def test_si_no_se_corrige_queda_degradado_y_no_lanza(servidor):
    servidor.responde(ok(PARAFRASEADA), ok(PARAFRASEADA))
    res = procesar()
    assert res.estado == "degradado"
    assert res.utilizable  # se entrega igual: hay que contarlo, no tirarlo
    assert res.avisos == ["evidencia_literal"]
    assert len(res.intentos) == 2


def test_max_reintentos_cero_hace_una_sola_llamada(servidor):
    servidor.responde(ok(PARAFRASEADA))
    res = procesar(max_reintentos=0)
    assert res.estado == "degradado"
    assert len(servidor.peticiones) == 1


def test_json_envuelto_se_repara_sin_gastar_otra_llamada(servidor):
    servidor.responde(ok("```json\n" + json.dumps(BUENA) + "\n```"))
    res = procesar()
    assert res.estado == "conforme"
    assert res.reparacion == "desenvolver_markdown"
    assert len(servidor.peticiones) == 1


def test_error_de_esquema_se_reintenta_contando_el_error(servidor):
    servidor.responde(ok(SIN_META), ok(BUENA))
    res = procesar()
    assert res.estado == "conforme"
    correccion = mensajes(servidor.peticiones[1])[-1]["content"]
    assert "'meta' is a required property" in correccion


def test_respuesta_truncada_acaba_invalida_sin_inventar_nada(servidor):
    # Dos respuestas truncadas: la original y la del único reintento. Si el
    # reintento arreglara la primera, el test no probaría el estado final.
    truncada = json.dumps(BUENA)[:120]
    servidor.responde(ok(truncada, done_reason="length"), ok(truncada, done_reason="length"))
    res = procesar()
    assert res.estado == "invalido"
    assert res.datos is None
    assert not res.utilizable


def test_guarda_de_truncado_del_prompt(servidor):
    # Un prompt que, sumado a num_predict, no cabe en num_ctx: Ollama lo
    # habría recortado en silencio. La llamada debe quedar marcada.
    demasiado = OPCIONES_GENERACION["num_ctx"] - OPCIONES_GENERACION["num_predict"] + 1
    servidor.responde(ok(BUENA, tokens_prompt=demasiado))
    llamada = extraer(TICKET, url="http://ollama-falso", modelo="falso")
    assert llamada.truncado_sospechoso


def test_el_truncado_llega_al_estado_sin_reintentar(servidor):
    # Una salida perfecta con el prompt truncado no es "conforme": el modelo
    # no vio el ticket entero. Y reintentar no sirve, porque el reintento
    # añade mensajes y el prompt sería aún más largo.
    demasiado = OPCIONES_GENERACION["num_ctx"] - OPCIONES_GENERACION["num_predict"] + 1
    servidor.responde(ok(BUENA, tokens_prompt=demasiado))
    res = procesar()
    assert res.estado == "degradado"
    assert res.avisos == ["truncado_sospechoso"]
    assert len(res.intentos) == 1


def test_el_reintento_cambia_la_entrada_y_no_la_semilla(servidor):
    """La decisión 1 del plan de la Semana 2, convertida en test.

    Con temperature=0 y seed=42, repetir la misma petición daría el mismo
    texto: el reintento solo sirve si cambia la ENTRADA. Y no debe tocar las
    opciones de generación, porque la reproducibilidad de las métricas se
    apoya en ellas.
    """
    servidor.responde(ok(PARAFRASEADA), ok(BUENA))
    procesar()
    primera, segunda = servidor.peticiones

    # El payload es idéntico en ambas peticiones
    payload1 = {k: v for k, v in primera.items() if k != "messages"}
    payload2 = {k: v for k, v in segunda.items() if k != "messages"}
    assert payload1 == payload2

    # La segunda petición añade sobre la primera pero NO la sustituye
    n = len(primera["messages"])
    assert primera["messages"] == segunda["messages"][:n]
    assert len(segunda["messages"]) > len(primera["messages"])
