r"""
benchmark_model.py
-------------------

Benchmark de un modelo local sobre los tickets con ground truth. Sirvió para
decidir el modelo en la Semana 1 (documind.md) y se sigue usando para medir el
efecto de cualquier cambio en el prompt o en el esquema.

Uso:
    DOCUMIND_OLLAMA_URL=http://<ip-o-nombre-tailscale>:11434 \
    python benchmarks/benchmark_model.py --model qwen2.5:14b-instruct-q4_K_M --nodo amd

    # Misma corrida en el Mac, comprobando que es comparable con la del AMD
    # (mismo digest, esquema, prompt, tickets, ground truth y opciones):
    python benchmarks/benchmark_model.py --model qwen2.5:14b-instruct-q4_K_M --nodo mac \
        --referencia benchmarks/results_qwen2.5_14b-instruct-q4_K_M_amd_extraccion_v1_<marca>.json

    # Otra versión del prompt (por defecto, la de producción). Con el mismo
    # esquema y los mismos tickets, lo único que cambia es la plantilla:
    python benchmarks/benchmark_model.py --model qwen2.5:14b-instruct-q4_K_M --nodo amd \
        --prompt prompts/extraccion_v0.txt

    # Variantes neutras del prompt: qué tickets cambian de valor entre corridas
    # que solo difieren en el prompt (la primera es la base). Sin servidor:
    python benchmarks/benchmark_model.py --comparar \
        benchmarks/results_<...>_extraccion_v1_<marca>.json \
        benchmarks/results_<...>_extraccion_v1_orden_<marca>.json

    # Recalcular la precisión contra el ground truth actual, sin volver a llamar
    # al modelo (útil mientras el ground truth sigue en revisión):
    python benchmarks/benchmark_model.py --rescore benchmarks/results_<...>.json

Protocolo (docs/nodo_principal_ubuntu_2604.md, §7):
    - OLLAMA_NUM_PARALLEL=1 en el servicio durante el benchmark (override de
      systemd + restart; comprobar con `systemctl show ollama -p Environment`).
    - Un modelo cada vez. `ollama stop <modelo>` antes de cada corrida, para que
      el calentamiento parta de un modelo recién cargado.
    - Nadie más usando el servidor mientras corre.

Mide exactamente lo que ejecuta producción:
    El prompt, la forma de la petición (/api/chat con dos mensajes), el esquema
    enviado como `format` y las opciones de generación salen todos de
    src/llm_client.py. No se duplica nada aquí. Hasta la Semana 2 este fichero
    tenía su propio prompt, que incrustaba el esquema JSON entero: medía un
    pipeline parecido al de producción, pero no el mismo.

Qué mide:
    - Tasa de JSON válido a la primera, en dos modos (ver abajo). No se repara nada.
    - Precisión por campo: exact-match SOLO en los campos enum (categoria,
      prioridad, sentimiento). En resumen/producto/accion el exact-match contra
      un texto redactado a mano es casi siempre falso para cualquier modelo, así
      que se guarda aparte como orientativo y no entra en la precisión.
    - Calidad no cubierta por el exact-match (src/calidad.py): evidencia literal,
      accion reducida a una palabra y accion de relleno ("N/A", "ninguna"...).
    - Tiempo por documento (reloj de pared) y tokens/s (según Ollama).
    - Con --referencia: concordancia campo a campo con otra corrida (p. ej.
      AMD vs Mac), para cuantificar la divergencia entre backends.

Modo "forzado" vs "libre":
    Con `format=schema`, Ollama restringe la decodificación por gramática y la
    tasa de JSON válido tiende a ~100% en cualquier modelo: deja de discriminar
    entre 14B y 32B. Por eso cada ticket se llama dos veces: una con `format`
    (modo "forzado", el que se usará en producción) y otra sin él, solo con el
    esquema descrito en el prompt (modo "libre"). El modo libre mide fiabilidad
    real del modelo; los fallos se clasifican por tipo (src/reparacion.py)
    porque no es lo mismo un JSON envuelto en ```json que uno roto.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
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
RESULTS_DIR = REPO_ROOT / "benchmarks"

# El código de producción vive en src/ y este script está en benchmarks/, así
# que hay que añadir src/ al camino de búsqueda de módulos antes de importarlo.
# Se hace así, y no empaquetando el proyecto con un pyproject.toml, porque para
# cuatro scripts y tres personas el empaquetado añade más de lo que resuelve.
sys.path.insert(0, str(REPO_ROOT / "src"))

from calidad import evaluar_calidad, evidencia_literal  # noqa: E402
from llm_client import (  # noqa: E402
    OPCIONES_GENERACION,
    RUTA_PROMPT,
    RUTA_SCHEMA,
    cargar_schema,
    construir_mensajes,
    huella_prompt,
    schema_para_ollama,
    validar_esquema,
)
from reparacion import clasificar_fallo_parseo  # noqa: E402

# Campos de negocio. "meta" se excluye: es depuración, no extracción a puntuar.
ENUM_FIELDS = ["categoria", "prioridad", "sentimiento"]
FREE_TEXT_FIELDS = ["resumen", "producto", "accion"]

TIMEOUT_S = 300


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def huella(path: Path) -> str:
    """Hash corto del fichero: deja trazado contra qué versión del ground
    truth / esquema / prompt se puntuó cada corrida."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def normalizar_host(valor: str) -> str:
    """Convierte el valor de DOCUMIND_OLLAMA_URL (o --host) en una URL usable
    por requests.

    Tolera las dos formas habituales de escribir el endpoint: sin esquema
    ("100.x.y.z:11434", como lo acepta el CLI de Ollama) o copiando la
    dirección de escucha del servidor ("0.0.0.0:11434"). requests necesita
    esquema, y 0.0.0.0 significa "escucha en todas las interfaces": es una
    dirección válida para escuchar pero no para conectarse a ella. Lo mismo
    vale para "::" en IPv6, que pasa a ::1. Una dirección IPv6 va entre
    corchetes en la URL; sin ellos, el puerto se confundiría con su último
    grupo.
    """
    v = valor.strip().rstrip("/")
    if "://" not in v:
        v = "http://" + v
    u = urlparse(v)
    host = u.hostname or "localhost"
    if host == "0.0.0.0":
        host = "127.0.0.1"
    if host == "::":
        host = "::1"
    if ":" in host:  # urlparse().hostname devuelve IPv6 sin corchetes
        host = f"[{host}]"
    return f"{u.scheme}://{host}:{u.port or 11434}"


