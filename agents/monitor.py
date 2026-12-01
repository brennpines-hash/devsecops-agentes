"""Agente Monitor: calcula las métricas de evaluación de la corrida y las guarda en metrics.json."""
import json
import os
import time


def registrar_metricas(estado: dict, workspace: str) -> dict:
    intentos = estado.get("intentos", 0)
    metricas = {
        "estado_final": estado.get("estado"),
        "lead_time_segundos": round(time.time() - estado["inicio"], 2),
        "intentos_programador": intentos,
        "reintentos_por_retroalimentacion": max(intentos - 1, 0),
        "pruebas_aprobadas": estado.get("pruebas", {}).get("paso", False),
        "cobertura_codigo_pct": estado.get("pruebas", {}).get("cobertura"),
        "fallos_de_pruebas_detectados": estado.get("fallos_pruebas", 0),
        "hallazgos_seguridad_detectados": estado.get("hallazgos_totales", 0),
        "hallazgos_seguridad_pendientes": len(estado.get("hallazgos", [])),
        "aprobacion_humana": estado.get("aprobado", False),
        "despliegue": estado.get("despliegue", {}),
    }
    with open(os.path.join(workspace, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metricas, f, ensure_ascii=False, indent=2)
    return metricas
