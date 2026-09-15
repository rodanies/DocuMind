"""
primera_llamada.py
------------------

Hito de la Semana 1: procesar 1 ticket de principio a fin contra el
servidor local. Lee el ticket con document_reader, llama al modelo y
guarda el resultado completo (datos, respuesta cruda, métricas, URL del
nodo) para poder auditar la corrida después.

Uso:
    export DOCUMIND_OLLAMA_URL=http://<host-tailscale>:11434
    export DOCUMIND_MODEL=<tag exacto del benchmark>
    python src/primera_llamada.py data/tickets/ticket_05.txt
    python src/primera_llamada.py data/tickets/ticket_05.txt --modo tools

Código de salida: 0 si la salida es JSON conforme al esquema, 2 si no,
1 si falla la lectura o la conexión.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from document_reader import DocumentReadError, read_document
from llm_client import MODOS, RAIZ, LLMError, extraer


def main() -> int:
    parser = argparse.ArgumentParser(description="Primera llamada DocuMind (Semana 1)")
    parser.add_argument("ticket", type=Path, help="Ruta al ticket (.txt o .pdf)")
    parser.add_argument("--modo", choices=MODOS, default="format",
                        help="Vía de salida estructurada (decisión aún abierta)")
    parser.add_argument("--salida", type=Path, default=RAIZ / "output" / "primera_llamada",
                        help="Carpeta donde guardar el resultado")
    args = parser.parse_args()

    try:
        texto = read_document(args.ticket)
    except DocumentReadError as e:
        print(f"[ERROR lectura] {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    try:
        res = extraer(texto, args.modo)
    except LLMError as e:
        print(f"[ERROR modelo] {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    m = res.metricas
    print(f"Ticket:           {args.ticket.name}")
    print(f"Modelo / modo:    {res.modelo} / {res.modo}")
    print(f"Nodo:             {res.url}")
    print(f"JSON válido:      {res.json_valido}")
    print(f"Conforme esquema: {res.conforme}")
    for err in res.errores_esquema:
        print(f"    - {err}")
    print(f"Evidencia literal:{'':1}{res.evidencia_literal}")
    print(f"Tiempo:           {m['tiempo_pared_s']} s (carga modelo {m['carga_modelo_s']} s)")
    print(f"Tokens:           {m['tokens_prompt']} entrada / {m['tokens_salida']} salida "
          f"· {m['tokens_por_s']} tok/s")
    print()
    print(json.dumps(res.datos, ensure_ascii=False, indent=2) if res.json_valido else res.crudo)

    args.salida.mkdir(parents=True, exist_ok=True)
    destino = args.salida / f"{args.ticket.stem}.{res.modo}.json"
    registro = {"ticket": str(args.ticket), **res.to_dict()}
    destino.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nGuardado en {destino}")

    return 0 if res.conforme else 2


if __name__ == "__main__":
    raise SystemExit(main())
