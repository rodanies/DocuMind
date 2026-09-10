"""
document_reader.py
-------------------

Este módulo NO valida el esquema ni llama al modelo — solo lee disco.
La validación pydantic y la orquestación del lote van en otro módulo
(pipeline.py / batch_runner.py, tareas de esta misma semana).

Dependencias: pdfplumber (fijado en el enunciado del proyecto).
"""

from __future__ import annotations

from pathlib import Path
from typing import Union

import pdfplumber

PathLike = Union[str, Path]


# ---------------------------------------------------------------------------
# Excepciones propias
# ---------------------------------------------------------------------------
# Se definen excepciones específicas (en vez de dejar propagar las de
# librería) para que el orquestador del lote (Semana 2) pueda capturar
# "esto falló al leer" de forma uniforme, sin importar si el problema
# fue un .txt vacío o un .pdf corrupto.

class DocumentReadError(Exception):
    """Error base para cualquier problema al leer un documento de entrada."""


class DocumentNotFoundError(DocumentReadError):
    """El fichero no existe en la ruta indicada."""


class EmptyDocumentError(DocumentReadError):
    """El fichero existe pero no contiene texto aprovechable.

    Cubre tanto un .txt vacío como un .pdf sin texto extraíble
    (por ejemplo, un PDF escaneado como imagen sin OCR).
    """


class CorruptDocumentError(DocumentReadError):
    """El fichero existe pero no se pudo abrir/parsear correctamente."""


class UnsupportedFormatError(DocumentReadError):
    """La extensión del fichero no es .txt ni .pdf."""


# ---------------------------------------------------------------------------
# Lectura de .txt
# ---------------------------------------------------------------------------

def read_txt(path: PathLike, encoding: str = "utf-8") -> str:
    """Lee un fichero .txt y devuelve su contenido como texto plano.

    Lanza:
        DocumentNotFoundError: si el fichero no existe.
        EmptyDocumentError: si el fichero está vacío (o solo espacios).
        CorruptDocumentError: si el fichero no se puede decodificar
            con el encoding indicado (p. ej. binario mal etiquetado).
    """
    p = Path(path)

    if not p.exists():
        raise DocumentNotFoundError(f"No existe el fichero: {p}")
    if not p.is_file():
        raise DocumentNotFoundError(f"La ruta no es un fichero: {p}")

    try:
        texto = p.read_text(encoding=encoding)
    except UnicodeDecodeError as e:
        raise CorruptDocumentError(
            f"No se pudo decodificar '{p.name}' como {encoding}: {e}"
        ) from e
    except OSError as e:
        raise CorruptDocumentError(f"No se pudo leer '{p.name}': {e}") from e

    if not texto.strip():
        raise EmptyDocumentError(f"El fichero '{p.name}' está vacío.")

    return texto.strip()


# ---------------------------------------------------------------------------
# Lectura de .pdf
# ---------------------------------------------------------------------------

def read_pdf(path: PathLike) -> str:
    """Extrae el texto de un .pdf usando pdfplumber.

    Concatena el texto de todas las páginas separadas por una línea en
    blanco. Si el PDF es un escaneo sin capa de texto, pdfplumber no
    devuelve nada por página: se trata igual que un documento vacío
    (no es tarea de este módulo hacer OCR).

    Lanza:
        DocumentNotFoundError: si el fichero no existe.
        CorruptDocumentError: si el PDF no se puede abrir (fichero
            dañado, no es realmente un PDF, está cifrado, etc.).
        EmptyDocumentError: si se abre correctamente pero no hay texto
            extraíble en ninguna página.
    """
    p = Path(path)

    if not p.exists():
        raise DocumentNotFoundError(f"No existe el fichero: {p}")
    if not p.is_file():
        raise DocumentNotFoundError(f"La ruta no es un fichero: {p}")

    try:
        with pdfplumber.open(p) as pdf:
            paginas = []
            for pagina in pdf.pages:
                texto_pagina = pagina.extract_text() or ""
                if texto_pagina.strip():
                    paginas.append(texto_pagina.strip())
    except Exception as e:
        # pdfplumber puede lanzar varias excepciones distintas según qué
        # vaya mal (pdfminer.pdfparser.PDFSyntaxError, PDFPasswordIncorrect,
        # etc.). Aquí interesa un único tipo de error de "no se pudo leer".
        raise CorruptDocumentError(f"No se pudo abrir/parsear '{p.name}': {e}") from e

    if not paginas:
        raise EmptyDocumentError(
            f"El PDF '{p.name}' no tiene texto extraíble "
            "(¿escaneado sin OCR? ¿página en blanco?)."
        )

    return "\n\n".join(paginas)


# ---------------------------------------------------------------------------
# Punto de entrada único: despacha según extensión
# ---------------------------------------------------------------------------

def read_document(path: PathLike) -> str:
    """Lee un ticket (.txt o .pdf) y devuelve su texto plano.

    Esta es la función que debería usar el orquestador del lote
    (batch_runner.py): no necesita saber si el fichero es .txt o .pdf.
    """
    p = Path(path)
    extension = p.suffix.lower()

    if extension == ".txt":
        return read_txt(p)
    elif extension == ".pdf":
        return read_pdf(p)
    else:
        raise UnsupportedFormatError(
            f"Formato no soportado '{extension}' en '{p.name}'. "
            "Solo se admiten .txt y .pdf."
        )


if __name__ == "__main__":
    # Uso rápido manual: python document_reader.py <ruta>
    import sys

    if len(sys.argv) != 2:
        print("Uso: python document_reader.py <ruta_al_ticket>")
        raise SystemExit(1)

    try:
        contenido = read_document(sys.argv[1])
        print(f"--- {sys.argv[1]} ({len(contenido)} caracteres) ---")
        print(contenido)
    except DocumentReadError as e:
        print(f"[ERROR] {type(e).__name__}: {e}")
        raise SystemExit(1)
