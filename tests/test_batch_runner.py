"""
Tests de batch_runner.resumir(): los contadores del lote, a partir de
registros escritos a mano. No usan servidor ni carpeta de tickets: eso ya lo
cubren test_reintentos.py (el pipeline por ticket) y la corrida real del
lunes (los 30 tickets de verdad).

También prueba nombres_base_repetidos() y main() con carpetas temporales:
el lote debe abortar, antes de llamar al modelo, cuando dos ficheros
(p. ej. demo_03.txt y demo_03.pdf) guardarían su resultado en el mismo
<nombre base>.json.
"""

import sys
from pathlib import Path
from types import SimpleNamespace

import batch_runner
from batch_runner import nombres_base_repetidos, resumir

OK_SIN_REINTENTO = {
    "ticket": "ticket_02.txt",
    "resultado": "ok",
    "avisos": [],
    "datos": {},
    "modelo": "qwen2.5:14b-instruct-q4_K_M",
    "url": "http://ollama-amd:11434",
    "prompt": "extraccion_v0.txt",
    "n_intentos": 1,
    "reparacion": None,
    "tiempo_s": 2.5,
}

# Un ticket que necesitó reintento y ACABÓ bien: cuenta como "reintentado" Y
# como "recuperado_por_reintento", y su lista de avisos final está vacía
# (avisos_por_tipo no debe contar nada de él).
OK_CON_REINTENTO = {
    "ticket": "ticket_09.txt",
    "resultado": "ok",
    "avisos": [],
    "datos": {},
    "modelo": "qwen2.5:14b-instruct-q4_K_M",
    "url": "http://ollama-amd:11434",
    "prompt": "extraccion_v0.txt",
    "n_intentos": 2,
    "reparacion": None,
    "tiempo_s": 4.89,
}

# Reintentó pero SIGUIÓ con el aviso: "reintentado" sí, "recuperado" no, y su
# aviso final SÍ cuenta en avisos_por_tipo.
DEGRADADO_CON_REINTENTO = {
    "ticket": "ticket_19.txt",
    "resultado": "degradado",
    "avisos": ["evidencia_literal"],
    "datos": {},
    "modelo": "qwen2.5:14b-instruct-q4_K_M",
    "url": "http://ollama-amd:11434",
    "prompt": "extraccion_v0.txt",
    "n_intentos": 2,
    "reparacion": None,
    "tiempo_s": 4.97,
}

CON_REPARACION = {
    "ticket": "ticket_20.txt",
    "resultado": "ok",
    "avisos": [],
    "datos": {},
    "modelo": "qwen2.5:14b-instruct-q4_K_M",
    "url": "http://ollama-amd:11434",
    "prompt": "extraccion_v0.txt",
    "n_intentos": 1,
    "reparacion": "desenvolver_markdown",
    "tiempo_s": 3.1,
}

DESCARTE_LECTURA = {
    "ticket": "roto.pdf",
    "resultado": "descartado",
    "etapa": "lectura",
    "motivo": "EmptyDocumentError: ...",
}

DESCARTE_MODELO = {
    "ticket": "ticket_x.txt",
    "resultado": "descartado",
    "etapa": "modelo",
    "motivo": "LLMConnectionError: ...",
}

LOTE_COMPLETO = [
    OK_SIN_REINTENTO,
    OK_CON_REINTENTO,
    DEGRADADO_CON_REINTENTO,
    CON_REPARACION,
    DESCARTE_LECTURA,
    DESCARTE_MODELO,
]


def test_contadores_basicos():
    r = resumir(LOTE_COMPLETO, total=6, abortado=None, tiempo_lote_s=30.0)
    assert r["total"] == 6
    assert r["procesados"] == 6
    assert r["por_resultado"] == {"ok": 3, "degradado": 1, "descartado": 2}
    assert r["descartados_por_etapa"] == {"lectura": 1, "modelo": 1}


def test_reintentados_cuenta_tanto_los_recuperados_como_los_que_siguen_mal():
    r = resumir(LOTE_COMPLETO, total=6, abortado=None, tiempo_lote_s=30.0)
    # OK_CON_REINTENTO y DEGRADADO_CON_REINTENTO: n_intentos > 1 en ambos.
    assert r["reintentados"] == 2


