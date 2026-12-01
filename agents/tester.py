"""Agente Tester: genera casos de prueba y los ejecuta con Pytest."""
import importlib.util
import json
import re
import subprocess
import sys

from agents.llm import extraer_codigo, llamar_llm

SYSTEM = (
    "Eres el Agente Tester. Escribe pruebas Pytest para cart.py (clase Cart y función "
    "find_product(conn, nombre)) a partir de las historias y criterios de aceptación. "
    "Importa con: from cart import Cart, find_product. Responde SOLO con el código."
)

PRUEBAS_SIMULADAS = '''import sqlite3

import pytest
from cart import Cart, find_product


def test_agregar_y_total():
    c = Cart()
    c.add("lapiz", 10.0, 2)
    c.add("cuaderno", 25.5)
    assert c.total() == 45.5


def test_quitar_producto():
    c = Cart()
    c.add("lapiz", 10.0)
    c.remove("lapiz")
    assert c.total() == 0


def test_cantidad_negativa_rechazada():
    c = Cart()
    with pytest.raises(ValueError):
        c.add("lapiz", 10.0, -1)


def test_buscar_producto():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE products (name TEXT, price REAL)")
    conn.execute("INSERT INTO products VALUES ('lapiz', 10.0)")
    assert find_product(conn, "lapiz") == ("lapiz", 10.0)
    assert find_product(conn, "inexistente") is None
'''


def generar_pruebas(historias: list, codigo: str) -> str:
    prompt = (
        "Historias:\n" + json.dumps(historias, ensure_ascii=False, indent=2) + "\n\nCódigo:\n" + codigo
    )
    return extraer_codigo(llamar_llm(SYSTEM, prompt, lambda: PRUEBAS_SIMULADAS))


def ejecutar_pruebas(workspace: str) -> dict:
    """Corre Pytest dentro del workspace y devuelve resultado, salida y cobertura."""
    comando = [sys.executable, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider"]
    if importlib.util.find_spec("pytest_cov"):
        comando += ["--cov=cart", "--cov-report=term"]
    r = subprocess.run(comando, cwd=workspace, capture_output=True, text=True, timeout=120)
    salida = r.stdout + r.stderr
    m = re.search(r"(?:TOTAL|cart\.py)\s+\d+\s+\d+\s+(\d+)%", salida)
    return {
        "paso": r.returncode == 0,
        "salida": salida.strip(),
        "cobertura": int(m.group(1)) if m else None,
    }
