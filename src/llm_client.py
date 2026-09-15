"""
llm_client.py
-------------

Cliente mínimo contra el servidor Ollama del equipo (Semana 1, rol A).

Dado el texto de un ticket, pide al modelo local la extracción estructurada
y devuelve el resultado junto con las métricas de la llamada.

Lo que este módulo NO hace (a propósito):
  - Reintentos ni reparación de JSON malformado  -> Semana 2.
  - Validación con pydantic                       -> Semana 3 (rol B).
    Aquí se valida con jsonschema contra documind_schema.json solo para
    comprobar el hito de la Semana 1 ("JSON válido conforme al esquema").

Dos vías de salida estructurada, seleccionables con `modo`:
  - "format": JSON Schema en el parámetro `format` de Ollama. La generación
    queda restringida por gramática.
  - "tools":  tool calling. Sin gramática: el modelo decide si llama a la
    herramienta y con qué argumentos.
La elección entre ambas sigue ABIERTA (documind.md, "Decisiones aún
abiertas"). Este módulo solo permite medirlas con el mismo prompt.

Configuración (variables de entorno, nunca hardcodeadas):
  DOCUMIND_OLLAMA_URL   p. ej. http://<host-tailscale>:11434
  DOCUMIND_MODEL        tag exacto de Ollama usado en el benchmark
"""

from __future__ import annotations

import copy
import json
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import requests
from jsonschema import Draft202012Validator

RAIZ = Path(__file__).resolve().parent.parent
RUTA_SCHEMA = RAIZ / "documind_schema.json"
RUTA_PROMPT = RAIZ / "prompts" / "extraccion_v0.txt"

MODOS = ("format", "tools")
NOMBRE_TOOL = "registrar_ticket"

# Generación determinista: sin esto, dos ejecuciones del mismo ticket no son
# comparables y las métricas miden ruido de muestreo, no el pipeline.
OPCIONES_GENERACION: dict[str, Any] = {
    "temperature": 0,
    "seed": 42,
    "num_ctx": 8192,
}

# La primera petición tras arrancar puede incluir la carga del modelo en VRAM.
TIMEOUT_S = 300


# ---------------------------------------------------------------------------
# Excepciones
# ---------------------------------------------------------------------------
# Solo se lanzan para fallos de infraestructura. Un JSON inválido o que no
# cumple el esquema NO es una excepción: es un dato que hay que medir.


class LLMError(Exception):
    """Error base del cliente."""


class ConfigError(LLMError):
    """Faltan variables de entorno o el modo no existe."""


class LLMConnectionError(LLMError):
    """No se pudo hablar con Ollama (red, timeout, HTTP != 200)."""


# ---------------------------------------------------------------------------
# Resultado
# ---------------------------------------------------------------------------


@dataclass
class ResultadoLlamada:
    modo: str
    modelo: str
    url: str
    datos: Any  # objeto parseado, o None si no hubo JSON
    crudo: str  # lo que devolvió el modelo, sin tocar
    json_valido: bool  # parseable a la primera
    errores_esquema: list[str] = field(default_factory=list)
    evidencia_literal: bool | None = None
    metricas: dict[str, Any] = field(default_factory=dict)

    @property
    def conforme(self) -> bool:
        return self.json_valido and not self.errores_esquema

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["conforme"] = self.conforme
        d["opciones_generacion"] = OPCIONES_GENERACION
        return d


# ---------------------------------------------------------------------------
# Configuración, esquema y prompt
# ---------------------------------------------------------------------------


def cargar_config() -> tuple[str, str]:
    url = os.environ.get("DOCUMIND_OLLAMA_URL", "").strip()
    modelo = os.environ.get("DOCUMIND_MODEL", "").strip()
    faltan = [
        n
        for n, v in (("DOCUMIND_OLLAMA_URL", url), ("DOCUMIND_MODEL", modelo))
        if not v
    ]
    if faltan:
        raise ConfigError(f"Faltan variables de entorno: {', '.join(faltan)}")
    return url.rstrip("/"), modelo


def cargar_schema(ruta: Path = RUTA_SCHEMA) -> dict[str, Any]:
    return json.loads(ruta.read_text(encoding="utf-8"))


def schema_para_ollama(schema: dict[str, Any]) -> dict[str, Any]:
    """Copia del esquema sin la clave `$schema`.

    Por precaución: Ollama convierte el esquema a gramática y esa clave no
    aporta nada a la conversión.
    """
    s = copy.deepcopy(schema)
    s.pop("$schema", None)
    return s


def _linea_campo(nombre: str, prop: dict[str, Any]) -> str:
    desc = prop.get("description", "").strip()
    enum = prop.get("enum") or prop.get("items", {}).get("enum")
    if enum:
        desc = f"{desc} Valores permitidos: {', '.join(enum)}."
    return f"- {nombre}: {desc}"


def describir_campos(schema: dict[str, Any]) -> str:
    """Genera la lista de campos del prompt a partir del esquema.

    La gramática de `format` restringe la SINTAXIS, pero el modelo no ve las
    `description` del esquema: hay que dárselas en el prompt. Generarlas
    desde el fichero evita que prompt y esquema se desincronicen.
    """
    lineas = []
    for nombre, prop in schema["properties"].items():
        if prop.get("type") == "object" and "properties" in prop:
            for sub, subprop in prop["properties"].items():
                lineas.append(_linea_campo(f"{nombre}.{sub}", subprop))
        else:
            lineas.append(_linea_campo(nombre, prop))
    return "\n".join(lineas)


def construir_mensajes(
    texto: str, schema: dict[str, Any], plantilla: str
) -> list[dict[str, str]]:
    if "{{CAMPOS}}" not in plantilla:
        raise ConfigError("La plantilla del prompt no contiene el marcador {{CAMPOS}}")
    system = plantilla.replace("{{CAMPOS}}", describir_campos(schema))
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": f"Ticket:\n\n{texto}"},
    ]


