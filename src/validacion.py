"""
validacion.py
-------------

Segunda capa de validación (rol B, Semana 3): convierte el dict que devuelve
llm_client.extraer_ticket() en un objeto tipado, o dice por qué no se puede.

Qué se valida ya ANTES de llegar aquí (no se repite):
  - JSON parseable, con reparación de vallas markdown / texto sobrante.
  - Cumplimiento del esquema (documind_schema.json) con jsonschema: campos
    obligatorios, enums, additionalProperties.
  - Indicadores de calidad (evidencia literal, acción de relleno o de una
    palabra): calidad.py, que decide el estado "degradado".

Qué añade pydantic:
  - Un objeto tipado (`ticket.prioridad`, `ticket.meta.evidencia`) en vez de
    dicts con claves de texto, para que informe.py no dependa de strings.
  - Textos no vacíos ni de solo espacios (jsonschema acepta "" y "   ").
  - Espacios sobrantes recortados en los extremos.
  - Una función única, `validar()`, que nunca lanza: devuelve el resultado
    o una lista de errores lista para guardar en el registro de descartes.

Los enums están duplicados a propósito (aquí y en documind_schema.json).
tests/test_validacion.py comprueba que siguen iguales: si alguien cambia
el esquema y olvida este fichero, el test falla en vez de descubrirse en
el lote.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

CAMPOS_NEGOCIO = ("resumen", "categoria", "prioridad", "producto", "accion", "sentimiento")


class _Base(BaseModel):
    # forbid: una clave inesperada es un error, igual que additionalProperties
    # en el esquema. strip_whitespace: el modelo a veces deja espacios al final.
    # min_length=1 se aplica DESPUÉS de recortar, así que "   " no pasa.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, str_min_length=1)


class Meta(_Base):
    evidencia: str
    omitidos: list[Literal["resumen", "categoria", "prioridad", "producto", "accion", "sentimiento"]]


class TicketExtraido(_Base):
    resumen: str
    categoria: Literal["acceso", "hardware", "software", "conexion", "facturacion", "consulta", "otros"]
    prioridad: Literal["baja", "media", "alta", "critica"]
    producto: str
    accion: str
    sentimiento: Literal["positivo", "neutro", "frustrado", "hostil"]
    meta: Meta


def _formatear(error: ValidationError) -> list[str]:
    """Mismo formato que validar_esquema() de llm_client: "campo: qué falla"."""
    return sorted(
        f"{'/'.join(map(str, e['loc'])) or '(raíz)'}: {e['msg']}" for e in error.errors()
    )


def validar(datos: Any) -> tuple[TicketExtraido | None, list[str]]:
    """Valida el dict de una extracción. Nunca lanza.

    Devuelve (ticket, []) si es válido, o (None, errores) si no.
    """
    try:
        return TicketExtraido.model_validate(datos), []
    except ValidationError as e:
        return None, _formatear(e)
