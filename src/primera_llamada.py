"""
primera_llamada.py
------------------

Procesa un ticket suelto contra el servidor local y guarda el resultado
completo (datos, respuesta cruda, métricas, URL del nodo) para poder
auditar la corrida después.

Nació como hito de la Semana 1 ("1 ticket de principio a fin") y se queda
como herramienta de diagnóstico: es la forma rápida de probar un prompt
nuevo o de comprobar que el servidor responde. El lote completo es otro
script (rol B).

Uso:
    export DOCUMIND_OLLAMA_URL=http://<host-tailscale>:11434
    export DOCUMIND_MODEL=<tag exacto del benchmark>
    python src/primera_llamada.py data/tickets/ticket_05.txt
    python src/primera_llamada.py data/tickets/ticket_05.txt --prompt prompts/extraccion_v1.txt
    python src/primera_llamada.py data/tickets/ticket_05.txt --max-reintentos 0

Código de salida: 0 si la extracción es utilizable (conforme o degradada),
2 si es inválida, 1 si falla la lectura o la conexión.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from document_reader import DocumentReadError, read_document
from llm_client import RAIZ, RUTA_PROMPT, LLMError, extraer_ticket


def main() -> int:
    # argparse traduce lo que se escribe en la terminal a un objeto Python.
    # "ticket" no lleva guiones: es posicional y obligatorio. Los que empiezan
    # por "--" son opcionales y usan su `default` si no se indican.
    # `type=Path` convierte el texto a Path al vuelo, y por eso más abajo se
    # puede hacer args.prompt.read_text() sin convertir nada a mano.
    # El "--help" y el error cuando falta un argumento los genera argparse.
    parser = argparse.ArgumentParser(description="Procesa un ticket suelto (DocuMind)")
    parser.add_argument("ticket", type=Path, help="Ruta al ticket (.txt o .pdf)")
    parser.add_argument(
        "--prompt",
        type=Path,
        default=RUTA_PROMPT,
        help="Plantilla de prompt a usar. Sirve para comparar versiones "
        "(prompts/extraccion_v0.txt, v1.txt...) sobre el mismo ticket.",
    )
    parser.add_argument(
        "--max-reintentos",
        type=int,
        default=1,
        help="Llamadas adicionales como mucho si la salida falla el esquema o la "
        "puerta de calidad. 0 = una sola llamada, como en el benchmark.",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=RAIZ / "output" / "primera_llamada",
        help="Carpeta donde guardar el resultado",
    )
    # Devuelve un objeto con un atributo por argumento: args.ticket, args.prompt...
    args = parser.parse_args()

    # Las tres fuentes de fallo se capturan por separado para que el mensaje
    # diga cuál de ellas falló. Todas devuelven 1 ("no se pudo ni intentar"),
    # que es distinto del 2 del final ("el modelo respondió, pero mal").

    # 1) El ticket. read_document lanza DocumentReadError y sus subclases
    #    (no existe, vacío, PDF corrupto, extensión no soportada).
    try:
        texto = read_document(args.ticket)
    except DocumentReadError as e:
        print(f"[ERROR lectura] {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    # 2) El prompt. Se comprueba antes de llamar al modelo porque una ruta
    #    mal tecleada en --prompt es el error típico al probar una versión
    #    nueva, y así sale un mensaje claro en vez de un traceback.
    if not args.prompt.is_file():
        print(f"[ERROR prompt] No existe {args.prompt}", file=sys.stderr)
        return 1

    # 3) El modelo. LLMError cubre la configuración que falta (ConfigError) y
    #    los fallos de red o HTTP (LLMConnectionError). Que el modelo devuelva
    #    un JSON malo NO entra aquí: eso no es una excepción, es un resultado.
    try:
        res = extraer_ticket(
            texto, prompt=args.prompt, max_reintentos=args.max_reintentos
        )
    except LLMError as e:
        print(f"[ERROR modelo] {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    # Métricas de la última llamada: es la que produjo el resultado final.
    ultima = res.intentos[-1]
    m = ultima.metricas
    print(f"Ticket:           {args.ticket.name}")
    print(f"Modelo:           {ultima.modelo}")
    print(f"Prompt:           {res.prompt}")
    print(f"Nodo:             {ultima.url}")
    print(f"Estado:           {res.estado}")
    print(f"Intentos:         {len(res.intentos)}")
    if res.reparacion:
        print(f"Reparación:       {res.reparacion}")
    for err in res.errores_esquema:
        print(f"    - {err}")
    for aviso in res.avisos:
        print(f"    aviso: {aviso}")
    if ultima.truncado_sospechoso:
        print("    [AVISO] El prompt pudo no caber en num_ctx: Ollama lo trunca sin avisar.")
    print(f"Tiempo:           {m['tiempo_pared_s']} s (carga modelo {m['carga_modelo_s']} s)")
    print(
        f"Tokens:           {m['tokens_prompt']} entrada / {m['tokens_salida']} salida "
        f"· {m['tokens_por_s']} tok/s"
    )
    print()
    # Si hay datos, el JSON bonito; si no, el texto crudo de la última
    # respuesta, que es justo lo que hay que mirar a mano cuando algo falla.
    print(
        json.dumps(res.datos, ensure_ascii=False, indent=2)
        if res.datos is not None
        else ultima.crudo
    )

    # Se guarda el resultado entero, con todos los intentos: el texto crudo,
    # las métricas y las opciones de cada llamada. Sin eso, dentro de dos
    # semanas no se podrá saber con qué se generó un resultado raro.
    args.salida.mkdir(parents=True, exist_ok=True)
    destino = args.salida / f"{args.ticket.stem}.json"
    registro = {"ticket": str(args.ticket), **res.to_dict()}
    destino.write_text(
        json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nGuardado en {destino}")

    # 0 = utilizable (conforme o degradado), 2 = inválido. Distinguirlos
    # permite encadenar el script en un bucle de shell y contar fallos sin
    # leer la salida.
    return 0 if res.utilizable else 2


if __name__ == "__main__":
    raise SystemExit(main())
