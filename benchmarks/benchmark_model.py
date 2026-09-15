"""
benchmark_model.py
-------------------

Benchmark de un modelo local (14B o 32B) sobre los tickets con ground truth,
para la decisión de modelo de la Semana 1 (documind.md).

Uso:
    DOCUMIND_OLLAMA_URL=http://<ip-o-nombre-tailscale>:11434 \
    python benchmarks/benchmark_model.py --model qwen2.5:14b-instruct-q4_K_M --nodo amd

    # Misma corrida en el Mac, comprobando que es comparable con la del AMD
    # (mismo digest, esquema, tickets, ground truth y opciones):
    python benchmarks/benchmark_model.py --model qwen2.5:14b-instruct-q4_K_M --nodo mac \
        --referencia benchmarks/results_qwen2.5_14b-instruct-q4_K_M_amd_<marca>.json

    # Recalcular la precisión contra el ground truth actual, sin volver a llamar
    # al modelo (útil mientras el ground truth sigue en revisión):
    python benchmarks/benchmark_model.py --rescore benchmarks/results_<...>.json

Protocolo (docs/nodo-principal-ubuntu-2604.md, §7):
    - OLLAMA_NUM_PARALLEL=1 en el servicio durante el benchmark (override de
      systemd + restart; comprobar con `systemctl show ollama -p Environment`).
    - Un modelo cada vez. `ollama stop <modelo>` antes de cada corrida, para que
      el calentamiento parta de un modelo recién cargado.
    - Nadie más usando el servidor mientras corre.

Qué mide:
    - Tasa de JSON válido a la primera, en dos modos (ver abajo). No se repara nada.
    - Precisión por campo: exact-match SOLO en los campos enum (categoria,
      prioridad, sentimiento). En resumen/producto/accion el exact-match contra
      un texto redactado a mano es casi siempre falso para cualquier modelo, así
      que se guarda aparte como orientativo y no entra en la precisión.
    - Calidad no cubierta por el exact-match: evidencia literal (meta.evidencia
      está contenida en el ticket), accion reducida a una palabra y accion de
      relleno ("N/A", "ninguna"...).
    - Tiempo por documento (reloj de pared) y tokens/s (según Ollama).
    - Con --referencia: concordancia campo a campo con otra corrida (p. ej.
      AMD vs Mac), para cuantificar la divergencia entre backends.

Modo "forzado" vs "libre":
    Con `format=schema`, Ollama restringe la decodificación por gramática y la
    tasa de JSON válido tiende a ~100% en cualquier modelo: deja de discriminar
    entre 14B y 32B. Por eso cada ticket se llama dos veces: una con `format`
    (modo "forzado", el que se usará en producción) y otra sin él, solo con el
    esquema descrito en el prompt (modo "libre"). El modo libre mide fiabilidad
    real del modelo; los fallos se clasifican por tipo porque no es lo mismo un
    JSON envuelto en ```json (trivial de reparar en Semana 2) que uno roto.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
TICKETS_DIR = REPO_ROOT / "data" / "tickets"
GROUND_TRUTH_DIR = REPO_ROOT / "data" / "ground_truth"
SCHEMA_PATH = REPO_ROOT / "documind_schema.json"
RESULTS_DIR = REPO_ROOT / "benchmarks"

# Campos de negocio. "meta" se excluye: es depuración, no extracción a puntuar.
ENUM_FIELDS = ["categoria", "prioridad", "sentimiento"]
FREE_TEXT_FIELDS = ["resumen", "producto", "accion"]

SYSTEM_PROMPT_TEMPLATE = (
    "Eres un extractor de información estructurada sobre tickets de "
    "soporte técnico. Devuelve únicamente JSON conforme a este esquema, "
    "sin texto adicional, sin explicaciones, sin backticks de markdown:\n\n"
    "{schema_json}"
)

# Mismas opciones en ambos nodos y ambos modelos.
OPTIONS: dict[str, Any] = {
    "temperature": 0,
    "seed": 42,
    "num_ctx": 4096,
    # Tope de generación. Sin él (default -1), un modelo que entra en bucle en
    # modo libre genera hasta el timeout. La salida esperada son unos pocos
    # cientos de tokens; si una respuesta llega al tope se clasifica como
    # "truncado_num_predict".
    "num_predict": 1024,
}

TIMEOUT_S = 300


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def huella(path: Path) -> str:
    """Hash corto del fichero: deja trazado contra qué versión del ground
    truth / esquema se puntuó cada corrida."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def normalizar_host(valor: str) -> str:
    """Convierte el valor de DOCUMIND_OLLAMA_URL (o --host) en una URL usable
    por requests.

    Tolera las formas habituales de escribir el endpoint: sin esquema
    ("100.x.y.z:11434", como lo acepta el CLI de Ollama) o copiando la
    dirección de escucha del servidor ("0.0.0.0:11434"). requests necesita
    esquema y no puede conectar a 0.0.0.0.
    """
    v = valor.strip().rstrip("/")
    if "://" not in v:
        v = "http://" + v
    u = urlparse(v)
    host = u.hostname or "localhost"
    if host in ("0.0.0.0", "::"):
        host = "127.0.0.1"
    if ":" in host:  # literal IPv6
        host = f"[{host}]"
    return f"{u.scheme}://{host}:{u.port or 11434}"


