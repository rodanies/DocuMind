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

Dos niveles de uso:

    extraer()         Una llamada, sin reintentos ni reparación. Es la pieza
                      con la que se miden las métricas "a la primera".
    extraer_ticket()  La interfaz del pipeline: reintenta, repara y clasifica
                      el resultado en un estado. Es la que usa el lote.

Lo que este módulo NO hace (a propósito):
  - Validación con pydantic -> Semana 3 (rol B). Aquí se valida con
    jsonschema contra documind_schema.json.

Configuración (variables de entorno, nunca hardcodeadas):
  DOCUMIND_OLLAMA_URL   p. ej. http://<host-tailscale>:11434
  DOCUMIND_MODEL        tag exacto de Ollama usado en el benchmark
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import requests
from jsonschema import Draft202012Validator

from calidad import FEEDBACK_POR_AVISO, avisos_de, evaluar_calidad, justifican_reintento
from reparacion import reparar

RAIZ = Path(__file__).resolve().parent.parent
RUTA_SCHEMA = RAIZ / "documind_schema.json"
# v1 desde el 28/9. En la medición oficial rinde igual que la v0 (lo que
# arregla la evidencia es el esquema, no la regla 6), pero es la que usan el
# lote y la referencia de Claude: producción ejecuta lo que se mide.
RUTA_PROMPT = RAIZ / "prompts" / "extraccion_v1.txt"

# Generación determinista: sin esto, dos ejecuciones del mismo ticket no son
# comparables y las métricas miden ruido de muestreo, no el pipeline.
#
# num_ctx = 4096: el prompt más largo medido ocupa 1630 tokens y la salida
# real ronda los 200, así que con num_predict=1024 el techo son ~2650 tokens
# y sobra margen. No se sube porque no hace falta, no por VRAM: con los tres
# slots de OLLAMA_NUM_PARALLEL=3, 8192 llevaría el KV cache de 2,25 a 4,50
# GiB, y cabe. Medido en docs/nodo_principal_ubuntu_2604.md, §7.1.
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

# Reintentos de TRANSPORTE (red, servidor), distintos de los reintentos por
# calidad de la respuesta. Espera exponencial: 1 s, 2 s. Con tres personas
# compartiendo el nodo, el caso típico es que el servidor esté ocupado
# cargando un modelo y responda un momento después.
REINTENTOS_TRANSPORTE = 2
ESPERA_INICIAL_S = 1.0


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
# Resultados
# ---------------------------------------------------------------------------


@dataclass
class ResultadoLlamada:
    """Una llamada suelta al modelo, tal cual respondió."""

    modelo: str
    url: str
    datos: Any  # objeto parseado, o None si no hubo JSON
    crudo: str  # lo que devolvió el modelo, sin tocar
    json_valido: bool  # parseable a la primera, sin reparar nada
    errores_esquema: list[str] = field(default_factory=list)
    # Indicadores de calidad (src/calidad.py). No invalidan la salida.
    calidad: dict[str, bool] = field(default_factory=dict)
    metricas: dict[str, Any] = field(default_factory=dict)
    opciones: dict[str, Any] = field(default_factory=dict)
    # Lo dice Ollama: "length" significa que la generación se cortó al llegar
    # a num_predict, es decir, que la respuesta está incompleta.
    done_reason: str | None = None
    # El prompt no cabía holgadamente en num_ctx. Ollama trunca el prompt en
    # silencio, así que esta es la única señal de que pudo pasar.
    truncado_sospechoso: bool = False

    @property
    def conforme(self) -> bool:
        return self.json_valido and not self.errores_esquema

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["conforme"] = self.conforme
        return d


