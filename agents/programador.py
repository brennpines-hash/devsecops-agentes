"""Agente Programador: genera (y corrige) el código fuente.

Contrato del módulo generado (cart.py):
  - class Cart con add(nombre, precio, cantidad=1), remove(nombre) y total()
  - find_product(conn, nombre) -> (nombre, precio) | None   (sqlite3)

En modo simulado el primer intento trae DOS defectos a propósito para demostrar el
ciclo de retroalimentación: (1) no valida cantidades negativas (lo detecta el Tester)
y (2) arma una consulta SQL con f-string (lo detecta el Agente Security).
"""
import json

from agents.llm import extraer_codigo, llamar_llm

SYSTEM = (
    "Eres el Agente Programador. Escribe un único módulo Python llamado cart.py con: "
    "class Cart (métodos add(nombre, precio, cantidad=1), remove(nombre), total()) y la "
    "función find_product(conn, nombre) que busca en la tabla products(name, price) de "
    "sqlite3 y devuelve (name, price) o None. Valida entradas, usa consultas "
    "parametrizadas y no incluyas secretos. Responde SOLO con el código."
)


def _simulado(corregir_cantidad: bool, corregir_sql: bool) -> str:
    validacion = (
        "        if cantidad <= 0:\n"
        "            raise ValueError('La cantidad debe ser positiva')\n"
        if corregir_cantidad
        else ""
    )
    consulta = (
        '    cur = conn.execute("SELECT name, price FROM products WHERE name = ?", (nombre,))\n'
        if corregir_sql
        else '    cur = conn.execute(f"SELECT name, price FROM products WHERE name = \'{nombre}\'")\n'
    )
    return (
        '"""Carrito de compras de TiendaWeb (generado por el Agente Programador)."""\n\n\n'
        "class Cart:\n"
        "    def __init__(self):\n"
        "        self.items = {}\n\n"
        "    def add(self, nombre, precio, cantidad=1):\n"
        f"{validacion}"
        "        _, cant = self.items.get(nombre, (precio, 0))\n"
        "        self.items[nombre] = (precio, cant + cantidad)\n\n"
        "    def remove(self, nombre):\n"
        "        self.items.pop(nombre, None)\n\n"
        "    def total(self):\n"
        "        return sum(p * c for p, c in self.items.values())\n\n\n"
        "def find_product(conn, nombre):\n"
        f"{consulta}"
        "    return cur.fetchone()\n"
    )


def programar(historias: list, feedback: list) -> str:
    prompt = "Historias de usuario:\n" + json.dumps(historias, ensure_ascii=False, indent=2)
    if feedback:
        prompt += "\n\nCorrige estos problemas detectados por otros agentes:\n" + "\n".join(feedback)
    corregir_cantidad = any(f.startswith("[TESTER]") for f in feedback)
    corregir_sql = any(f.startswith("[SECURITY]") and "sql" in f.lower() for f in feedback)
    texto = llamar_llm(SYSTEM, prompt, lambda: _simulado(corregir_cantidad, corregir_sql))
    return extraer_codigo(texto)