# ---------------------------------------------------------------------------
# Comprobaciones sobre la salida
# ---------------------------------------------------------------------------


def validar_esquema(datos: Any, schema: dict[str, Any]) -> list[str]:
    validador = Draft202012Validator(schema)
    errores = sorted(
        validador.iter_errors(datos), key=lambda e: str(list(e.absolute_path))
    )
    return [
        f"{'/'.join(map(str, e.absolute_path)) or '(raíz)'}: {e.message}"
        for e in errores
    ]


def _normalizar_espacios(s: str) -> str:
    return " ".join(s.split())


def comprobar_evidencia(datos: Any, texto: str) -> bool | None:
    """¿meta.evidencia aparece literalmente en el ticket?

    Solo se normalizan espacios y saltos de línea. Devuelve None si no hay
    evidencia que comprobar. No invalida la salida: es un indicador.
    """
    if not isinstance(datos, dict) or not isinstance(datos.get("meta"), dict):
        return None
    evidencia = datos["meta"].get("evidencia")
    if not isinstance(evidencia, str) or not evidencia.strip():
        return None
    return _normalizar_espacios(evidencia) in _normalizar_espacios(texto)


# ---------------------------------------------------------------------------
# Llamada a Ollama
# ---------------------------------------------------------------------------


def _post_chat(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    try:
        r = requests.post(f"{url}/api/chat", json=payload, timeout=TIMEOUT_S)
    except requests.Timeout as e:
        raise LLMConnectionError(f"Timeout ({TIMEOUT_S}s) esperando a {url}") from e
    except requests.ConnectionError as e:
        raise LLMConnectionError(
            f"No se pudo conectar con {url}. ¿Tailscale activo? "
            "¿Ollama arrancado con OLLAMA_HOST=0.0.0.0?"
        ) from e
    if r.status_code != 200:
        raise LLMConnectionError(f"HTTP {r.status_code} desde Ollama: {r.text[:500]}")
    return r.json()


def _metricas(resp: dict[str, Any], tiempo_pared: float) -> dict[str, Any]:
    ns = 1e9
    tokens_salida = resp.get("eval_count", 0)
    dur_salida = resp.get("eval_duration", 0)
    return {
        "tiempo_pared_s": round(tiempo_pared, 3),
        "tiempo_total_s": round(resp.get("total_duration", 0) / ns, 3),
        "carga_modelo_s": round(resp.get("load_duration", 0) / ns, 3),
        "tokens_prompt": resp.get("prompt_eval_count", 0),
        "tokens_salida": tokens_salida,
        "tokens_por_s": (
            round(tokens_salida / (dur_salida / ns), 2) if dur_salida else None
        ),
    }


def _extraer_datos(mensaje: dict[str, Any], modo: str) -> tuple[Any, str, bool]:
    """Devuelve (datos, crudo, json_valido). Sin reparación de ningún tipo."""
    if modo == "format":
        crudo = mensaje.get("content", "")
        try:
            return json.loads(crudo), crudo, True
        except json.JSONDecodeError:
            return None, crudo, False

    # modo == "tools"
    llamadas = mensaje.get("tool_calls") or []
    if not llamadas:
        # El modelo contestó en texto en vez de llamar a la herramienta.
        return None, mensaje.get("content", ""), False
    funcion = llamadas[0].get("function", {})
    if funcion.get("name") != NOMBRE_TOOL:
        return None, json.dumps(llamadas, ensure_ascii=False), False
    args = funcion.get("arguments")
    if isinstance(args, dict):
        return args, json.dumps(args, ensure_ascii=False), True
    if isinstance(args, str):
        try:
            return json.loads(args), args, True
        except json.JSONDecodeError:
            return None, args, False
    return None, str(args), False


def extraer(
    texto: str,
    modo: str = "format",
    *,
    url: str | None = None,
    modelo: str | None = None,
    schema: dict[str, Any] | None = None,
    plantilla: str | None = None,
) -> ResultadoLlamada:
    """Una llamada al modelo local para un ticket. Sin reintentos."""
    if modo not in MODOS:
        raise ConfigError(f"Modo '{modo}' no válido. Opciones: {', '.join(MODOS)}")
    if url is None or modelo is None:
        url_env, modelo_env = cargar_config()
        url, modelo = url or url_env, modelo or modelo_env

    schema = schema if schema is not None else cargar_schema()
    plantilla = (
        plantilla if plantilla is not None else RUTA_PROMPT.read_text(encoding="utf-8")
    )

    payload: dict[str, Any] = {
        "model": modelo,
        "messages": construir_mensajes(texto, schema, plantilla),
        "stream": False,
        "options": OPCIONES_GENERACION,
    }
    if modo == "format":
        payload["format"] = schema_para_ollama(schema)
    else:
        payload["tools"] = [
            {
                "type": "function",
                "function": {
                    "name": NOMBRE_TOOL,
                    "description": "Registra la información estructurada extraída del ticket.",
                    "parameters": schema_para_ollama(schema),
                },
            }
        ]

    t0 = time.perf_counter()
    resp = _post_chat(url, payload)
    tiempo = time.perf_counter() - t0

    datos, crudo, json_valido = _extraer_datos(resp.get("message", {}), modo)
    return ResultadoLlamada(
        modo=modo,
        modelo=modelo,
        url=url,
        datos=datos,
        crudo=crudo,
        json_valido=json_valido,
        errores_esquema=validar_esquema(datos, schema) if json_valido else [],
        evidencia_literal=comprobar_evidencia(datos, texto),
        metricas=_metricas(resp, tiempo),
    )
