"""Capa mínima de acceso al LLM.

- Con ANTHROPIC_API_KEY (y MOCK_LLM distinto de 1) llama a la API real.
- Sin API key funciona en MODO SIMULADO: cada agente trae una respuesta de ejemplo,
  así el pipeline completo se puede demostrar sin internet ni costo.
"""
import os
import re

MODEL = os.getenv("LLM_MODEL", "claude-sonnet-5-5")


def usar_llm_real() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY")) and os.getenv("MOCK_LLM", "0") != "1"


def llamar_llm(system: str, prompt: str, simulado) -> str:
    """Llama al LLM real o, si no está disponible, ejecuta la función `simulado`."""
    if not usar_llm_real():
        return simulado()
    import anthropic

    cliente = anthropic.Anthropic()
    respuesta = cliente.messages.create(
        model=MODEL,
        max_tokens=2500,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in respuesta.content if b.type == "text")


def extraer_codigo(texto: str) -> str:
    """Quita las vallas ``` si el modelo las incluyó."""
    m = re.search(r"```(?:python)?\n(.*?)```", texto, re.S)
    return (m.group(1) if m else texto).strip() + "\n"
