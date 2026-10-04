"""
batch_runner.py
---------------

Procesa una carpeta de tickets de principio a fin (rol B):

    read_document -> extraer_ticket -> validar (pydantic) -> guardar / descartar

Cada ticket termina en uno de tres sitios, y nunca se pierde en silencio:

    ok / degradado   <salida>/<ticket>.json         datos validados
    descartado       <salida>/descartados.json      etapa + motivo + respuesta cruda
    (todos)          <salida>/resumen_lote.json     contadores del lote

"degradado" = válido, pero con un aviso de calidad que ni el reintento arregló
(p. ej. evidencia no literal). Se conserva y se cuenta aparte.

Uso:
    export DOCUMIND_OLLAMA_URL=http://<host-tailscale>:11434
    export DOCUMIND_MODEL=<tag exacto del benchmark>
    python src/batch_runner.py data/tickets
    python src/batch_runner.py data/tickets --salida output/lote_prueba --max-reintentos 0
    python src/batch_runner.py data/tickets --prompt prompts/extraccion_v1.txt

Código de salida: 0 si todo el lote se procesó (aunque haya descartes),
1 si hubo que abortar (configuración, servidor caído o nombres base
repetidos en la carpeta).

--- Semana 3 (rol B) ---
Cambios sobre la versión de la Semana 2:
  - resumen_lote.json se amplía con tiempos medios (con y sin reintento),
    avisos por tipo, reparaciones por técnica y tickets recuperados por
    reintento (ver `resumir()`).
  - El cálculo del resumen se separa en una función pura (`resumir()`) para
    poder probarlo con registros construidos a mano, sin servidor ni disco.
  - El lote aborta antes de llamar al modelo si dos ficheros comparten
    nombre base (demo_03.txt y demo_03.pdf): se pisarían al guardar
    <nombre base>.json (ver `nombres_base_repetidos()`).
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from document_reader import DocumentReadError, read_document
from llm_client import RAIZ, ConfigError, LLMError, extraer_ticket
from validacion import validar

EXTENSIONES = {".txt", ".pdf"}

# Si el servidor falla tantas veces seguidas, seguir es gastar tiempo: cada
# ticket esperaría sus reintentos de transporte para fallar igual.
MAX_FALLOS_SEGUIDOS = 3


def _descarte(fichero: Path, etapa: str, motivo: str, **extra: Any) -> dict[str, Any]:
    return {"ticket": fichero.name, "resultado": "descartado", "etapa": etapa, "motivo": motivo, **extra}


def nombres_base_repetidos(ficheros: list[Path]) -> dict[str, list[str]]:
    """Ficheros del lote que comparten nombre base (demo_03.txt y demo_03.pdf).

    La salida de cada ticket se guarda como <nombre base>.json, así que dos
    ficheros con el mismo nombre base se pisarían: el último en procesarse
    borraría el resultado del primero sin dejar rastro. Se compara sin
    distinguir mayúsculas porque en macOS (y Windows) "Demo_03.txt" y
    "demo_03.pdf" también acabarían en el mismo fichero de salida.

    Devuelve {nombre base: [nombres de fichero]} solo para los repetidos.
    """
    grupos: dict[str, list[str]] = defaultdict(list)
    for f in ficheros:
        grupos[f.stem.casefold()].append(f.name)
    return {base: sorted(nombres) for base, nombres in grupos.items() if len(nombres) > 1}


def procesar_ticket(fichero: Path, prompt: Path | None, max_reintentos: int) -> dict[str, Any]:
    """Un ticket, de principio a fin. Devuelve un registro; solo deja
    propagar ConfigError (sin configuración no tiene sentido seguir)."""
    # 1) Lectura
    try:
        texto = read_document(fichero)
    except DocumentReadError as e:
        return _descarte(fichero, "lectura", f"{type(e).__name__}: {e}")

    # 2) Modelo
    t0 = time.perf_counter()
    try:
        res = extraer_ticket(texto, prompt=prompt, max_reintentos=max_reintentos)
    except ConfigError:
        raise
    except LLMError as e:
        return _descarte(fichero, "modelo", f"{type(e).__name__}: {e}")
    # tiempo_s incluye TODOS los intentos de este ticket (reintentos y
    # reparación), porque t0 se toma antes de la primera llamada. Es la cifra
    # "tal como la ve un usuario", distinta de los ~2,6 s del benchmark, que
    # mide una única llamada. resumir() calcula ambas medias por separado.
    tiempo = round(time.perf_counter() - t0, 2)

    ultima = res.intentos[-1]
    traza = {
        "modelo": ultima.modelo,
        "url": ultima.url,
        "prompt": res.prompt,
        "prompt_sha": res.prompt_sha,
        "n_intentos": len(res.intentos),
        "reparacion": res.reparacion,
        "tiempo_s": tiempo,
    }

    # 3) ¿Cumple esquema tras reintentos y reparación? (jsonschema, en llm_client)
    if not res.utilizable:
        return _descarte(
            fichero, "esquema", "La respuesta no cumple el esquema",
            errores=res.errores_esquema, crudo=ultima.crudo, **traza,
        )

    # 4) Validación tipada (pydantic)
    ticket, errores = validar(res.datos)
    if ticket is None:
        return _descarte(
            fichero, "pydantic", "La respuesta no supera la validación pydantic",
            errores=errores, crudo=ultima.crudo, **traza,
        )

    return {
        "ticket": fichero.name,
        "resultado": "ok" if res.estado == "conforme" else "degradado",
        "avisos": res.avisos,
        "datos": ticket.model_dump(),
        **traza,
    }


def resumir(
    registros: list[dict[str, Any]],
    total: int,
    abortado: str | None,
    tiempo_lote_s: float,
) -> dict[str, Any]:
    """Contadores del lote a partir de los registros ya procesados.

    Función pura (sin disco ni red) para poder testearla con registros
    escritos a mano. `batch_runner.main()` es la única que la llama con
    datos reales.

    Campos nuevos respecto a la Semana 2:
      - recuperados_por_reintento: tickets que acabaron "ok" tras más de
        una llamada. Distinto de "reintentados" (que cuenta también los que
        siguieron degradados pese al reintento): dice cuántas veces el
        reintento sirvió de algo, no solo cuántas veces se disparó.
      - avisos_por_tipo: avisos que sobrevivieron al reintento (los que ya
        vienen en el "avisos" de cada registro "ok"/"degradado"). Un ticket
        que se corrigió al reintentar no aparece aquí, porque su "avisos"
        final está vacío; para saber si se corrigió, mira
        recuperados_por_reintento.
      - reparaciones_por_tecnica: de reparacion.py (desenvolver_markdown...).
      - tiempo_medio_s / tiempo_medio_sin_reintento_s: la primera incluye
        reintentos (lo que tarda el pipeline completo por ticket); la
        segunda es la comparable con el benchmark de una sola llamada.
      - tiempo_lote_s: reloj de pared del lote entero, con lectura y E/S
        incluidas, no solo la suma de tiempo_s de cada ticket.
      - modelo / prompt / prompt_sha / url: qué se usó en la corrida, para no
        tener que abrir un JSON de ticket suelto para saberlo. Es una lista
        porque, si alguien mezcla resultados de corridas distintas a mano, se
        nota. prompt_sha es la huella del prompt montado (plantilla + campos
        del esquema): el nombre del fichero no distingue dos versiones.

    Los descartes de "lectura" y "modelo" no tienen tiempo_s (fallan antes
    de o durante la única medición de tiempo) y quedan fuera de las medias:
    hay que decirlo en el README, no solo aquí.
    """
    descartados = [r for r in registros if r["resultado"] == "descartado"]
    tiempos = [r["tiempo_s"] for r in registros if "tiempo_s" in r]
    tiempos_1_intento = [r["tiempo_s"] for r in registros if r.get("n_intentos") == 1]

    return {
        "total": total,
        "procesados": len(registros),
        "por_resultado": dict(Counter(r["resultado"] for r in registros)),
        "descartados_por_etapa": dict(Counter(r["etapa"] for r in descartados)),
        "reintentados": sum(1 for r in registros if r.get("n_intentos", 1) > 1),
        "recuperados_por_reintento": sum(
            1
            for r in registros
            if r["resultado"] == "ok" and r.get("n_intentos", 1) > 1
        ),
        "avisos_por_tipo": dict(Counter(a for r in registros for a in r.get("avisos", []))),
        "reparaciones_por_tecnica": dict(
            Counter(r["reparacion"] for r in registros if r.get("reparacion"))
        ),
        "tiempo_medio_s": round(statistics.fmean(tiempos), 2) if tiempos else None,
        "tiempo_medio_sin_reintento_s": (
            round(statistics.fmean(tiempos_1_intento), 2) if tiempos_1_intento else None
        ),
        "tiempo_max_s": max(tiempos, default=None),
        "tiempo_lote_s": round(tiempo_lote_s, 1),
        "modelo": sorted({r["modelo"] for r in registros if "modelo" in r}),
        "prompt": sorted({r["prompt"] for r in registros if "prompt" in r}),
        "prompt_sha": sorted({r["prompt_sha"] for r in registros if "prompt_sha" in r}),
        "url": sorted({r["url"] for r in registros if "url" in r}),
        "abortado": abortado,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Procesa un lote de tickets (DocuMind)")
    parser.add_argument("carpeta", type=Path, help="Carpeta con tickets .txt / .pdf")
    parser.add_argument("--salida", type=Path, default=RAIZ / "output" / "lote")
    parser.add_argument("--prompt", type=Path, default=None, help="Plantilla de prompt (por defecto la de producción)")
    parser.add_argument("--max-reintentos", type=int, default=1)
    args = parser.parse_args()

    if not args.carpeta.is_dir():
        print(f"[ERROR] No existe la carpeta {args.carpeta}", file=sys.stderr)
        return 1
    ficheros = sorted(p for p in args.carpeta.iterdir() if p.suffix.lower() in EXTENSIONES)
    if not ficheros:
        print(f"[ERROR] No hay .txt ni .pdf en {args.carpeta}", file=sys.stderr)
        return 1

    # Al nivel de main(), no dentro del `if not ficheros:` de arriba. Se aborta
    # antes de crear la carpeta de salida y de gastar GPU.
    repetidos = nombres_base_repetidos(ficheros)
    if repetidos:
        for nombres in repetidos.values():
            print(f"[ERROR] Mismo nombre base: {', '.join(nombres)}", file=sys.stderr)
        print(
            "Cada ticket se guarda como <nombre base>.json y estos se pisarían. "
            "Deja un solo fichero por ticket.",
            file=sys.stderr,
        )
        return 1

    args.salida.mkdir(parents=True, exist_ok=True)
    registros: list[dict[str, Any]] = []
    fallos_seguidos = 0
    abortado = None
    t_lote = time.perf_counter()

    for i, fichero in enumerate(ficheros, start=1):
        try:
            reg = procesar_ticket(fichero, args.prompt, args.max_reintentos)
        except ConfigError as e:
            abortado = f"Configuración: {e}"
            break

        registros.append(reg)
        if reg["resultado"] != "descartado":
            (args.salida / f"{fichero.stem}.json").write_text(
                json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        detalle = f" ({reg['etapa']})" if reg["resultado"] == "descartado" else ""
        print(f"[{i}/{len(ficheros)}] {fichero.name}: {reg['resultado']}{detalle}")

        # Solo los fallos de infraestructura cuentan para abortar: un JSON malo
        # es un dato del modelo, no un síntoma de servidor caído.
        fallos_seguidos = fallos_seguidos + 1 if reg.get("etapa") == "modelo" else 0
        if fallos_seguidos >= MAX_FALLOS_SEGUIDOS:
            abortado = f"{MAX_FALLOS_SEGUIDOS} fallos seguidos hablando con el modelo"
            break

    tiempo_lote_s = time.perf_counter() - t_lote

    descartados = [r for r in registros if r["resultado"] == "descartado"]
    (args.salida / "descartados.json").write_text(
        json.dumps(descartados, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    resumen = resumir(registros, len(ficheros), abortado, tiempo_lote_s)
    (args.salida / "resumen_lote.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\n=== RESUMEN ===")
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    if abortado:
        print(f"\n[ABORTADO] {abortado}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())