@dataclass
class ResultadoExtraccion:
    """Lo que devuelve extraer_ticket(): el resultado del ticket completo.

    estado
        "conforme"   JSON válido, conforme al esquema y sin avisos de calidad.
                     `datos` se puede usar sin más.
        "degradado"  Válido y conforme, pero con algún aviso de calidad que no
                     se pudo arreglar. `datos` se entrega igual; `avisos` dice
                     qué cojea. Hay que contarlos, no descartarlos.
        "invalido"   No se logró un JSON conforme ni reintentando ni reparando.
                     `datos` es None y hay que mirar `intentos[-1].crudo`.

    Un fallo de INFRAESTRUCTURA no sale por aquí: se lanza LLMConnectionError,
    igual que document_reader lanza DocumentReadError. Quien procesa el lote
    decide si salta ese ticket o aborta la corrida.
    """

    estado: str
    datos: Any
    avisos: list[str] = field(default_factory=list)
    errores_esquema: list[str] = field(default_factory=list)
    # Una entrada por llamada al modelo. len(intentos) > 1 significa que la
    # capa de reintentos se activó; es el dato con el que se podrá decir
    # cuántas veces hizo falta sobre el lote entero.
    intentos: list[ResultadoLlamada] = field(default_factory=list)
    # Técnicas de reparación aplicadas, si hizo falta reparar.
    reparacion: str | None = None
    prompt: str = ""
    # huella_prompt(): distingue dos versiones del prompt aunque el fichero
    # de la plantilla se llame igual.
    prompt_sha: str = ""

    @property
    def utilizable(self) -> bool:
        """¿Se puede escribir esta extracción en el informe final?"""
        return self.estado in ("conforme", "degradado")

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["utilizable"] = self.utilizable
        d["n_intentos"] = len(self.intentos)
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
    texto: str,
    schema: dict[str, Any],
    plantilla: str,
    extra: list[dict[str, str]] | None = None,
) -> list[dict[str, str]]:
    """Monta los mensajes que se le mandan al modelo.

    El recorrido completo, de fichero a petición:

        documind_schema.json ─┐
                              ├─> describir_campos() ─> "- resumen: Síntesis..."
                              │                         "- categoria: Área..."
                              │                                   │
        prompts/extraccion_v1.txt ──────────────────────────┐     │
          "...devolver un objeto JSON con los campos:"      │     │
          "{{CAMPOS}}"   <────── se sustituye por ──────────┼─────┘
          "Reglas: 1. Usa solo..."                          │
                                                            v
                                          mensaje "system": plantilla ya rellena
                                          mensaje "user":   "Ticket:\\n\\n<texto>"

    El esquema entra dos veces en la petición y por motivos distintos: aquí
    como texto explicativo (las `description`, que el modelo sí lee), y en
    `extraer()` como `format`, que es la gramática que restringe la sintaxis.

    `extra` son los mensajes de un reintento: lo que hay que corregir. Van
    detrás del ticket (ver _mensajes_de_reintento()).
    """
    if "{{CAMPOS}}" not in plantilla:
        raise ConfigError("La plantilla del prompt no contiene el marcador {{CAMPOS}}")
    system = plantilla.replace("{{CAMPOS}}", describir_campos(schema))
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": f"Ticket:\n\n{texto}"},
        *(extra or []),
    ]


def huella_prompt(schema: dict[str, Any], plantilla: str) -> str:
    """Hash corto (12 caracteres hex) de lo que se le manda al modelo como prompt.

    Por qué no basta con hashear el fichero de la plantilla: el prompt real
    es plantilla + describir_campos(schema). Las corridas del benchmark
    20260920-2254 y -2257 tienen la misma huella de plantilla y prompts
    distintos (1598 y 1630 tokens), porque entre una y otra solo cambió
    describir_campos(). Con la huella del fichero, verificar_referencia()
    las habría dado por comparables.

    Se hashea solo el mensaje "system" montado, que es exactamente lo que el
    modelo lee. El resto del esquema (tipos, required...) viaja como `format`
    y ya lo cubre schema_sha: mezclarlos impediría saber cuál de los dos cambió.
    El ticket no entra (se pasa vacío y solo se toma el mensaje "system").

    Límite: tampoco entran el envoltorio "Ticket:\\n\\n" ni el texto de los
    reintentos (FEEDBACK_POR_AVISO y _mensajes_de_reintento()). Al benchmark
    no le afecta, porque hace una sola llamada. En un lote con reintentos,
    dos versiones del feedback comparten huella (ya pasó en ddac2dc), así que
    la versión del feedback se identifica por el commit, que se cita junto a
    las cifras del lote.
    """
    system = construir_mensajes("", schema, plantilla)[0]["content"]
    return hashlib.sha256(system.encode("utf-8")).hexdigest()[:12]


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


