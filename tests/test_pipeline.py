"""Pruebas del propio sistema de agentes (corren en modo simulado, sin API)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["MOCK_LLM"] = "1"

from agents import security  # noqa: E402
from orquestador import ejecutar  # noqa: E402


def test_pipeline_completo_con_retroalimentacion(tmp_path):
    estado = ejecutar("carrito de compras", str(tmp_path), max_intentos=4)
    assert estado["estado"] == "desplegado"
    # intento 1: falla Pytest; intento 2: falla Security; intento 3: todo en verde
    assert estado["intentos"] == 3
    assert estado["fallos_pruebas"] == 1
    assert estado["hallazgos_totales"] >= 1
    assert (tmp_path / "Dockerfile").exists()
    metricas = json.loads((tmp_path / "metrics.json").read_text(encoding="utf-8"))
    assert metricas["hallazgos_seguridad_pendientes"] == 0


def test_se_escala_si_se_agotan_los_intentos(tmp_path):
    estado = ejecutar("carrito de compras", str(tmp_path), max_intentos=1)
    assert estado["estado"] == "escalado"


def test_security_detecta_sql_injection(tmp_path):
    (tmp_path / "cart.py").write_text('conn.execute(f"SELECT * FROM t WHERE a = \'{x}\'")\n', encoding="utf-8")
    hallazgos = security.analizar_seguridad(str(tmp_path))
    assert security.bloquea(hallazgos)
    assert hallazgos[0]["regla"] == "sql-injection"
