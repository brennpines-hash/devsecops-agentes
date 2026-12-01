"""Agente Security: análisis estático (SAST) del código generado.

Usa reglas propias (rápidas y sin dependencias) y, si USE_SEMGREP=1 y Semgrep está
instalado, agrega también sus hallazgos. Las severidades CRITICAL y HIGH bloquean el pipeline.
"""
import json
import os
import re
import shutil
import subprocess

BLOQUEANTES = {"CRITICAL", "HIGH"}

REGLAS = [
    ("sql-injection", "CRITICAL", re.compile(r"execute\(\s*f[\"']"),
     "Consulta SQL armada con f-string; usar parámetros (?)."),
    ("sql-injection", "CRITICAL", re.compile(r"execute\(\s*[\"'].*[\"']\s*(\+|%)"),
     "Consulta SQL concatenada; usar parámetros (?)."),
    ("eval-exec", "HIGH", re.compile(r"\b(eval|exec)\("), "Uso de eval/exec con posible entrada del usuario."),
    ("shell-true", "HIGH", re.compile(r"shell\s*=\s*True"), "subprocess con shell=True."),
    ("secreto-en-codigo", "HIGH",
     re.compile(r"(?i)(password|secret|api_key|token)\s*=\s*[\"'][^\"']+[\"']"),
     "Posible secreto escrito en el código."),
    ("deserializacion-insegura", "HIGH", re.compile(r"pickle\.loads?\("), "Deserialización con pickle."),
]


def _semgrep(workspace: str) -> list:
    if os.getenv("USE_SEMGREP") != "1" or not shutil.which("semgrep"):
        return []
    try:
        r = subprocess.run(
            ["semgrep", "--config", "p/python", "--json", "--quiet", workspace],
            capture_output=True, text=True, timeout=300,
        )
        datos = json.loads(r.stdout or "{}")
    except (subprocess.SubprocessError, json.JSONDecodeError):
        return []
    sev = {"ERROR": "HIGH", "WARNING": "MEDIUM", "INFO": "LOW"}
    return [
        {
            "regla": "semgrep:" + h["check_id"].split(".")[-1],
            "severidad": sev.get(h["extra"].get("severity", "INFO"), "LOW"),
            "linea": h["start"]["line"],
            "mensaje": h["extra"].get("message", "")[:160],
        }
        for h in datos.get("results", [])
    ]


def analizar_seguridad(workspace: str) -> list:
    hallazgos = []
    with open(os.path.join(workspace, "cart.py"), encoding="utf-8") as f:
        for n, linea in enumerate(f, 1):
            for regla, sev, patron, msg in REGLAS:
                if patron.search(linea):
                    hallazgos.append({"regla": regla, "severidad": sev, "linea": n, "mensaje": msg})
    return hallazgos + _semgrep(workspace)


def bloquea(hallazgos: list) -> bool:
    return any(h["severidad"] in BLOQUEANTES for h in hallazgos)
