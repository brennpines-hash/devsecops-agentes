"""Agente DevOps: genera el Dockerfile, construye la imagen (opcional) y registra el despliegue."""
import os
import shutil
import subprocess

DOCKERFILE = """FROM python:3.12-slim
WORKDIR /app
COPY cart.py .
CMD ["python", "-c", "import cart; print('TiendaWeb: modulo de carrito listo')"]
"""


def desplegar(workspace: str) -> dict:
    ruta = os.path.join(workspace, "Dockerfile")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(DOCKERFILE)
    resultado = {"dockerfile": ruta, "imagen_construida": False, "detalle": "Dockerfile generado"}
    if os.getenv("BUILD_DOCKER") == "1" and shutil.which("docker"):
        r = subprocess.run(
            ["docker", "build", "-t", "tiendaweb:agentes", workspace],
            capture_output=True, text=True, timeout=600,
        )
        resultado["imagen_construida"] = r.returncode == 0
        resultado["detalle"] = "Imagen tiendaweb:agentes construida" if r.returncode == 0 else r.stderr[-300:]
    return resultado
