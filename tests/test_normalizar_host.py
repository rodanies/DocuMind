"""normalizar_host(): de lo que el usuario escribe en DOCUMIND_OLLAMA_URL (o
--host) a una URL que requests acepte. Sin servidor."""

import importlib.util
from pathlib import Path

import pytest

# benchmarks/ no está en el pythonpath de pytest.ini (de Ángela): se carga
# por ruta, como en test_comparar_variantes.py.
_RUTA = Path(__file__).resolve().parent.parent / "benchmarks" / "benchmark_model.py"
_spec = importlib.util.spec_from_file_location("benchmark_model", _RUTA)
benchmark_model = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(benchmark_model)
normalizar_host = benchmark_model.normalizar_host


@pytest.mark.parametrize(
    "valor, esperado",
    [
        # Sin esquema y sin puerto, como los acepta el CLI de Ollama.
        ("100.64.1.2:11434", "http://100.64.1.2:11434"),
        ("ollama-amd", "http://ollama-amd:11434"),
        ("http://ollama-amd:11434/", "http://ollama-amd:11434"),
        # Direcciones de escucha: válidas para escuchar, no para conectarse.
        ("0.0.0.0:11434", "http://127.0.0.1:11434"),
        ("[::]:11434", "http://[::1]:11434"),
        # IPv6: en la URL van entre corchetes, o el puerto se confunde con
        # el último grupo de la dirección.
        ("[fd7a:115c:a1e0::1]:11434", "http://[fd7a:115c:a1e0::1]:11434"),
        ("http://[::1]:11434", "http://[::1]:11434"),
    ],
)
def test_normalizar_host(valor, esperado):
    assert normalizar_host(valor) == esperado