def _media(valores: list[float]) -> float | None:
    return round(statistics.fmean(valores), 2) if valores else None


def _ratio(aciertos: int, total: int) -> float | None:
    return round(aciertos / total, 2) if total else None


# ---------------------------------------------------------------------------
# Calidad fuera del exact-match
# ---------------------------------------------------------------------------

# Todas las variantes de comilla cuentan como la misma: un modelo que cambia
# "..." por '...' para no escaparlas en JSON no se está inventando nada.
_COMILLAS = str.maketrans(
    {c: '"' for c in "\u201c\u201d\u00ab\u00bb\u201e\u2018\u2019'`\u00b4"}
)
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


def _normalizar(texto: str) -> str:
    return " ".join(texto.translate(_COMILLAS).split()).casefold()


def evidencia_literal(evidencia: str, ticket: str) -> bool:
    """True si la evidencia aparece tal cual en el ticket.

    Tolera diferencias de comillas, espacios, mayúsculas y signos en los
    extremos. NO tolera tildes, erratas, paráfrasis ni fragmentos unidos:
    eso es precisamente lo que el campo existe para detectar.
    """
    e = _normalizar(evidencia).strip(' ".,;:')
    return bool(e) and e in _normalizar(ticket)


def evaluar_calidad(extraido: Any, ticket: str) -> dict[str, bool]:
    d = extraido if isinstance(extraido, dict) else {}
    meta = d.get("meta") if isinstance(d.get("meta"), dict) else {}
    evidencia = meta.get("evidencia")
    accion = d.get("accion") if isinstance(d.get("accion"), str) else ""
    relleno = _normalizar(accion).strip(" .") in _RELLENO
    return {
        "evidencia_literal": isinstance(evidencia, str)
        and evidencia_literal(evidencia, ticket),
        "accion_relleno": bool(d) and relleno,
        "accion_una_palabra": not relleno and len(accion.split()) == 1,
    }


# ---------------------------------------------------------------------------
# Esquema y validación
# ---------------------------------------------------------------------------

_CLAVES_SOPORTADAS = {
    "$schema",
    "title",
    "description",
    "type",
    "properties",
    "required",
    "additionalProperties",
    "enum",
    "items",
}
_TIPOS = {"object": dict, "array": list, "string": str}


def _comprobar_soporte(schema: dict[str, Any], ruta: str = "<raíz>") -> None:
    """Falla en la carga si el esquema usa algo que validar_esquema no sabe
    comprobar (p. ej. si alguien añade minLength). Mejor romper aquí que
    contar como válidas salidas que no lo son."""
    no_soportadas = set(schema) - _CLAVES_SOPORTADAS
    if no_soportadas:
        raise SystemExit(
            f"El esquema usa {sorted(no_soportadas)} en {ruta} y validar_esquema "
            "no lo comprueba. Amplía el validador antes de medir."
        )
    if "type" in schema and schema["type"] not in _TIPOS:
        raise SystemExit(f"Tipo '{schema['type']}' no soportado en {ruta}.")
    for campo, sub in schema.get("properties", {}).items():
        _comprobar_soporte(sub, f"{ruta}.{campo}")
    if "items" in schema:
        _comprobar_soporte(schema["items"], f"{ruta}[]")


