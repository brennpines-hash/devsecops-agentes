"""Agente Analista: convierte un requerimiento en historias de usuario."""
import json

from agents.llm import llamar_llm

SYSTEM = (
    "Eres el Agente Analista de un equipo DevSecOps. Convierte el requerimiento en "
    "historias de usuario con el formato 'Como <rol> quiero <acción> para <beneficio>'. "
    "Responde SOLO con una lista JSON de objetos con las claves: id, historia, criterios "
    "(lista de criterios de aceptación)."
)


def _simulado() -> str:
    historias = [
        {
            "id": "HU-1",
            "historia": "Como cliente quiero agregar productos al carrito para comprarlos juntos.",
            "criterios": ["Se puede agregar un producto con cantidad", "La cantidad debe ser positiva"],
        },
        {
            "id": "HU-2",
            "historia": "Como cliente quiero quitar productos del carrito para corregir mi compra.",
            "criterios": ["Quitar un producto lo elimina del carrito"],
        },
        {
            "id": "HU-3",
            "historia": "Como cliente quiero ver el total del carrito para saber cuánto pagaré.",
            "criterios": ["El total suma precio por cantidad de cada producto"],
        },
    ]
    return json.dumps(historias, ensure_ascii=False)


def analizar(requerimiento: str) -> list:
    texto = llamar_llm(SYSTEM, requerimiento, _simulado)
    try:
        inicio, fin = texto.index("["), texto.rindex("]") + 1
        return json.loads(texto[inicio:fin])
    except (ValueError, json.JSONDecodeError):
        return [{"id": "HU-1", "historia": requerimiento, "criterios": []}]
