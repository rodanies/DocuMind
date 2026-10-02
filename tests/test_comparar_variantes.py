"""tickets_inestables(): el recuento de las variantes neutras del prompt.
Sin servidor: corridas sintéticas con la forma de results_*.json."""

import importlib.util
from pathlib import Path

# benchmarks/ no está en el pythonpath de pytest.ini (de Ángela): se carga
# por ruta para no tocar ese fichero.
_RUTA = Path(__file__).resolve().parent.parent / "benchmarks" / "benchmark_model.py"
_spec = importlib.util.spec_from_file_location("benchmark_model", _RUTA)
benchmark_model = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(benchmark_model)
tickets_inestables = benchmark_model.tickets_inestables


def corrida(**sentimientos):
    return {
        "detalle": [
            {"ticket": t, "forzado": {"extraido": {"sentimiento": s}}}
            for t, s in sentimientos.items()
        ]
    }


def test_cambios_opuestos_cuentan_aunque_la_precision_no_cambie():
    base = corrida(ticket_05="frustrado", ticket_19="neutro", ticket_01="neutro")
    variante = corrida(ticket_05="neutro", ticket_19="frustrado", ticket_01="neutro")
    assert tickets_inestables([base, variante], "forzado", "sentimiento") == {
        "ticket_05": ["frustrado", "neutro"],
        "ticket_19": ["neutro", "frustrado"],
    }


def test_basta_con_que_una_de_tres_corridas_difiera():
    a, b = corrida(ticket_01="neutro"), corrida(ticket_01="neutro")
    c = corrida(ticket_01="hostil")
    assert tickets_inestables([a, b, c], "forzado", "sentimiento") == {
        "ticket_01": ["neutro", "neutro", "hostil"]
    }


def test_salida_no_parseable_cuenta_como_cambio():
    base = corrida(ticket_01="neutro")
    rota = {"detalle": [{"ticket": "ticket_01", "forzado": {"extraido": None}}]}
    assert tickets_inestables([base, rota], "forzado", "sentimiento") == {
        "ticket_01": ["neutro", None]
    }
