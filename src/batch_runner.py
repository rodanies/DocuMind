"""
batch_runner.py
---------------

Procesa una carpeta de tickets de principio a fin (rol B, Semana 3):

    read_document -> extraer_ticket -> validar (pydantic) -> guardar / descartar

Cada ticket termina en uno de tres sitios, y nunca se pierde en silencio:

    ok / degradado   <salida>/<ticket>.json         datos validados
    descartado       <salida>/descartados.json      etapa + motivo + respuesta cruda
    (todos)          <salida>/resumen_lote.json     contadores del lote

"degradado" = válido, pero con un aviso de calidad que ni el reintento arregló
(p. ej. evidencia no literal). Se conserva y se cuenta aparte.

Uso:
    export DOCUMIND_OLLAMA_URL=http://<host-tailscale>:11434
    export DOCUMIND_MODEL=qwen2.5:14b-instruct-q4_K_M
    python src/batch_runner.py data/tickets
    python src/batch_runner.py data/tickets --salida output/lote_prueba --max-reintentos 0

Código de salida: 0 si todo el lote se procesó (aunque haya descartes),
1 si hubo que abortar (configuración o servidor caído).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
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
    tiempo = round(time.perf_counter() - t0, 2)

    ultima = res.intentos[-1]
    traza = {
        "modelo": ultima.modelo,
        "url": ultima.url,
        "prompt": res.prompt,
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

    args.salida.mkdir(parents=True, exist_ok=True)
    registros: list[dict[str, Any]] = []
    fallos_seguidos = 0
    abortado = None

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

    descartados = [r for r in registros if r["resultado"] == "descartado"]
    (args.salida / "descartados.json").write_text(
        json.dumps(descartados, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    resumen = {
        "total": len(ficheros),
        "procesados": len(registros),
        "por_resultado": dict(Counter(r["resultado"] for r in registros)),
        "descartados_por_etapa": dict(Counter(r["etapa"] for r in descartados)),
        "reintentados": sum(1 for r in registros if r.get("n_intentos", 1) > 1),
        "abortado": abortado,
    }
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