def _post_chat(
    url: str, payload: dict[str, Any], reintentos: int = REINTENTOS_TRANSPORTE
) -> dict[str, Any]:
    """POST a /api/chat, reintentando solo lo que puede ser pasajero.

    Qué se reintenta y qué no:
      - timeout, error de conexión, HTTP 5xx -> SÍ. El servidor puede estar
        cargando un modelo, o Tailscale haber tenido un corte breve.
      - HTTP 4xx -> NO. Significa que la petición está mal construida (un
        modelo que no existe, un esquema que Ollama no sabe convertir a
        gramática). Reintentarla devuelve el mismo error tres veces y retrasa
        el fallo real en vez de enseñarlo.
    """
    espera = ESPERA_INICIAL_S
    for intento in range(reintentos + 1):
        try:
            respuesta = requests.post(
                f"{url}/api/chat", json=payload, timeout=TIMEOUT_S
            )
        except requests.Timeout:
            fallo = LLMConnectionError(f"Timeout ({TIMEOUT_S} s) esperando a {url}")
        except requests.ConnectionError:
            fallo = LLMConnectionError(
                f"No se pudo conectar con {url}. ¿Tailscale activo? "
                "¿Ollama arrancado con OLLAMA_HOST=0.0.0.0?"
            )
        else:
            if respuesta.status_code == 200:
                return respuesta.json()
            fallo = LLMConnectionError(
                f"HTTP {respuesta.status_code} desde Ollama: {respuesta.text[:300]}"
            )
            if respuesta.status_code < 500:
                raise fallo

        if intento < reintentos:
            time.sleep(espera)
            espera *= 2

    raise fallo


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
            round(tokens_salida / (duracion_salida / 1e9), 2)
            if duracion_salida
            else None
        ),
    }