def cargar_schema() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    _comprobar_soporte(schema)
    return schema


def validar_esquema(
    data: Any, schema: dict[str, Any], ruta: str = "<raíz>"
) -> list[str]:
    """Validación contra el esquema: tipos, required, enum, additionalProperties
    e items, recursiva (incluye meta y meta.omitidos).

    La versión anterior solo miraba required y enum de primer nivel: en modo
    libre daba por válido un JSON con campos extra o con meta.omitidos mal
    formado, inflando justo la tasa que discrimina 14B vs 32B.
    La validación pydantic del pipeline sigue siendo tarea del rol B (Semana 3).
    """
    tipo = schema.get("type")
    if tipo and not isinstance(data, _TIPOS[tipo]):
        return [f"{ruta}: se esperaba {tipo}, llegó {type(data).__name__}"]

    errores: list[str] = []
    if "enum" in schema and data not in schema["enum"]:
        errores.append(f"{ruta}: {data!r} no está en el enum {schema['enum']}")

    if isinstance(data, dict):
        props = schema.get("properties", {})
        for campo in schema.get("required", []):
            if campo not in data:
                errores.append(f"{ruta}: falta el campo requerido '{campo}'")
        if schema.get("additionalProperties") is False:
            for campo in data:
                if campo not in props:
                    errores.append(f"{ruta}: campo no permitido '{campo}'")
        for campo, sub in props.items():
            if campo in data:
                hija = campo if ruta == "<raíz>" else f"{ruta}.{campo}"
                errores.extend(validar_esquema(data[campo], sub, hija))

    if isinstance(data, list) and "items" in schema:
        for i, elem in enumerate(data):
            errores.extend(validar_esquema(elem, schema["items"], f"{ruta}[{i}]"))

    return errores


def system_prompt(schema: dict[str, Any]) -> str:
    return SYSTEM_PROMPT_TEMPLATE.format(
        schema_json=json.dumps(schema, ensure_ascii=False, indent=2)
    )


# ---------------------------------------------------------------------------
# Ollama
# ---------------------------------------------------------------------------


