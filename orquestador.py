"""Orquestador: coordina a los agentes como un grafo de estados con LangGraph.

Flujo:
  analista -> programador -> tester --(falla)--> programador
                                |
                             (pasa)
                                v
                            security --(hallazgos)--> programador
                                |
                             (limpio)
                                v
                             devops (aprobación humana) -> monitor -> FIN

Si se agotan los intentos, se escala a una persona y el flujo termina con estado "escalado".
"""
import os
import time
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from agents import analista, devops, monitor, programador, security, tester


class Estado(TypedDict, total=False):
    requerimiento: str
    workspace: str
    max_intentos: int
    pedir_aprobacion: bool
    inicio: float
    historias: list
    codigo: str
    pruebas_codigo: str
    pruebas: dict
    hallazgos: list
    feedback: list
    intentos: int
    fallos_pruebas: int
    hallazgos_totales: int
    aprobado: bool
    despliegue: dict
    estado: str
    metricas: dict
    bitacora: list


def _log(estado: Estado, agente: str, mensaje: str) -> list:
    linea = f"[{agente}] {mensaje}"
    print(linea, flush=True)
    return estado.get("bitacora", []) + [linea]


# ----------------------------- nodos (agentes) -----------------------------
def nodo_analista(e: Estado) -> dict:
    historias = analista.analizar(e["requerimiento"])
    return {"historias": historias, "bitacora": _log(e, "Analista", f"{len(historias)} historias de usuario generadas")}


def nodo_programador(e: Estado) -> dict:
    intentos = e.get("intentos", 0) + 1
    codigo = programador.programar(e["historias"], e.get("feedback", []))
    with open(os.path.join(e["workspace"], "cart.py"), "w", encoding="utf-8") as f:
        f.write(codigo)
    return {"codigo": codigo, "intentos": intentos,
            "bitacora": _log(e, "Programador", f"código generado (intento {intentos})")}


def nodo_tester(e: Estado) -> dict:
    ws = e["workspace"]
    pruebas_codigo = e.get("pruebas_codigo") or tester.generar_pruebas(e["historias"], e["codigo"])
    with open(os.path.join(ws, "test_cart.py"), "w", encoding="utf-8") as f:
        f.write(pruebas_codigo)
    res = tester.ejecutar_pruebas(ws)
    cambios = {"pruebas_codigo": pruebas_codigo, "pruebas": res}
    if res["paso"]:
        cambios["bitacora"] = _log(e, "Tester", f"pruebas OK (cobertura {res['cobertura']}%)")
    else:
        cambios["fallos_pruebas"] = e.get("fallos_pruebas", 0) + 1
        cambios["feedback"] = e.get("feedback", []) + ["[TESTER] Pruebas fallidas:\n" + res["salida"][-1500:]]
        cambios["bitacora"] = _log(e, "Tester", "pruebas FALLIDAS -> se devuelve al Programador")
    return cambios


def nodo_security(e: Estado) -> dict:
    hallazgos = security.analizar_seguridad(e["workspace"])
    cambios = {"hallazgos": hallazgos, "hallazgos_totales": e.get("hallazgos_totales", 0) + len(hallazgos)}
    if security.bloquea(hallazgos):
        detalle = "; ".join(f"{h['regla']} ({h['severidad']}, línea {h['linea']}): {h['mensaje']}" for h in hallazgos)
        cambios["feedback"] = e.get("feedback", []) + ["[SECURITY] " + detalle]
        cambios["bitacora"] = _log(e, "Security", f"{len(hallazgos)} hallazgo(s) bloqueante(s): {detalle}")
    else:
        cambios["bitacora"] = _log(e, "Security", "análisis estático limpio, sin hallazgos bloqueantes")
    return cambios


def nodo_devops(e: Estado) -> dict:
    aprobado = True
    if e.get("pedir_aprobacion"):
        aprobado = input("[Humano] ¿Aprobar el despliegue? [s/N]: ").strip().lower() == "s"
    if not aprobado:
        return {"aprobado": False, "estado": "rechazado_por_humano",
                "bitacora": _log(e, "DevOps", "despliegue rechazado por la persona supervisora")}
    resultado = devops.desplegar(e["workspace"])
    return {"aprobado": True, "despliegue": resultado, "estado": "desplegado",
            "bitacora": _log(e, "DevOps", resultado["detalle"])}


def nodo_monitor(e: Estado) -> dict:
    metricas = monitor.registrar_metricas(e, e["workspace"])
    return {"metricas": metricas,
            "bitacora": _log(e, "Monitor", f"métricas guardadas en metrics.json (lead time {metricas['lead_time_segundos']} s)")}


def nodo_escalar(e: Estado) -> dict:
    return {"estado": "escalado",
            "bitacora": _log(e, "Orquestador", f"{e['intentos']} intentos agotados: se escala a una persona")}


# ----------------------------- rutas condicionales -----------------------------
def ruta_tras_tester(e: Estado) -> str:
    if e["pruebas"]["paso"]:
        return "security"
    return "programador" if e["intentos"] < e["max_intentos"] else "escalar"


def ruta_tras_security(e: Estado) -> str:
    if not security.bloquea(e["hallazgos"]):
        return "devops"
    return "programador" if e["intentos"] < e["max_intentos"] else "escalar"


def construir_grafo():
    g = StateGraph(Estado)
    g.add_node("analista", nodo_analista)
    g.add_node("programador", nodo_programador)
    g.add_node("tester", nodo_tester)
    g.add_node("security", nodo_security)
    g.add_node("devops", nodo_devops)
    g.add_node("escalar", nodo_escalar)
    g.add_node("monitor", nodo_monitor)

    g.add_edge(START, "analista")
    g.add_edge("analista", "programador")
    g.add_edge("programador", "tester")
    g.add_conditional_edges("tester", ruta_tras_tester,
                            {"security": "security", "programador": "programador", "escalar": "escalar"})
    g.add_conditional_edges("security", ruta_tras_security,
                            {"devops": "devops", "programador": "programador", "escalar": "escalar"})
    g.add_edge("devops", "monitor")
    g.add_edge("escalar", "monitor")
    g.add_edge("monitor", END)
    return g.compile()


def ejecutar(requerimiento: str, workspace: str, max_intentos: int = 4, pedir_aprobacion: bool = False) -> Estado:
    os.makedirs(workspace, exist_ok=True)
    estado_inicial: Estado = {
        "requerimiento": requerimiento,
        "workspace": workspace,
        "max_intentos": max_intentos,
        "pedir_aprobacion": pedir_aprobacion,
        "inicio": time.time(),
        "feedback": [],
        "intentos": 0,
        "bitacora": [],
    }
    return construir_grafo().invoke(estado_inicial)