def extraer(
    texto: str,
    *,
    url: str | None = None,
    modelo: str | None = None,
    schema: dict[str, Any] | None = None,
    plantilla: str | None = None,
    extra: list[dict[str, str]] | None = None,
) -> ResultadoLlamada:
    """Una llamada al modelo local. Sin reintentos de calidad ni reparación.

    Es la pieza de medir: lo que devuelve es lo que el modelo dio "a la
    primera". Para procesar un ticket de verdad, usa extraer_ticket().
    """
    if url is None or modelo is None:
        url_env, modelo_env = cargar_config()
        url, modelo = url or url_env, modelo or modelo_env

    schema = schema if schema is not None else cargar_schema()
    plantilla = (
        plantilla if plantilla is not None else RUTA_PROMPT.read_text(encoding="utf-8")
    )

    payload: dict[str, Any] = {
        "model": modelo,
        "messages": construir_mensajes(texto, schema, plantilla, extra),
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

    metricas = _metricas(resp, tiempo)
    return ResultadoLlamada(
        modelo=modelo,
        url=url,
        datos=datos,
        crudo=crudo,
        json_valido=json_valido,
        errores_esquema=validar_esquema(datos, schema) if json_valido else [],
        calidad=evaluar_calidad(datos, texto),
        metricas=metricas,
        opciones=OPCIONES_GENERACION,
        done_reason=resp.get("done_reason"),
        # Ollama trunca el prompt en silencio si no cabe. El benchmark lo
        # comprueba antes de medir, pero los tickets que llegan al pipeline no
        # pasan por ese calentamiento: aquí se detecta a posteriori.
        truncado_sospechoso=(
            metricas["tokens_prompt"] + OPCIONES_GENERACION["num_predict"]
            > OPCIONES_GENERACION["num_ctx"]
        ),
    )


# ---------------------------------------------------------------------------
# Interfaz del pipeline
# ---------------------------------------------------------------------------


def _mensajes_de_reintento(problemas: list[str]) -> list[dict[str, str]]:
    """El mensaje que se añade tras el ticket para pedir una corrección.

    La corrección hace que el reintento sea una petición distinta. Con
    temperature=0 y seed=42 una llamada idéntica devolvería el MISMO texto
    carácter a carácter: reintentar sin cambiar la entrada sería gastar GPU
    para recibir el mismo fallo.

    No se le devuelve su respuesta anterior: el modelo se ancla a ella. Con
    la respuesta delante, ticket_09 repitió la misma evidencia carácter a
    carácter incluso con un feedback que citaba los dos trozos mal unidos;
    sin ella, la corrigió (2/10, esquema S3 + prompt v1). Simulado sobre los
    30 tickets, el reintento sin la respuesta anterior cambió un solo enum
    (sentimiento de ticket_05, el ticket inestable de siempre) y no estropeó
    ninguna evidencia literal.

    Se cambia la entrada y no la semilla a propósito. Todo el proyecto se
    apoya en que la misma entrada da la misma salida, que es lo que hace
    comparables las tablas; mover la semilla para "desatascar" al modelo
    rompería esa propiedad justo en el camino más ejecutado.
    """
    return [
        {
            "role": "user",
            "content": "La respuesta anterior tiene estos problemas:\n\n"
            + "\n".join(f"- {p}" for p in problemas)
            + "\n\nCorrígelos y devuelve de nuevo el objeto JSON completo.",
        },
    ]


def extraer_ticket(
    texto: str,
    *,
    prompt: Path | str | None = None,
    max_reintentos: int = 1,
    url: str | None = None,
    modelo: str | None = None,
    schema: dict[str, Any] | None = None,
) -> ResultadoExtraccion:
    """Procesa un ticket de principio a fin. **Esta es la interfaz del pipeline.**

    Args:
        texto: el ticket ya leído (document_reader.read_document lo da así).
        prompt: plantilla a usar. Por defecto prompts/extraccion_v1.txt.
        max_reintentos: llamadas ADICIONALES como mucho. 0 = una sola llamada.
            Por defecto 1: a ~2,6 s por llamada, un lote de 30 tickets con
            reintentos sin techo se va de las manos.

    Devuelve un ResultadoExtraccion, cuyo `estado` dice si la salida es
    utilizable. Mira su docstring para los tres estados.

    Lanza:
        LLMConnectionError: no se pudo hablar con Ollama tras los reintentos
            de transporte. Es el equivalente a DocumentReadError de la lectura:
            captúralo por ticket si no quieres que un fallo tire el lote entero.
        ConfigError: faltan DOCUMIND_OLLAMA_URL o DOCUMIND_MODEL.

    Ejemplo de uso en un lote:

        for fichero in carpeta.glob("*.txt"):
            try:
                res = extraer_ticket(read_document(fichero))
            except LLMError as e:
                registrar_fallo(fichero, e)
                continue
            if res.utilizable:
                guardar(fichero, res.datos, avisos=res.avisos)
            else:
                registrar_invalido(fichero, res.intentos[-1].crudo)
    """
    schema = schema if schema is not None else cargar_schema()
    ruta_prompt = Path(prompt) if prompt is not None else RUTA_PROMPT
    plantilla = ruta_prompt.read_text(encoding="utf-8")

    intentos: list[ResultadoLlamada] = []
    extra: list[dict[str, str]] = []
    datos: Any = None
    reparacion: str | None = None
    errores: list[str] = []
    avisos: list[str] = []

    for numero in range(max_reintentos + 1):
        llamada = extraer(
            texto,
            url=url,
            modelo=modelo,
            schema=schema,
            plantilla=plantilla,
            extra=extra,
        )
        intentos.append(llamada)

        # 1. ¿Hay JSON? Si no parseó, se intenta reparar antes de rendirse.
        datos, reparacion = llamada.datos, None
        if not llamada.json_valido:
            datos, reparacion = reparar(llamada.crudo, llamada.done_reason)

        # 2. ¿Cumple el esquema?
        errores = (
            validar_esquema(datos, schema)
            if datos is not None
            else ["(raíz): la respuesta no contenía JSON reparable"]
        )

        # 3. ¿Pasa la puerta de calidad? (solo tiene sentido si hay objeto)
        avisos = avisos_de(evaluar_calidad(datos, texto)) if not errores else []
        # Medido con num_ctx=512: el modelo vio 258 tokens del prompt y aun así
        # devolvió un JSON conforme y plausible. Por eso el truncado no puede
        # quedarse solo en la llamada: tiene que llegar al estado. No tiene
        # texto en FEEDBACK_POR_AVISO, así que no se reintenta (una
        # conversación más larga cabría aún peor) y queda como "degradado".
        if llamada.truncado_sospechoso and not errores:
            avisos.append("truncado_sospechoso")

        # 4. ¿Merece la pena volver a preguntar?
        problemas = errores or [FEEDBACK_POR_AVISO[a] for a in justifican_reintento(avisos)]
        if not problemas or numero == max_reintentos:
            break
        extra = _mensajes_de_reintento(problemas)

    if errores:
        estado = "invalido"
    elif avisos:
        estado = "degradado"
    else:
        estado = "conforme"

    return ResultadoExtraccion(
        estado=estado,
        datos=None if errores else datos,
        avisos=avisos,
        errores_esquema=errores,
        intentos=intentos,
        reparacion=reparacion,
        prompt=ruta_prompt.name,
        prompt_sha=huella_prompt(schema, plantilla),
    )