def _media(valores: list[float]) -> float | None:
    return round(statistics.fmean(valores), 2) if valores else None


def _ratio(aciertos: int, total: int) -> float | None:
    return round(aciertos / total, 2) if total else None


# ---------------------------------------------------------------------------
# Ollama
# ---------------------------------------------------------------------------
# Las peticiones se construyen con las mismas piezas que usa src/llm_client.py
# (construir_mensajes, schema_para_ollama, OPCIONES_GENERACION) y van al mismo
# endpoint, /api/chat. Es la única forma de que lo medido aquí describa lo que
# hace el pipeline real.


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
    plantilla: str,
    textos: list[str],
    ignorar_spill: bool,
    nodo: str,
) -> dict[str, Any]:
    """Carga el modelo y comprueba que la corrida va a ser válida.

    1. Calienta con el prompt real y el ticket más largo. Así el tiempo de
       carga de pesos no cae en el primer ticket, y el prefijo del system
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
        "/api/chat",
        {
            "model": modelo,
            "messages": construir_mensajes(max(textos, key=len), schema, plantilla),
            "stream": False,
            # num_predict=1: solo interesa el recuento de tokens del prompt y
            # dejar el modelo cargado, no la respuesta.
            "options": {**OPCIONES_GENERACION, "num_predict": 1},
        },
    )

    num_ctx = OPCIONES_GENERACION["num_ctx"]
    num_predict = OPCIONES_GENERACION["num_predict"]
    prompt_tokens = body.get("prompt_eval_count", 0)
    print(f"   prompt más largo: {prompt_tokens} tokens (num_ctx={num_ctx})")
    if prompt_tokens + num_predict > num_ctx:
        raise SystemExit(
            f"El prompt más largo ocupa {prompt_tokens} tokens y con "
            f"num_predict={num_predict} no cabe en num_ctx={num_ctx}. "
            "Ollama truncaría sin avisar."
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
    plantilla: str,
    host: str,
    forzar: bool,
) -> dict[str, Any]:
    """forzar=True  -> `format=schema` (decodificación restringida, producción).
    forzar=False -> sin `format`; el esquema solo va como texto en el prompt."""
    payload: dict[str, Any] = {
        "model": modelo,
        "messages": construir_mensajes(ticket_texto, schema, plantilla),
        "stream": False,
        "options": OPCIONES_GENERACION,
    }
    if forzar:
        payload["format"] = schema_para_ollama(schema)

    inicio = time.perf_counter()
    body = post_ollama(host, "/api/chat", payload)
    duracion = time.perf_counter() - inicio

    ns = 1e9
    eval_count = body.get("eval_count", 0)
    eval_s = body.get("eval_duration", 0) / ns

    return {
        "texto_crudo": body.get("message", {}).get("content", ""),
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


def _precision_por_campo(
    resultados: list[dict[str, Any]], bloque: str, campos: list[str]
) -> dict[str, float | None]:
    """Fracción de aciertos de cada campo.

    Solo cuentan los tickets cuyo ground truth incluye ese campo: si un fichero
    de referencia no trae "sentimiento", ese ticket no debe entrar ni en el
    numerador ni en el denominador de ese campo.
    """
    precision = {}
    for campo in campos:
        aciertos = [
            r["puntuacion"][bloque][campo]
            for r in resultados
            if campo in r["puntuacion"][bloque]
        ]
        precision[campo] = _ratio(sum(aciertos), len(aciertos))
    return precision


def agregar(detalle: list[dict[str, Any]]) -> dict[str, Any]:
    agregado: dict[str, Any] = {
        "llamadas_fallidas": sum(1 for d in detalle if d.get("error_llamada")),
    }
    for modo in ("forzado", "libre"):
        ok = [d[modo] for d in detalle if d.get(modo)]
        validos = sum(1 for r in ok if r["json_valido_a_la_primera"])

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
            "precision_enum": _precision_por_campo(ok, "enum", ENUM_FIELDS),
            "exact_match_texto_libre_orientativo": _precision_por_campo(
                ok, "texto_libre_orientativo", FREE_TEXT_FIELDS
            ),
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
    """Aborta si la corrida de referencia no es comparable con la actual.

    Se comparan todas las entradas que pueden mover los resultados: el modelo
    (y su digest exacto), el esquema, el prompt, los tickets, el ground truth y
    las opciones de generación. Si alguna difiere, la tabla compararía cosas
    distintas y parecería que el backend diverge cuando lo que ha cambiado es
    otra cosa.
    """
    r = ref["resumen"]
    problemas = []
    for clave in ("modelo", "schema_sha", "prompt_sha", "tickets", "opciones"):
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
    modelo: str,
    host: str,
    nodo: str,
    ignorar_spill: bool,
    referencia: Path | None,
    ruta_prompt: Path = RUTA_PROMPT,
) -> None:
    schema = cargar_schema()
    plantilla = ruta_prompt.read_text(encoding="utf-8")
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
    print(f"Prompt:   {ruta_prompt.name}")
    print(f"Calentando {modelo}...")
    entorno = calentar_y_verificar(
        modelo, host, schema, plantilla, list(textos.values()), ignorar_spill, nodo
    )

    RESULTS_DIR.mkdir(exist_ok=True)
    slug = modelo.replace(":", "_").replace("/", "_")
    marca = datetime.now().strftime("%Y%m%d-%H%M")
    # El prompt va en el nombre para distinguir v0 y v1 sin abrir el fichero.
    salida_path = RESULTS_DIR / f"results_{slug}_{nodo}_{ruta_prompt.stem}_{marca}.json"

    cabecera = {
        "modelo": modelo,
        "nodo": nodo,
        "host": host,
        "inicio": ahora(),
        "opciones": OPCIONES_GENERACION,
        "timeout_s": TIMEOUT_S,
        "schema_sha": huella(RUTA_SCHEMA),
        "prompt": ruta_prompt.name,
        # El prompt montado, no el fichero: ver huella_prompt(). Las corridas
        # anteriores a este cambio guardaban huella(RUTA_PROMPT) y no son
        # comparables con --referencia aunque el prompt coincida.
        "prompt_sha": huella_prompt(schema, plantilla),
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
                    llamar_modelo(modelo, textos[t], schema, plantilla, host, forzar),
                    schema,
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


def tickets_inestables(
    corridas: list[dict[str, Any]], modo: str, campo: str
) -> dict[str, list[Any]]:
    """Tickets en los que `campo` no vale lo mismo en todas las corridas, con
    el valor de cada una en el orden recibido.

    Con el protocolo §7 la salida es determinista, así que cualquier diferencia
    entre variantes neutras del prompt es sensibilidad al prompt, no ruido. Los
    porcentajes no bastan: dos tickets que cambian en sentidos opuestos dejan
    la precisión igual (sentimiento, v0 frente a v1, 28/9).
    """
    valores: dict[str, list[Any]] = {}
    for corrida in corridas:
        for d in corrida["detalle"]:
            extraido = (d.get(modo) or {}).get("extraido")
            valor = extraido.get(campo) if isinstance(extraido, dict) else None
            valores.setdefault(d["ticket"], []).append(valor)
    return {t: v for t, v in valores.items() if len(set(v)) > 1}


def comparar(paths: list[Path]) -> None:
    """Compara corridas que solo difieren en el prompt (variantes neutras).

    La primera es la base: la concordancia de cada variante se mide contra ella.
    """
    corridas = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    base = corridas[0]

    def gt(corrida: dict[str, Any]) -> dict[str, str]:
        return {d["ticket"]: d.get("ground_truth_sha") for d in corrida["detalle"]}

    # Lo mismo que verificar_referencia() salvo el prompt, que aquí es justo
    # lo que cambia a propósito.
    for p, c in zip(paths[1:], corridas[1:]):
        problemas = [
            clave
            for clave in ("modelo", "schema_sha", "tickets", "opciones")
            if c["resumen"].get(clave) != base["resumen"].get(clave)
        ]
        if c["resumen"]["entorno"].get("digest") != base["resumen"]["entorno"].get("digest"):
            problemas.append("digest")
        if gt(c) != gt(base):
            problemas.append("ground truth")
        if problemas:
            raise SystemExit(f"{p.name} no es comparable con la base: {', '.join(problemas)}")
        if c["resumen"]["prompt_sha"] == base["resumen"]["prompt_sha"]:
            print(f"[AVISO] {p.name} tiene la misma huella de prompt que la base: es una repetición, no una variante.")

    for modo in ("forzado", "libre"):
        print(f"\n== {modo}")
        for p, c in zip(paths, corridas):
            r = c["resumen"]
            linea = f"{r['prompt']:<28} {r['prompt_sha']}  precisión {r[modo]['precision_enum']}"
            if c is not base:
                conc = concordancia(c["detalle"], base["detalle"])[modo]
                linea += f"  igual que la base {dict((k, conc[k]) for k in ENUM_FIELDS)}"
            print(linea)
        for campo in ENUM_FIELDS:
            inestables = tickets_inestables(corridas, modo, campo)
            print(f"  {campo}: {len(inestables)} tickets cambian")
            for ticket, valores in inestables.items():
                gt_path = GROUND_TRUTH_DIR / f"{ticket}.json"
                esperado = json.loads(gt_path.read_text(encoding="utf-8")).get(campo)
                print(f"    {ticket}: {' / '.join(map(str, valores))}  (GT {esperado})")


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
    accion.add_argument(
        "--comparar",
        type=Path,
        nargs="+",
        help="Comparar results_*.json que solo difieren en el prompt (la primera es la base)",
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
        "--prompt",
        type=Path,
        default=RUTA_PROMPT,
        help=f"Plantilla de prompt (por defecto prompts/{RUTA_PROMPT.name}, la de producción)",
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

    # Antes de calentar el modelo: una ruta mal tecleada no debe costar GPU.
    if args.model and not args.prompt.is_file():
        parser.error(f"No existe el prompt: {args.prompt}")

    if args.rescore:
        rescore(args.rescore)
    elif args.comparar:
        comparar(args.comparar)
    else:
        host = normalizar_host(args.host)
        try:
            ejecutar_benchmark(
                args.model,
                host,
                args.nodo,
                args.ignorar_spill,
                args.referencia,
                args.prompt,
            )
        except requests.ConnectionError as e:
            raise SystemExit(
                f"No se pudo conectar con {host}: ¿servidor alcanzable desde esta máquina? ¿servicio levantado?\n{e}"
            )
