"""
generar_pdfs_prueba.py
-----------------------

Genera los PDF de prueba para test_document_reader.py y para probar el lote
con .pdf (Plan S3, rol B, punto 4).

Se ejecuta UNA VEZ, en local, y los PDF resultantes se comitean en
tests/fixtures/pdf/. No se generan en cada test ni en CI: reportlab no está en
requirements.txt (el proyecto no necesita crear PDFs en producción, solo
leerlos), así que no tiene sentido añadir la dependencia solo para esto.

Uso:
    pip install reportlab --break-system-packages   # solo en tu máquina
    python scripts/generar_pdfs_prueba.py

Genera, en tests/fixtures/pdf/:
    ticket_01.pdf, ticket_05.pdf, ticket_12.pdf   — copias en PDF de tickets
        reales de data/tickets/. Sirven para probar que evidencia_literal
        sobrevive al salto de línea que mete el ajuste de línea de un PDF.
        ticket_12 se eligió a propósito porque su evidencia lleva comillas
        dobles ("dispositivo desconocido").
    pagina_en_blanco.pdf   — un PDF válido sin texto extraíble. Debe dar
        EmptyDocumentError, igual que un .txt vacío.
    no_es_un_pdf.pdf       — texto plano con extensión .pdf. Debe dar
        CorruptDocumentError.
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

RAIZ = Path(__file__).resolve().parent.parent
TICKETS_DIR = RAIZ / "data" / "tickets"
DESTINO = RAIZ / "tests" / "fixtures" / "pdf"

# Tickets reales que se convierten a PDF. ticket_12 lleva comillas dobles en
# la evidencia; los otros dos son ejemplos normales de distinta longitud.
TICKETS_A_CONVERTIR = ["ticket_01", "ticket_05", "ticket_12"]


def txt_a_pdf(origen: Path, destino: Path) -> None:
    """PDF mínimo con el contenido de `origen`, un párrafo por línea en
    blanco del original. Deliberadamente simple: lo que importa para el test
    no es el diseño, es que pdfplumber pueda extraer el texto y que el
    salto de línea del ajuste no rompa evidencia_literal."""
    estilo = getSampleStyleSheet()["Normal"]
    piezas = []
    texto = origen.read_text(encoding="utf-8")
    for parrafo in texto.split("\n\n"):
        piezas.append(Paragraph(parrafo.replace("\n", "<br/>"), estilo))
        piezas.append(Spacer(1, 10))
    SimpleDocTemplate(str(destino), pagesize=A4).build(piezas)


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)

    for nombre in TICKETS_A_CONVERTIR:
        origen = TICKETS_DIR / f"{nombre}.txt"
        destino = DESTINO / f"{nombre}.pdf"
        txt_a_pdf(origen, destino)
        print(f"  {origen} -> {destino}")

    # PDF válido, una página, sin texto (solo un rectángulo de relleno visual
    # no hace falta: una página vacía basta para que extract_text() devuelva "").
    pagina_en_blanco = DESTINO / "pagina_en_blanco.pdf"
    SimpleDocTemplate(str(pagina_en_blanco), pagesize=A4).build([Spacer(1, 1)])
    print(f"  (generado) -> {pagina_en_blanco}")

    # No es un PDF de verdad: texto plano con la extensión cambiada.
    no_es_un_pdf = DESTINO / "no_es_un_pdf.pdf"
    no_es_un_pdf.write_text("esto no es un PDF, es texto plano\n", encoding="utf-8")
    print(f"  (generado) -> {no_es_un_pdf}")

    print(f"\n{len(TICKETS_A_CONVERTIR) + 2} ficheros en {DESTINO}")


if __name__ == "__main__":
    main()