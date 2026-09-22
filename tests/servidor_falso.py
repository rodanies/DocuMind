"""
servidor_falso.py
-----------------

Sustituto de Ollama para los tests: permite comprobar la capa de reintentos
sin GPU, sin red y en milisegundos.

Se le da un guion (la lista de respuestas que debe devolver, en orden) y
apunta todo lo que recibe. Así un test puede decir "la primera respuesta
trae la evidencia parafraseada y la segunda la trae bien" y después
comprobar qué mensajes le llegaron al "modelo" en cada llamada.

Lo que sustituye es requests.post, que es la única puerta por la que
llm_client habla con Ollama. Todo lo demás (construir mensajes, parsear,
reparar, validar, decidir si reintentar) es el código real.
"""

from __future__ import annotations

import copy
import json
from typing import Any


class RespuestaFalsa:
    """Imita lo justo de requests.Response: status_code, text y json()."""

    def __init__(
        self,
        status_code: int,
        contenido: str = "",
        done_reason: str = "stop",
        tokens_prompt: int = 1600,
    ):
        self.status_code = status_code
        self.text = f"error simulado {status_code}"
        self._cuerpo = {
            # Mismos nombres de campo que devuelve /api/chat de Ollama.
            "message": {"role": "assistant", "content": contenido},
            "done_reason": done_reason,
            "prompt_eval_count": tokens_prompt,
            "eval_count": 170,
            # 2,5 s en nanosegundos, que es la unidad de Ollama. Los guiones
            # bajos son solo separadores de miles: Python los ignora.
            "eval_duration": 2_500_000_000,
        }

    def json(self) -> dict[str, Any]:
        return self._cuerpo


def ok(datos: Any, done_reason: str = "stop", tokens_prompt: int = 1600) -> RespuestaFalsa:
    """Respuesta 200. `datos` puede ser un dict (se serializa a JSON) o el
    texto crudo tal cual, para simular respuestas rotas."""
    contenido = datos if isinstance(datos, str) else json.dumps(datos, ensure_ascii=False)
    return RespuestaFalsa(200, contenido, done_reason, tokens_prompt)


def error_http(status_code: int) -> RespuestaFalsa:
    return RespuestaFalsa(status_code)


class ServidorFalso:
    def __init__(self) -> None:
        self.guion: list[Any] = []  # respuestas pendientes, en orden
        self.peticiones: list[dict[str, Any]] = []  # payload de cada llamada
        self.esperas: list[float] = []  # segundos pedidos a time.sleep

    # *pasos acepta cualquier número de argumentos y los reúne en una tupla:
    # responde(a) y responde(a, b, c) funcionan igual.
    def responde(self, *pasos: Any) -> None:
        """Añade respuestas al guion. Un paso puede ser una RespuestaFalsa o
        una excepción (requests.Timeout...), que se lanza en vez de responder."""
        self.guion.extend(pasos)

    def post(self, url: str, json: dict[str, Any] | None = None, timeout: float | None = None):
        # Misma firma que requests.post en lo que usa llm_client. El parámetro
        # se llama `json` aunque tape al módulo json de arriba porque
        # llm_client llama a requests.post(..., json=payload): el nombre tiene
        # que coincidir. Dentro de esta función no se usa el módulo.
        # Se guarda una COPIA del payload, no el objeto: varias peticiones
        # comparten diccionarios (options apunta siempre a
        # OPCIONES_GENERACION), y si el código los modificara entre una
        # llamada y otra, guardando referencias todas las peticiones
        # mostrarían el valor final y la comparación no detectaría nada.
        self.peticiones.append(copy.deepcopy(json or {}))
        if not self.guion:
            raise AssertionError("El código hizo más llamadas de las que preveía el guion")
        paso = self.guion.pop(0)
        if isinstance(paso, Exception):
            raise paso
        return paso