def post_ollama(host: str, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
    resp = requests.post(f"{host}{endpoint}", json=payload, timeout=TIMEOUT_S)
    if resp.status_code == 404:
        raise SystemExit(
            f"Ollama devolvió 404: {resp.text.strip()}\n"
            "¿Nombre del modelo correcto? Compruébalo con `ollama list` en el servidor."
        )
    resp.raise_for_status()
    return resp.json()


def estado_en_memoria(host: str, modelo: str) -> dict[str, Any] | None:
    resp = requests.get(f"{host}/api/ps", timeout=30)
    resp.raise_for_status()
    for m in resp.json().get("models", []):
        if modelo in (m.get("name"), m.get("model")):
            return m
    return None


def calentar_y_verificar(
    modelo: str,
    host: str,
    schema: dict[str, Any],
    textos: list[str],
    ignorar_spill: bool,
    nodo: str,
) -> dict[str, Any]:
    """Carga el modelo y comprueba que la corrida va a ser válida.

    1. Calienta con el system prompt real y el ticket más largo. Así el tiempo
       de carga de pesos no cae en el primer ticket, y el prefijo del system
       prompt queda en caché igual para todos los tickets medidos (con un
       "hola" sin system, el primer ticket pagaría más prompt eval que el resto).
    2. Con ese prompt comprueba que ticket + num_predict caben en num_ctx:
       si no, Ollama truncaría el prompt sin avisar. Fiable si el modelo parte
       recién cargado (`ollama stop` antes), porque si no parte del prompt
       puede venir de caché y el recuento sale bajo.
    3. Con /api/ps comprueba que el modelo está 100% en VRAM. Si hay spill a
       CPU, los tiempos miden eso y no el modelo: se aborta.
    """
    version_resp = requests.get(f"{host}/api/version", timeout=30)
    version_resp.raise_for_status()

    body = post_ollama(
        host,
        "/api/generate",
        {
            "model": modelo,
            "system": system_prompt(schema),
            "prompt": max(textos, key=len),
            "stream": False,
            "options": {**OPTIONS, "num_predict": 1},
        },
    )

    prompt_tokens = body.get("prompt_eval_count", 0)
    print(f"   prompt más largo: {prompt_tokens} tokens (num_ctx={OPTIONS['num_ctx']})")
    if prompt_tokens + OPTIONS["num_predict"] > OPTIONS["num_ctx"]:
        raise SystemExit(
            f"El prompt más largo ocupa {prompt_tokens} tokens y con "
            f"num_predict={OPTIONS['num_predict']} no cabe en num_ctx="
            f"{OPTIONS['num_ctx']}. Ollama truncaría sin avisar."
        )

    entorno: dict[str, Any] = {
        "ollama_version": version_resp.json().get("version"),
        "prompt_tokens_ticket_mas_largo": prompt_tokens,
    }

    cargado = estado_en_memoria(host, modelo)
    if cargado is None:
        print(
            "[AVISO] /api/ps no lista el modelo: no se puede verificar que esté 100% en GPU."
        )
        return entorno

    size, size_vram = cargado.get("size", 0), cargado.get("size_vram", 0)
    detalles = cargado.get("details", {})
    entorno.update(
        {
            "digest": cargado.get("digest"),
            "parameter_size": detalles.get("parameter_size"),
            "quantization_level": detalles.get("quantization_level"),
            "size_bytes": size,
            "size_vram_bytes": size_vram,
            "en_gpu_100": bool(size) and size_vram >= size,
        }
    )
    print(
        f"   {entorno['parameter_size']} {entorno['quantization_level']} · "
        f"VRAM {size_vram / 2**30:.1f}/{size / 2**30:.1f} GiB · Ollama {entorno['ollama_version']}"
    )

    if not entorno["en_gpu_100"]:
        pct = 100 * size_vram / size if size else 0
        if nodo == "mac":
            remedio = (
                "En el Mac: cierra Docker Desktop y el resto de apps, sube el límite de "
                "memoria de GPU (sudo sysctl iogpu.wired_limit_mb=...) y reinicia `ollama serve`."
            )
        else:
            remedio = "¿Está OLLAMA_NUM_PARALLEL=1 aplicado y el servicio reiniciado?"
        msg = (
            f"El modelo está al {pct:.0f}% en GPU (spill a CPU): los tiempos no "
            f"serían comparables. {remedio}"
        )
        if not ignorar_spill:
            raise SystemExit(msg)
        print(f"[AVISO] {msg}")

    return entorno


def llamar_modelo(
    modelo: str,
    ticket_texto: str,
    schema: dict[str, Any],
    host: str,
    forzar: bool,
) -> dict[str, Any]:
    """forzar=True  -> `format=schema` (decodificación restringida, producción).
    forzar=False -> sin `format`; el esquema solo va como texto en el prompt."""
    payload: dict[str, Any] = {
        "model": modelo,
        "system": system_prompt(schema),
        "prompt": ticket_texto,
        "stream": False,
        "options": OPTIONS,
    }
    if forzar:
        payload["format"] = schema

    inicio = time.perf_counter()
    body = post_ollama(host, "/api/generate", payload)
    duracion = time.perf_counter() - inicio

    ns = 1e9
    eval_count = body.get("eval_count", 0)
    eval_s = body.get("eval_duration", 0) / ns

    return {
        "texto_crudo": body.get("response", ""),
        # Reloj de pared: incluye red y cola si alguien más usa el servidor.
        "tiempo_s": round(duracion, 2),
        # Tiempos internos de Ollama: no incluyen cola. load_s > 0 en un ticket
        # significa que el modelo se recargó a mitad de corrida.
        "load_s": round(body.get("load_duration", 0) / ns, 2),
        "prompt_eval_s": round(body.get("prompt_eval_duration", 0) / ns, 2),
        "eval_s": round(eval_s, 2),
        "tokens_generados": eval_count,
        "tokens_por_s": round(eval_count / eval_s, 1) if eval_s else None,
        "done_reason": body.get("done_reason"),
    }


# ---------------------------------------------------------------------------
# Análisis y puntuación
# ---------------------------------------------------------------------------


def clasificar_fallo_parseo(
    texto: str, error: json.JSONDecodeError, done_reason: str | None
) -> str:
    t = texto.strip()
    if done_reason == "length":
        return "truncado_num_predict"
    if not t:
        return "respuesta_vacia"
    if t.startswith("```"):
        return "envuelto_en_markdown"
    if not t.startswith(("{", "[")):
        return "texto_antes_del_json"
    if error.msg.startswith("Extra data"):
        return "texto_despues_del_json"
    return "json_malformado"


def analizar_respuesta(
    salida: dict[str, Any], schema: dict[str, Any]
) -> dict[str, Any]:
    texto = salida["texto_crudo"]
    extraido: Any = None
    parseado = False
    tipo_fallo: str | None = None
    errores: list[str] = []

    try:
        extraido = json.loads(texto)
        parseado = True
    except json.JSONDecodeError as e:
        errores = [f"JSON no parseable: {e}"]
        tipo_fallo = clasificar_fallo_parseo(texto, e, salida["done_reason"])
    else:
        errores = validar_esquema(extraido, schema)
        if errores:
            tipo_fallo = "no_cumple_esquema"

    metricas = {k: v for k, v in salida.items() if k != "texto_crudo"}
    return {
        "json_valido_a_la_primera": tipo_fallo is None,
        "tipo_fallo": tipo_fallo,
        "errores_schema": errores,
        **metricas,
        # El texto crudo solo se guarda si no parseó: es lo que hay que mirar a mano.
        "texto_crudo": None if parseado else texto,
        "extraido": extraido,
    }


def puntuar(extraido: Any, esperado: dict[str, Any]) -> dict[str, dict[str, bool]]:
    """Exact-match por campo. Una salida no parseable cuenta como fallo en
    todos los campos (antes se excluía del denominador e inflaba la precisión)."""
    d = extraido if isinstance(extraido, dict) else {}
    return {
        "enum": {c: d.get(c) == esperado.get(c) for c in ENUM_FIELDS if c in esperado},
        "texto_libre_orientativo": {
            c: d.get(c) == esperado.get(c) for c in FREE_TEXT_FIELDS if c in esperado
        },
    }


def agregar(detalle: list[dict[str, Any]]) -> dict[str, Any]:
    agregado: dict[str, Any] = {
        "llamadas_fallidas": sum(1 for d in detalle if d.get("error_llamada")),
    }
    for modo in ("forzado", "libre"):
        ok = [d[modo] for d in detalle if d.get(modo)]
        validos = sum(1 for r in ok if r["json_valido_a_la_primera"])

        precision = {}
        for c in ENUM_FIELDS:
            vals = [
                r["puntuacion"]["enum"][c] for r in ok if c in r["puntuacion"]["enum"]
            ]
            precision[c] = _ratio(sum(vals), len(vals))

        orientativo = {}
        for c in FREE_TEXT_FIELDS:
            vals = [
                r["puntuacion"]["texto_libre_orientativo"][c]
                for r in ok
                if c in r["puntuacion"]["texto_libre_orientativo"]
            ]
            orientativo[c] = _ratio(sum(vals), len(vals))

        agregado[modo] = {
            "n": len(ok),
            "json_valido_a_la_primera": f"{validos}/{len(ok)}",
            "tasa_json_valido": _ratio(validos, len(ok)),
            "fallos_por_tipo": dict(
                Counter(r["tipo_fallo"] for r in ok if r["tipo_fallo"])
            ),
            "tiempo_medio_s": _media([r["tiempo_s"] for r in ok]),
            "tiempo_max_s": max((r["tiempo_s"] for r in ok), default=None),
            "tokens_por_s_medio": _media(
                [r["tokens_por_s"] for r in ok if r["tokens_por_s"]]
            ),
            "recargas_detectadas": sum(1 for r in ok if r["load_s"] > 0.5),
            "calidad": {
                clave: f"{sum(1 for r in ok if r.get('calidad', {}).get(clave))}/{len(ok)}"
                for clave in (
                    "evidencia_literal",
                    "accion_una_palabra",
                    "accion_relleno",
                )
            },
            "precision_enum": precision,
            "exact_match_texto_libre_orientativo": orientativo,
        }
    return agregado


# ---------------------------------------------------------------------------
# Corridas
# ---------------------------------------------------------------------------


def listar_tickets() -> list[str]:
    """Todos los tickets .txt que tienen ground truth. El listado queda
    guardado en el resumen: 14B y 32B deben haberse medido sobre el mismo."""
    tickets = sorted(p.stem for p in TICKETS_DIR.glob("*.txt"))
    con_gt = []
    for t in tickets:
        if (GROUND_TRUTH_DIR / f"{t}.json").exists():
            con_gt.append(t)
        else:
            print(f"[AVISO] {t} no tiene ground truth, se omite.")
    return con_gt


def verificar_ground_truth(
    tickets: list[str], textos: dict[str, str], schema: dict[str, Any]
) -> None:
    """Puerta de calidad del ground truth antes de gastar tiempo de GPU.

    - Si un fichero no cumple el esquema, se aborta: un enum mal escrito en la
      referencia falsea la precisión de los dos modelos por igual.
    - Si la evidencia no es literal, solo se avisa: meta no se puntúa, pero ese
      ground truth no sirve como ejemplo few-shot de evidencia literal.
    """
    invalidos, no_literales = [], []
    for t in tickets:
        esperado = json.loads(
            (GROUND_TRUTH_DIR / f"{t}.json").read_text(encoding="utf-8")
        )
        errores = validar_esquema(esperado, schema)
        if errores:
            invalidos.append(f"{t}: {'; '.join(errores)}")
            continue
        if not evidencia_literal(esperado["meta"]["evidencia"], textos[t]):
            no_literales.append(t)
    if invalidos:
        raise SystemExit(
            "Ground truth que no cumple el esquema:\n  " + "\n  ".join(invalidos)
        )
    if no_literales:
        print(
            f"[AVISO] Ground truth con meta.evidencia no literal: {', '.join(no_literales)}"
        )


def verificar_referencia(
    ref: dict[str, Any], cabecera: dict[str, Any], gt_hashes: dict[str, str]
) -> None:
    """Aborta si la corrida de referencia no es comparable con la actual."""
    r = ref["resumen"]
    problemas = []
    for clave in ("modelo", "schema_sha", "tickets", "opciones"):
        if r.get(clave) != cabecera[clave]:
            problemas.append(
                f"{clave}: referencia={r.get(clave)!r} actual={cabecera[clave]!r}"
            )
    digest_ref = r.get("entorno", {}).get("digest")
    digest_act = cabecera["entorno"].get("digest")
    if not digest_ref or digest_ref != digest_act:
        problemas.append(
            f"digest del modelo: referencia={digest_ref} actual={digest_act}"
        )
    gt_ref = {d["ticket"]: d.get("ground_truth_sha") for d in ref["detalle"]}
    distintos = [t for t, h in gt_hashes.items() if gt_ref.get(t) != h]
    if distintos:
        problemas.append(f"ground truth distinto en: {', '.join(distintos)}")
    if r.get("entorno", {}).get("ollama_version") != cabecera["entorno"].get(
        "ollama_version"
    ):
        print(
            "[AVISO] Versión de Ollama distinta a la referencia "
            f"({r['entorno'].get('ollama_version')} vs {cabecera['entorno'].get('ollama_version')}): "
            "puede cambiar el llama.cpp interno. Anótalo junto a los resultados."
        )
    if r.get("nodo") == cabecera["nodo"]:
        print(
            "[AVISO] La referencia es del mismo nodo: esto mide repetibilidad, no divergencia entre backends."
        )
    if problemas:
        raise SystemExit("La referencia no es comparable:\n  " + "\n  ".join(problemas))


def concordancia(
    detalle: list[dict[str, Any]], ref_detalle: list[dict[str, Any]]
) -> dict[str, Any]:
    """Fracción de tickets en la que cada campo coincide exactamente con la
    corrida de referencia. No dice quién acierta: dice cuánto divergen."""
    por_ticket = {d["ticket"]: d for d in ref_detalle}
    salida: dict[str, Any] = {}
    for modo in ("forzado", "libre"):
        pares = [
            (d[modo]["extraido"], por_ticket[d["ticket"]][modo]["extraido"])
            for d in detalle
            if d.get(modo) and (por_ticket.get(d["ticket"]) or {}).get(modo)
        ]
        pares = [
            (a, b) for a, b in pares if isinstance(a, dict) and isinstance(b, dict)
        ]
        bloque = {
            c: _ratio(sum(1 for a, b in pares if a.get(c) == b.get(c)), len(pares))
            for c in ENUM_FIELDS + FREE_TEXT_FIELDS
        }
        bloque["salida_identica"] = _ratio(
            sum(1 for a, b in pares if a == b), len(pares)
        )
        bloque["n"] = len(pares)
        salida[modo] = bloque
    return salida


def guardar(
    path: Path, cabecera: dict[str, Any], detalle: list[dict[str, Any]]
) -> dict[str, Any]:
    datos = {"resumen": {**cabecera, **agregar(detalle)}, "detalle": detalle}
    path.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
    return datos


def ejecutar_benchmark(
    modelo: str, host: str, nodo: str, ignorar_spill: bool, referencia: Path | None
) -> None:
    schema = cargar_schema()
    tickets = listar_tickets()
    if not tickets:
        raise SystemExit(f"No hay tickets con ground truth en {TICKETS_DIR}.")
    textos = {
        t: (TICKETS_DIR / f"{t}.txt").read_text(encoding="utf-8") for t in tickets
    }
    verificar_ground_truth(tickets, textos, schema)
    gt_hashes = {t: huella(GROUND_TRUTH_DIR / f"{t}.json") for t in tickets}
    ref = json.loads(referencia.read_text(encoding="utf-8")) if referencia else None

    print(f"Servidor: {host} · nodo: {nodo} · {len(tickets)} tickets")
    print(f"Calentando {modelo}...")
    entorno = calentar_y_verificar(
        modelo, host, schema, list(textos.values()), ignorar_spill, nodo
    )

    RESULTS_DIR.mkdir(exist_ok=True)
    slug = modelo.replace(":", "_").replace("/", "_")
    marca = datetime.now().strftime("%Y%m%d-%H%M")
    salida_path = RESULTS_DIR / f"results_{slug}_{nodo}_{marca}.json"

    cabecera = {
        "modelo": modelo,
        "nodo": nodo,
        "host": host,
        "inicio": ahora(),
        "opciones": OPTIONS,
        "timeout_s": TIMEOUT_S,
        "schema_sha": huella(SCHEMA_PATH),
        "tickets": tickets,
        "spill_ignorado": ignorar_spill,
        "entorno": entorno,
    }
    if ref:
        verificar_referencia(ref, cabecera, gt_hashes)
        cabecera["referencia"] = referencia.name
    detalle: list[dict[str, Any]] = []

    for t in tickets:
        gt_path = GROUND_TRUTH_DIR / f"{t}.json"
        esperado = json.loads(gt_path.read_text(encoding="utf-8"))
        item: dict[str, Any] = {
            "ticket": t,
            "ground_truth_sha": gt_hashes[t],
            "forzado": None,
            "libre": None,
            "error_llamada": None,
        }
        try:
            for modo, forzar in (("forzado", True), ("libre", False)):
                print(f"-> {t} ({modo})...")
                r = analizar_respuesta(
                    llamar_modelo(modelo, textos[t], schema, host, forzar), schema
                )
                r["puntuacion"] = puntuar(r["extraido"], esperado)
                r["calidad"] = evaluar_calidad(r["extraido"], textos[t])
                item[modo] = r
        except requests.RequestException as e:
            item["error_llamada"] = f"{type(e).__name__}: {e}"
            print(f"[ERROR] {t}: {item['error_llamada']}")

        detalle.append(item)
        # Guardado incremental: un fallo a mitad no tira la corrida entera.
        datos = guardar(salida_path, cabecera, detalle)

    datos["resumen"]["fin"] = ahora()
    if ref:
        datos["resumen"]["concordancia_con_referencia"] = concordancia(
            detalle, ref["detalle"]
        )
    salida_path.write_text(
        json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("\n=== RESUMEN ===")
    resumen_corto = {
        k: v for k, v in datos["resumen"].items() if k not in ("tickets", "opciones")
    }
    print(json.dumps(resumen_corto, indent=2, ensure_ascii=False))
    if datos["resumen"]["llamadas_fallidas"]:
        print(
            "\n[AVISO] Hubo llamadas fallidas: esta corrida no debería usarse como métrica oficial."
        )
    print(f"\nGuardado en {salida_path}")


def rescore(path: Path) -> None:
    datos = json.loads(path.read_text(encoding="utf-8"))
    for d in datos["detalle"]:
        gt_path = GROUND_TRUTH_DIR / f"{d['ticket']}.json"
        if not gt_path.exists():
            print(
                f"[AVISO] {d['ticket']} ya no tiene ground truth; se mantiene la puntuación anterior."
            )
            continue
        esperado = json.loads(gt_path.read_text(encoding="utf-8"))
        ticket_texto = (TICKETS_DIR / f"{d['ticket']}.txt").read_text(encoding="utf-8")
        d["ground_truth_sha"] = huella(gt_path)
        for modo in ("forzado", "libre"):
            if d.get(modo):
                d[modo]["puntuacion"] = puntuar(d[modo]["extraido"], esperado)
                d[modo]["calidad"] = evaluar_calidad(d[modo]["extraido"], ticket_texto)

    datos["resumen"].update(agregar(datos["detalle"]))
    datos["resumen"]["rescore_en"] = ahora()

    salida = path.with_name(path.stem.removesuffix("_rescore") + "_rescore.json")
    salida.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
    for modo in ("forzado", "libre"):
        print(f"{modo}: precision_enum = {datos['resumen'][modo]['precision_enum']}")
    print(f"Guardado en {salida}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    accion = parser.add_mutually_exclusive_group(required=True)
    accion.add_argument(
        "--model", help="Nombre exacto del modelo en Ollama (ollama list)"
    )
    accion.add_argument(
        "--rescore", type=Path, help="Recalcular precisión de un results_*.json"
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("DOCUMIND_OLLAMA_URL", "localhost:11434"),
        help="Servidor Ollama (por defecto DOCUMIND_OLLAMA_URL). Admite 'ip:puerto' sin esquema.",
    )
    parser.add_argument(
        "--nodo",
        choices=["amd", "mac"],
        help="Qué nodo genera la métrica. Obligatorio con --model: sin valor por defecto "
        "para que una corrida del Mac no quede etiquetada como AMD por olvido.",
    )
    parser.add_argument(
        "--referencia",
        type=Path,
        help="results_*.json de otra corrida con la que verificar comparabilidad y medir concordancia",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=TIMEOUT_S,
        help=f"Timeout por petición en segundos (por defecto {TIMEOUT_S})",
    )
    parser.add_argument(
        "--ignorar-spill",
        action="store_true",
        help="No abortar si el modelo no está 100%% en GPU. Nunca para métricas oficiales.",
    )
    args = parser.parse_args()
    TIMEOUT_S = args.timeout

    if args.model and not args.nodo:
        parser.error("--nodo es obligatorio al lanzar un benchmark (amd o mac)")

    if args.rescore:
        rescore(args.rescore)
    else:
        host = normalizar_host(args.host)
        try:
            ejecutar_benchmark(
                args.model, host, args.nodo, args.ignorar_spill, args.referencia
            )
        except requests.ConnectionError as e:
            raise SystemExit(
                f"No se pudo conectar con {host}: ¿Tailscale activo? ¿servicio levantado?\n{e}"
            )
