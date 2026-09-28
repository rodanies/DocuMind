import copy
import json
import unittest
from pathlib import Path

from validacion import TicketExtraido, validar

RAIZ = Path(__file__).resolve().parent.parent

VALIDO = {
    "resumen": "El usuario no puede exportar informes a PDF.",
    "categoria": "software",
    "prioridad": "alta",
    "producto": "exportación PDF",
    "accion": "investigar el fallo de exportación",
    "sentimiento": "neutro",
    "meta": {"evidencia": "el archivo se descarga pero aparece en blanco", "omitidos": []},
}


def con(**cambios):
    d = copy.deepcopy(VALIDO)
    d.update(cambios)
    return d


class TestValidar(unittest.TestCase):
    def test_valido(self):
        ticket, errores = validar(VALIDO)
        self.assertEqual(errores, [])
        self.assertEqual(ticket.prioridad, "alta")
        self.assertEqual(ticket.meta.evidencia, VALIDO["meta"]["evidencia"])

    def test_enum_fuera_de_lista(self):
        ticket, errores = validar(con(prioridad="urgente"))
        self.assertIsNone(ticket)
        self.assertTrue(any(e.startswith("prioridad:") for e in errores))

    def test_campo_que_falta(self):
        d = copy.deepcopy(VALIDO)
        del d["accion"]
        ticket, errores = validar(d)
        self.assertIsNone(ticket)
        self.assertTrue(any(e.startswith("accion:") for e in errores))

    def test_clave_inesperada(self):
        ticket, errores = validar(con(extra="x"))
        self.assertIsNone(ticket)

    def test_texto_de_solo_espacios(self):
        ticket, _ = validar(con(resumen="    "))
        self.assertIsNone(ticket)

    def test_recorta_espacios(self):
        ticket, _ = validar(con(producto="  exportación PDF "))
        self.assertEqual(ticket.producto, "exportación PDF")

    def test_omitidos_invalido(self):
        d = con(meta={"evidencia": "x", "omitidos": ["nombre"]})
        ticket, errores = validar(d)
        self.assertIsNone(ticket)
        self.assertTrue(any(e.startswith("meta/omitidos") for e in errores))

    def test_no_es_un_objeto(self):
        for basura in (None, [], "texto", 3):
            ticket, errores = validar(basura)
            self.assertIsNone(ticket)
            self.assertTrue(errores)


class TestSincroniaConEsquema(unittest.TestCase):
    """Los enums de pydantic y los de documind_schema.json no pueden divergir."""

    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads((RAIZ / "documind_schema.json").read_text(encoding="utf-8"))
        cls.modelo = TicketExtraido.model_json_schema()

    def test_campos_y_obligatorios(self):
        self.assertEqual(set(self.modelo["properties"]), set(self.schema["properties"]))
        self.assertEqual(set(self.modelo["required"]), set(self.schema["required"]))

    def test_enums_de_negocio(self):
        for campo in ("categoria", "prioridad", "sentimiento"):
            self.assertEqual(
                self.modelo["properties"][campo]["enum"],
                self.schema["properties"][campo]["enum"],
                campo,
            )

    def test_enum_de_omitidos(self):
        esquema = self.schema["properties"]["meta"]["properties"]["omitidos"]["items"]["enum"]
        pyd = self.modelo["$defs"]["Meta"]["properties"]["omitidos"]["items"]["enum"]
        self.assertEqual(pyd, esquema)

    # --- Añadido en la Semana 3 ---
    # Los tests de arriba comparan los campos de PRIMER NIVEL de
    # TicketExtraido contra el esquema, pero nunca los subcampos de "meta".
    # Como _Base usa extra="forbid", si Daniel añade o quita un campo dentro
    # de meta en la v1 del esquema (p. ej. al resolver el conflicto de
    # meta.evidencia), pydantic seguiría validando solo evidencia/omitidos:
    # el test de sincronía pasaría igual y el lote empezaría a descartar los
    # 30 tickets en la etapa "pydantic" el lunes, sin que ningún test lo
    # avisara antes.
    def test_campos_de_meta(self):
        esquema_meta = self.schema["properties"]["meta"]
        pyd_meta = self.modelo["$defs"]["Meta"]
        self.assertEqual(
            set(pyd_meta["properties"]), set(esquema_meta["properties"]),
            "Los subcampos de meta en validacion.py y en el esquema han divergido",
        )
        self.assertEqual(
            set(pyd_meta.get("required", [])), set(esquema_meta.get("required", [])),
            "Los subcampos obligatorios de meta han divergido",
        )


if __name__ == "__main__":
    unittest.main()