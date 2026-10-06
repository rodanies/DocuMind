"""
informe.py
----------

Informe final en Markdown a partir de una carpeta de resultados de
batch_runner.py, sin abrir ningún JSON a mano.

Uso:
    python src/informe.py output/lote
    python src/informe.py output/demo --salida output/demo/informe.md

Lee <carpeta>/<ticket>.json, resumen_lote.json y descartados.json.
Escribe <carpeta>/informe.md por defecto.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

PRIORIDADES = ["baja", "media", "alta", "critica"]
RESERVADOS = {"resumen_lote.json", "descartados.json"}


def _leer(ruta: Path, defecto: Any) -> Any:
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.is_file() else defecto


def _celda(texto: Any) -> str:
    return str(texto).replace("|", "\\|").replace("\n", " ")


def cargar(carpeta: Path) -> tuple[list[dict], list[dict], dict]:
    registros = []
    for f in sorted(carpeta.glob("*.json")):
        if f.name in RESERVADOS:
            continue
        reg = json.loads(f.read_text(encoding="utf-8"))
        if isinstance(reg, dict) and "datos" in reg:
            registros.append(reg)
    descartados = _leer(carpeta / "descartados.json", [])
    resumen = _leer(carpeta / "resumen_lote.json", {})
    return registros, descartados, resumen


def _lista(valores: list | None) -> str:
    return ", ".join(f"`{v}`" for v in valores) if valores else "—"


def generar(carpeta: Path) -> str:
    registros, descartados, resumen = cargar(carpeta)
    ok = [r for r in registros if r["resultado"] == "ok"]
    degradados = [r for r in registros if r["resultado"] == "degradado"]
    total = resumen.get("total", len(registros) + len(descartados))

    L: list[str] = []
    L.append(f"# Informe de extracción — `{carpeta.name}`\n")
    L.append(f"- **Generado:** {datetime.now():%d/%m/%Y %H:%M}")
    L.append(f"- **Modelo:** {_lista(resumen.get('modelo'))}")
    L.append(f"- **Prompt:** {_lista(resumen.get('prompt'))} (huella {_lista(resumen.get('prompt_sha'))})")
    L.append(f"- **Servidor:** {_lista(resumen.get('url'))}")
    if resumen.get("abortado"):
        L.append(f"- **⚠ Lote abortado:** {resumen['abortado']}")
    L.append("")

    L.append("## Resumen del lote\n")
    L.append(f"- Tickets en la carpeta: **{total}**")
    L.append(f"- Procesados: {resumen.get('procesados', len(registros) + len(descartados))}")
    L.append(f"- `ok`: **{len(ok)}** · `degradado`: **{len(degradados)}** · descartados: **{len(descartados)}**")
    if resumen.get("reintentados") is not None:
        L.append(
            f"- Reintentados: {resumen['reintentados']} "
            f"(recuperados: {resumen.get('recuperados_por_reintento', 0)})"
        )
    if resumen.get("tiempo_medio_s") is not None:
        L.append(
            f"- Tiempo medio por ticket: {resumen['tiempo_medio_s']} s "
            f"(máx. {resumen.get('tiempo_max_s')} s, reintentos incluidos); "
            f"lote completo: {resumen.get('tiempo_lote_s')} s"
        )
    L.append("")

    L.append("## Prioridad\n")
    prio = Counter(r["datos"]["prioridad"] for r in registros)
    L.append("| " + " | ".join(PRIORIDADES) + " |")
    L.append("|" + "---|" * len(PRIORIDADES))
    L.append("| " + " | ".join(str(prio.get(p, 0)) for p in PRIORIDADES) + " |")
    L.append("")
    if registros and prio.get("media", 0) == 0:
        L.append(
            "> **Limitación conocida:** el modelo local no ha devuelto `media` en ningún "
            "ticket de este lote. Tiende a subirla a `alta`, así que una `alta` de este "
            "informe puede ser una `media`. Ver README, sección 8."
        )
        L.append("")

    L.append("## Categoría y prioridad\n")
    L.append("| categoría | " + " | ".join(PRIORIDADES) + " | total |")
    L.append("|---|" + "---|" * (len(PRIORIDADES) + 1))
    por_cat: dict[str, Counter] = {}
    for r in registros:
        por_cat.setdefault(r["datos"]["categoria"], Counter())[r["datos"]["prioridad"]] += 1
    for cat in sorted(por_cat):
        c = por_cat[cat]
        L.append(
            f"| {cat} | " + " | ".join(str(c.get(p, 0)) for p in PRIORIDADES)
            + f" | {sum(c.values())} |"
        )
    L.append("")

    L.append("## Sentimiento\n")
    sent = Counter(r["datos"]["sentimiento"] for r in registros)
    L.append(", ".join(f"{k}: {v}" for k, v in sorted(sent.items())) or "—")
    L.append("")

    L.append("## Tickets degradados\n")
    if degradados:
        L.append("| ticket | avisos |")
        L.append("|---|---|")
        for r in degradados:
            L.append(f"| {r['ticket']} | {_celda(', '.join(r.get('avisos', [])))} |")
    else:
        L.append("Ninguno.")
    L.append("")

    L.append("## Tickets descartados\n")
    if descartados:
        L.append("| ticket | etapa | motivo |")
        L.append("|---|---|---|")
        for d in descartados:
            L.append(f"| {d['ticket']} | {d.get('etapa', '?')} | {_celda(d.get('motivo', ''))} |")
    else:
        L.append("Ninguno.")
    L.append("")

    L.append("## Detalle por ticket\n")
    L.append("| ticket | categoría | prioridad | sentimiento | producto | acción | estado |")
    L.append("|---|---|---|---|---|---|---|")
    for r in registros:
        d = r["datos"]
        L.append(
            f"| {r['ticket']} | {d['categoria']} | {d['prioridad']} | {d['sentimiento']} "
            f"| {_celda(d['producto'])} | {_celda(d['accion'])} | {r['resultado']} |"
        )
    L.append("")
    return "\n".join(L)


def main() -> int:
    p = argparse.ArgumentParser(description="Informe Markdown de un lote (DocuMind)")
    p.add_argument("carpeta", type=Path, help="Carpeta de resultados (p. ej. output/lote)")
    p.add_argument("--salida", type=Path, default=None, help="Por defecto <carpeta>/informe.md")
    args = p.parse_args()

    if not args.carpeta.is_dir():
        print(f"[ERROR] No existe la carpeta {args.carpeta}", file=sys.stderr)
        return 1
    destino = args.salida or args.carpeta / "informe.md"
    destino.write_text(generar(args.carpeta), encoding="utf-8")
    print(f"Informe guardado en {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())