def test_recuperados_por_reintento_solo_cuenta_los_que_acabaron_ok():
    r = resumir(LOTE_COMPLETO, total=6, abortado=None, tiempo_lote_s=30.0)
    # Solo OK_CON_REINTENTO: reintentó Y acabó "ok".
    # DEGRADADO_CON_REINTENTO reintentó pero no se recuperó, no cuenta aquí.
    assert r["recuperados_por_reintento"] == 1


def test_avisos_por_tipo_solo_cuenta_avisos_que_sobrevivieron():
    r = resumir(LOTE_COMPLETO, total=6, abortado=None, tiempo_lote_s=30.0)
    # OK_CON_REINTENTO tiene avisos=[] (se corrigió): no debe aparecer aquí.
    assert r["avisos_por_tipo"] == {"evidencia_literal": 1}


def test_reparaciones_por_tecnica():
    r = resumir(LOTE_COMPLETO, total=6, abortado=None, tiempo_lote_s=30.0)
    assert r["reparaciones_por_tecnica"] == {"desenvolver_markdown": 1}


def test_tiempo_medio_incluye_reintentos_pero_no_descartes_sin_tiempo():
    r = resumir(LOTE_COMPLETO, total=6, abortado=None, tiempo_lote_s=30.0)
    tiempos = [2.5, 4.89, 4.97, 3.1]  # los 4 registros con tiempo_s
    assert r["tiempo_medio_s"] == round(sum(tiempos) / len(tiempos), 2)
    assert r["tiempo_max_s"] == 4.97


def test_tiempo_medio_sin_reintento_excluye_los_reintentados():
    r = resumir(LOTE_COMPLETO, total=6, abortado=None, tiempo_lote_s=30.0)
    # Solo OK_SIN_REINTENTO (2.5) y CON_REPARACION (3.1) tienen n_intentos == 1.
    assert r["tiempo_medio_sin_reintento_s"] == round((2.5 + 3.1) / 2, 2)


def test_modelo_prompt_url_son_los_del_lote():
    r = resumir(LOTE_COMPLETO, total=6, abortado=None, tiempo_lote_s=30.0)
    assert r["modelo"] == ["qwen2.5:14b-instruct-q4_K_M"]
    assert r["prompt"] == ["extraccion_v0.txt"]
    assert r["url"] == ["http://ollama-amd:11434"]


def test_prompt_sha_se_resume_igual_que_el_prompt():
    registros = [
        {**OK_SIN_REINTENTO, "prompt_sha": "aa21a8c0ad16"},
        {**OK_CON_REINTENTO, "prompt_sha": "aa21a8c0ad16"},
        DESCARTE_LECTURA,  # sin traza: no debe romper ni aportar nada
    ]
    r = resumir(registros, total=3, abortado=None, tiempo_lote_s=1.0)
    assert r["prompt_sha"] == ["aa21a8c0ad16"]


def test_prompt_sha_distinto_se_nota_en_el_resumen():
    registros = [
        {**OK_SIN_REINTENTO, "prompt_sha": "aaaaaaaaaaaa"},
        {**OK_CON_REINTENTO, "prompt_sha": "bbbbbbbbbbbb"},
    ]
    r = resumir(registros, total=2, abortado=None, tiempo_lote_s=1.0)
    assert r["prompt_sha"] == ["aaaaaaaaaaaa", "bbbbbbbbbbbb"]


def test_lote_vacio_no_revienta():
    r = resumir([], total=0, abortado=None, tiempo_lote_s=0.0)
    assert r["procesados"] == 0
    assert r["tiempo_medio_s"] is None
    assert r["tiempo_medio_sin_reintento_s"] is None
    assert r["tiempo_max_s"] is None
    assert r["por_resultado"] == {}
    assert r["modelo"] == []


def test_abortado_se_propaga_tal_cual():
    r = resumir([OK_SIN_REINTENTO], total=10, abortado="3 fallos seguidos", tiempo_lote_s=5.0)
    assert r["abortado"] == "3 fallos seguidos"


def test_tiempo_lote_s_es_independiente_de_los_tiempos_por_ticket():
    # tiempo_lote_s es el reloj de pared del lote entero (incluye E/S,
    # lectura, escritura de ficheros); no tiene por qué coincidir con la
    # suma de tiempo_s de cada ticket.
    r = resumir(LOTE_COMPLETO, total=6, abortado=None, tiempo_lote_s=123.4)
    assert r["tiempo_lote_s"] == 123.4


# ---------------------------------------------------------------------------
# nombres_base_repetidos(): dos ficheros con el mismo nombre base se pisarían
# al guardar <nombre base>.json
# ---------------------------------------------------------------------------


