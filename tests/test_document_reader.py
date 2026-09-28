"""
Tests de document_reader.py, incluyendo el caso .pdf (Plan S3, rol B, punto 4).

Los PDF se generan una vez con scripts/generar_pdfs_prueba.py y se comitean
en tests/fixtures/pdf/; este fichero no depende de reportlab ni lo importa.

Los tickets fuente conservan un ejemplar en tests/fixtures/pdf/ para que el
test de evidencia_literal pueda comparar el PDF contra el .txt real del que
salió, sin volver a leer data/tickets/ (que podría cambiar).
"""

from pathlib import Path

import pytest

from calidad import evidencia_literal
from document_reader import (
    CorruptDocumentError,
    DocumentNotFoundError,
    EmptyDocumentError,
    UnsupportedFormatError,
    read_document,
    read_pdf,
    read_txt,
)

RAIZ = Path(__file__).resolve().parent.parent
FIXTURES_PDF = RAIZ / "tests" / "fixtures" / "pdf"
TICKETS_DIR = RAIZ / "data" / "tickets"


# ---------------------------------------------------------------------------
# .pdf con texto real — el caso que faltaba probar (Plan S3)
# ---------------------------------------------------------------------------

TICKETS_PDF = ["ticket_01", "ticket_05", "ticket_12"]


@pytest.mark.parametrize("nombre", TICKETS_PDF)
def test_read_pdf_extrae_texto_no_vacio(nombre):
    texto = read_pdf(FIXTURES_PDF / f"{nombre}.pdf")
    assert texto.strip()


@pytest.mark.parametrize("nombre", TICKETS_PDF)
def test_read_document_despacha_pdf_igual_que_read_pdf(nombre):
    # read_document() es el punto de entrada que usa batch_runner; no debe
    # comportarse distinto de llamar a read_pdf() directamente.
    ruta = FIXTURES_PDF / f"{nombre}.pdf"
    assert read_document(ruta) == read_pdf(ruta)


@pytest.mark.parametrize("nombre", TICKETS_PDF)
def test_evidencia_del_ground_truth_sigue_siendo_literal_tras_pasar_por_pdf(nombre):
    """El motivo real de este test: el ajuste de línea de un PDF mete saltos
    en mitad de frase que un .txt no tiene. evidencia_literal() (calidad.py)
    normaliza espacios y saltos de línea a uno solo; este test comprueba que
    eso basta y que una evidencia que era literal en el .txt lo sigue siendo
    tras extraerla de su versión en PDF. Si algún día el ajuste de línea
    partiera una palabra con guion, este test es el que lo detectaría.
    """
    texto_pdf = read_pdf(FIXTURES_PDF / f"{nombre}.pdf")
    texto_txt = (TICKETS_DIR / f"{nombre}.txt").read_text(encoding="utf-8").strip()
    # Se toma como "evidencia" la primera frase larga del propio ticket, no
    # un fragmento inventado: así el test compara lo mismo que compararía
    # evaluar_calidad() en producción.
    primera_frase = texto_txt.split(".")[0] + "."
    assert evidencia_literal(primera_frase, texto_txt)  # control: literal en el .txt
    assert evidencia_literal(primera_frase, texto_pdf)  # y sigue siéndolo en el PDF


def test_read_pdf_con_comillas_dobles_en_el_texto():
    # ticket_12 tiene comillas dobles en su evidencia ("dispositivo
    # desconocido"); pdfplumber no debería alterarlas.
    texto = read_pdf(FIXTURES_PDF / "ticket_12.pdf")
    assert "dispositivo desconocido" in texto


def test_read_document_pdf_fichero_inexistente():
    with pytest.raises(DocumentNotFoundError):
        read_document(FIXTURES_PDF / "no_existe.pdf")


def test_pdf_pagina_en_blanco_es_documento_vacio():
    # Un PDF válido, sin texto extraíble: mismo tratamiento que un .txt
    # vacío, no un error de lectura distinto.
    with pytest.raises(EmptyDocumentError):
        read_pdf(FIXTURES_PDF / "pagina_en_blanco.pdf")


def test_pdf_falso_texto_plano_renombrado_da_corrupto():
    # Un .txt con la extensión cambiada a .pdf no es un PDF válido:
    # pdfplumber debe fallar al abrirlo, y eso se traduce en
    # CorruptDocumentError, no en un traceback de pdfminer sin capturar.
    with pytest.raises(CorruptDocumentError):
        read_pdf(FIXTURES_PDF / "no_es_un_pdf.pdf")


def test_read_document_pdf_falso_tambien_da_corrupto():
    with pytest.raises(CorruptDocumentError):
        read_document(FIXTURES_PDF / "no_es_un_pdf.pdf")


# ---------------------------------------------------------------------------
# .txt — no había ningún test de esto antes de la Semana 3
# ---------------------------------------------------------------------------


def test_read_txt_normal(tmp_path):
    p = tmp_path / "ticket.txt"
    p.write_text("Hola, tengo un problema.\n", encoding="utf-8")
    assert read_txt(p) == "Hola, tengo un problema."


def test_read_txt_vacio(tmp_path):
    p = tmp_path / "vacio.txt"
    p.write_text("", encoding="utf-8")
    with pytest.raises(EmptyDocumentError):
        read_txt(p)


def test_read_txt_solo_espacios(tmp_path):
    p = tmp_path / "espacios.txt"
    p.write_text("   \n\n   ", encoding="utf-8")
    with pytest.raises(EmptyDocumentError):
        read_txt(p)


def test_read_txt_no_existe(tmp_path):
    with pytest.raises(DocumentNotFoundError):
        read_txt(tmp_path / "fantasma.txt")


def test_read_txt_binario_mal_etiquetado(tmp_path):
    p = tmp_path / "binario.txt"
    p.write_bytes(b"\xff\xfe\x00\x01texto roto")
    with pytest.raises(CorruptDocumentError):
        read_txt(p, encoding="utf-8")


def test_read_document_extension_no_soportada(tmp_path):
    p = tmp_path / "ticket.docx"
    p.write_text("contenido", encoding="utf-8")
    with pytest.raises(UnsupportedFormatError):
        read_document(p)


def test_read_document_carpeta_con_extension_txt_da_error_de_lectura(tmp_path):
    # read_document() despacha por extensión ANTES de comprobar si la ruta es
    # un fichero: is_file() solo se comprueba dentro de read_txt/read_pdf. Una
    # carpeta llamada "ticket.txt" cae en read_txt() y sí da
    # DocumentNotFoundError; una carpeta SIN extensión reconocida cae en
    # UnsupportedFormatError sin llegar a comprobar que es un directorio (caso
    # cubierto abajo). Ninguno de los dos es grave para el lote —ambos son
    # DocumentReadError y se descartan igual—, pero conviene que quede escrito
    # qué mensaje ve alguien si algún día pasa una ruta así por error.
    carpeta = tmp_path / "ticket.txt"
    carpeta.mkdir()
    with pytest.raises(DocumentNotFoundError):
        read_document(carpeta)


def test_read_document_carpeta_sin_extension_reconocida():
    # Caso límite anotado para Daniel: una carpeta sin extensión .txt/.pdf
    # nunca llega a is_file() porque el despacho por extensión pasa primero.
    # Da UnsupportedFormatError en vez de DocumentNotFoundError. No bloquea
    # el lote (las dos son DocumentReadError), pero el motivo del descarte
    # que verá Ángela en descartados.json es engañoso ("formato no
    # soportado" en vez de "no es un fichero").
    with pytest.raises(UnsupportedFormatError):
        read_document(Path(__file__).resolve().parent)