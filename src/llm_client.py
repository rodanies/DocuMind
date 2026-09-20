"""
llm_client.py
-------------

Cliente contra el servidor Ollama del equipo (rol A).

Dado el texto de un ticket, pide al modelo local la extracción estructurada
y devuelve el resultado junto con las métricas de la llamada.

Vía de salida estructurada: **JSON Schema en el parámetro `format` de Ollama**.
Ollama convierte el esquema en una gramática que restringe la decodificación,
así que el modelo no puede emitir un valor fuera de un `enum` ni omitir un
campo obligatorio. La alternativa (tool calling) se midió en la Semana 1 y se
descartó: mismo resultado con un 46% más de tokens de entrada. El razonamiento
está en documind.md, la medición en output/primera_llamada/ticket_05.tools.json
y el código en el historial de git.

Lo que este módulo NO hace (a propósito):
  - Reintentos y reparación de JSON  -> Semana 2 (en curso).
  - Validación con pydantic          -> Semana 3 (rol B).
    Aquí se valida con jsonschema contra documind_schema.json.

Configuración (variables de entorno, nunca hardcodeadas):
  DOCUMIND_OLLAMA_URL   p. ej. http://<host-tailscale>:11434
  DOCUMIND_MODEL        tag exacto de Ollama usado en el benchmark
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import requests
from jsonschema import Draft202012Validator

from calidad import evaluar_calidad

RAIZ = Path(__file__).resolve().parent.parent
RUTA_SCHEMA = RAIZ / "documind_schema.json"
RUTA_PROMPT = RAIZ / "prompts" / "extraccion_v0.txt"

# Generación determinista: sin esto, dos ejecuciones del mismo ticket no son
# comparables y las métricas miden ruido de muestreo, no el pipeline.
#
# num_ctx = 4096: el prompt más largo medido ocupa 1585 tokens y la salida
# real ronda los 200, así que con num_predict=1024 el techo son ~2600 tokens
# y sobra margen. Subir a 8192 costaría VRAM x3, porque Ollama reserva KV
# cache por cada slot y el servicio corre con OLLAMA_NUM_PARALLEL=3.
#
# num_predict = 1024: tope de generación. Sin él (por defecto -1) un modelo
# que entra en bucle genera hasta agotar el timeout.
OPCIONES_GENERACION: dict[str, Any] = {
    "temperature": 0,
    "seed": 42,
    "num_ctx": 4096,
    "num_predict": 1024,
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
    """Falta alguna variable de entorno o el prompt no tiene el formato esperado."""


class LLMConnectionError(LLMError):
    """No se pudo hablar con Ollama (red, timeout, HTTP != 200)."""


# ---------------------------------------------------------------------------
# Resultado
# ---------------------------------------------------------------------------


@dataclass
class ResultadoLlamada:
    modelo: str
    url: str
    datos: Any  # objeto parseado, o None si no hubo JSON
    crudo: str  # lo que devolvió el modelo, sin tocar
    json_valido: bool  # parseable a la primera
    errores_esquema: list[str] = field(default_factory=list)
    # Indicadores de calidad (src/calidad.py). No invalidan la salida: son
    # los que en el paso 7 decidirán si merece la pena reintentar.
    calidad: dict[str, bool] = field(default_factory=dict)
    metricas: dict[str, Any] = field(default_factory=dict)
    opciones: dict[str, Any] = field(default_factory=dict)

    @property
    def conforme(self) -> bool:
        return self.json_valido and not self.errores_esquema

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["conforme"] = self.conforme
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
    """El esquema sin la clave `$schema`, que Ollama no necesita para construir
    la gramática.

    Devuelve una copia en vez de borrar la clave del original: `cargar_schema()`
    se llama una vez y ese mismo diccionario se reutiliza en todo el lote, así
    que modificarlo aquí se lo cambiaría a todos los que lo comparten.
    Copia superficial, porque solo se quita una clave de primer nivel.
    """
    return {k: v for k, v in schema.items() if k != "$schema"}


def _descripcion(prop: dict[str, Any]) -> str:
    """Texto con el que se le explica un campo al modelo."""
    descripcion = prop.get("description", "").strip()
    # Los valores permitidos están en "enum" si el campo es un valor suelto,
    # o en "items.enum" si es una lista (el caso de meta.omitidos).
    valores = prop.get("enum") or prop.get("items", {}).get("enum")
    if valores:
        descripcion += f" Valores permitidos: {', '.join(valores)}."
    return descripcion


def describir_campos(schema: dict[str, Any]) -> str:
    """Convierte las `description` del esquema en la lista de campos del prompt.

    La gramática de `format` restringe la SINTAXIS, pero el modelo nunca llega
    a ver las `description` del esquema: hay que dárselas en el prompt.
    Generarlas desde el fichero evita que prompt y esquema se desincronicen
    cuando alguien cambie uno de los dos.

    Los campos anidados se escriben indentados bajo su objeto, no aplanados a
    "meta.evidencia". La versión aplanada se midió en la Semana 2 y el modelo
    hacía justo lo que se le pedía: devolver una clave de primer nivel llamada
    literalmente "meta.evidencia". En producción no se notaba porque la
    gramática de `format` impone la estructura correcta, pero eso significaba
    que el prompt describía una forma y el esquema otra.
    """
    lineas = []
    for nombre, prop in schema["properties"].items():
        subcampos = prop.get("properties")
        if subcampos:
            lineas.append(f"- {nombre}: {_descripcion(prop)} Es un objeto que contiene:")
            lineas += [f"    - {sub}: {_descripcion(d)}" for sub, d in subcampos.items()]
        else:
            lineas.append(f"- {nombre}: {_descripcion(prop)}")
    return "\n".join(lineas)


def construir_mensajes(
    texto: str, schema: dict[str, Any], plantilla: str
) -> list[dict[str, str]]:
    """Monta los dos mensajes que se le mandan al modelo.

    El recorrido completo, de fichero a petición:

        documind_schema.json ─┐
                              ├─> describir_campos() ─> "- resumen: Síntesis..."
                              │                         "- categoria: Área..."
                              │                                   │
        prompts/extraccion_v0.txt ──────────────────────────┐     │
          "...devolver un objeto JSON con los campos:"      │     │
          "{{CAMPOS}}"   <────── se sustituye por ──────────┼─────┘
          "Reglas: 1. Usa solo..."                          │
                                                            v
                                          mensaje "system": plantilla ya rellena
                                          mensaje "user":   "Ticket:\\n\\n<texto>"

    El esquema entra dos veces en la petición y por motivos distintos: aquí
    como texto explicativo (las `description`, que el modelo sí lee), y en
    `extraer()` como `format`, que es la gramática que restringe la sintaxis.
    """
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
    """Lista de incumplimientos del esquema, uno por línea: "campo: qué falla".

    Se ordena para que dos corridas con la misma salida produzcan exactamente
    la misma lista. Estos errores se guardan en los JSON de resultados y se
    comparan entre corridas; un orden inestable metería diferencias que no son
    diferencias reales.
    """
    validador = Draft202012Validator(schema)
    return sorted(
        f"{'/'.join(map(str, e.absolute_path)) or '(raíz)'}: {e.message}"
        for e in validador.iter_errors(datos)
    )


# Los indicadores de calidad (evidencia literal, acción de relleno) viven en
# src/calidad.py, compartidos con el benchmark: tienen que medir exactamente
# lo mismo aquí y allí o las tablas del informe no describirían producción.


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


def _segundos(nanosegundos: int) -> float:
    """Ollama informa todas sus duraciones en nanosegundos."""
    return round(nanosegundos / 1e9, 3)


def _metricas(resp: dict[str, Any], tiempo_pared: float) -> dict[str, Any]:
    tokens_salida = resp.get("eval_count", 0)
    duracion_salida = resp.get("eval_duration", 0)
    return {
        "tiempo_pared_s": round(tiempo_pared, 3),
        "tiempo_total_s": _segundos(resp.get("total_duration", 0)),
        "carga_modelo_s": _segundos(resp.get("load_duration", 0)),
        "tokens_prompt": resp.get("prompt_eval_count", 0),
        "tokens_salida": tokens_salida,
        # Tokens por segundo de generación, sin contar la lectura del prompt.
        "tokens_por_s": (
            round(tokens_salida / (duracion_salida / 1e9), 2) if duracion_salida else None
        ),
    }


def extraer(
    texto: str,
    *,
    url: str | None = None,
    modelo: str | None = None,
    schema: dict[str, Any] | None = None,
    plantilla: str | None = None,
) -> ResultadoLlamada:
    """Una llamada al modelo local para un ticket. Sin reintentos."""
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
        "format": schema_para_ollama(schema),
    }

    t0 = time.perf_counter()
    resp = _post_chat(url, payload)
    tiempo = time.perf_counter() - t0

    crudo = resp.get("message", {}).get("content", "")
    try:
        datos: Any = json.loads(crudo)
        json_valido = True
    except json.JSONDecodeError:
        datos, json_valido = None, False

    return ResultadoLlamada(
        modelo=modelo,
        url=url,
        datos=datos,
        crudo=crudo,
        json_valido=json_valido,
        errores_esquema=validar_esquema(datos, schema) if json_valido else [],
        calidad=evaluar_calidad(datos, texto),
        metricas=_metricas(resp, tiempo),
        opciones=OPCIONES_GENERACION,
    )