def test_sin_repetidos():
    ficheros = [Path("demo_01.txt"), Path("demo_02.pdf"), Path("demo_03.txt")]
    assert nombres_base_repetidos(ficheros) == {}


def test_txt_y_pdf_con_el_mismo_nombre_base():
    ficheros = [Path("demo_03.txt"), Path("demo_03.pdf"), Path("demo_04.txt")]
    assert nombres_base_repetidos(ficheros) == {"demo_03": ["demo_03.pdf", "demo_03.txt"]}


def test_repetidos_sin_distinguir_mayusculas():
    # En macOS y Windows "Demo_03.txt" y "demo_03.pdf" acabarían en el mismo
    # fichero de salida.
    ficheros = [Path("Demo_03.txt"), Path("demo_03.pdf")]
    assert list(nombres_base_repetidos(ficheros)) == ["demo_03"]


def test_lista_vacia_no_tiene_repetidos():
    assert nombres_base_repetidos([]) == {}


# ---------------------------------------------------------------------------
# main(): ejecuta el flujo real con carpetas temporales. Estos tests habrían
# detectado una comprobación mal colocada dentro de main(), que
# nombres_base_repetidos() por sí sola no puede ver.
# ---------------------------------------------------------------------------


def _lanzar(monkeypatch, carpeta, salida):
    monkeypatch.setattr(sys, "argv", ["batch_runner.py", str(carpeta), "--salida", str(salida)])
    return batch_runner.main()


def test_procesar_ticket_guarda_prompt_sha_en_la_traza(tmp_path, monkeypatch):
    # Sin servidor: read_document y extraer_ticket se sustituyen por dobles.
    fichero = tmp_path / "a.txt"
    fichero.write_text("hola", encoding="utf-8")
    datos = {
        "resumen": "El usuario no puede exportar informes a PDF.",
        "categoria": "software",
        "prioridad": "alta",
        "producto": "exportación PDF",
        "accion": "investigar el fallo de exportación",
        "sentimiento": "neutro",
        "meta": {"evidencia": "aparece en blanco", "omitidos": []},
    }
    res = SimpleNamespace(
        estado="conforme",
        utilizable=True,
        datos=datos,
        avisos=[],
        errores_esquema=[],
        intentos=[SimpleNamespace(modelo="falso", url="http://falso", crudo="{}")],
        reparacion=None,
        prompt="extraccion_v1.txt",
        prompt_sha="aa21a8c0ad16",
    )
    monkeypatch.setattr(batch_runner, "read_document", lambda f: "texto")
    monkeypatch.setattr(batch_runner, "extraer_ticket", lambda *a, **k: res)

    reg = batch_runner.procesar_ticket(fichero, None, 1)

    assert reg["resultado"] == "ok"
    assert reg["prompt"] == "extraccion_v1.txt"
    assert reg["prompt_sha"] == "aa21a8c0ad16"


def test_main_aborta_con_nombres_base_repetidos(tmp_path, monkeypatch, capsys):
    # El aborto ocurre antes de leer nada o llamar al modelo: no hace falta
    # servidor ni que los ficheros tengan contenido válido.
    (tmp_path / "x.txt").write_text("hola", encoding="utf-8")
    (tmp_path / "x.pdf").write_bytes(b"")
    salida = tmp_path / "salida"

    assert _lanzar(monkeypatch, tmp_path, salida) == 1
    assert "x.pdf, x.txt" in capsys.readouterr().err
    assert not salida.exists()  # no llegó a crear la carpeta de salida


def test_main_sin_repetidos_procesa_el_lote(tmp_path, monkeypatch):
    # El caso normal: una carpeta sin repetidos tiene que llegar hasta el
    # final. procesar_ticket se sustituye para no necesitar servidor.
    (tmp_path / "a.txt").write_text("hola", encoding="utf-8")
    monkeypatch.setattr(
        batch_runner,
        "procesar_ticket",
        lambda fichero, prompt, max_reintentos: {
            "ticket": fichero.name,
            "resultado": "ok",
            "avisos": [],
            "datos": {},
            "n_intentos": 1,
            "reparacion": None,
            "tiempo_s": 1.0,
        },
    )
    salida = tmp_path / "salida"

    assert _lanzar(monkeypatch, tmp_path, salida) == 0
    assert (salida / "a.json").exists()
    assert (salida / "resumen_lote.json").exists()