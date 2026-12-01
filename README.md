# Prototipo: sistema multiagente DevSecOps (TiendaWeb)

Prototipo del proyecto final **"Diseño e implementación de un sistema multiagente para la
automatización del desarrollo de software bajo el enfoque DevSecOps"**.

Un **Orquestador** (LangGraph) coordina agentes especializados que reciben un requerimiento y
producen, prueban, revisan y "despliegan" código de un carrito de compras para la tienda en línea
TiendaWeb.

## Flujo

```
Requerimiento
   -> Analista      (historias de usuario)
   -> Programador   (cart.py)
   -> Tester        (Pytest + cobertura)    --falla--> Programador
   -> Security      (SAST)                  --falla--> Programador
   -> DevOps        (Dockerfile + aprobación humana opcional)
   -> Monitor       (metrics.json)
```

Si se agotan los intentos (por defecto 4), el Orquestador **escala a una persona**.

## Agentes incluidos

| Agente | Archivo | Qué hace |
|---|---|---|
| Orquestador | `orquestador.py` | Grafo de estados con LangGraph, rutas condicionales y reintentos |
| Analista | `agents/analista.py` | Requerimiento -> historias de usuario con criterios de aceptación |
| Programador | `agents/programador.py` | Genera y corrige `cart.py` según la retroalimentación |
| Tester | `agents/tester.py` | Genera pruebas y las ejecuta con Pytest (cobertura con pytest-cov) |
| Security | `agents/security.py` | SAST con reglas propias (SQL injection, eval, secretos...) y Semgrep opcional |
| DevOps | `agents/devops.py` | Genera el Dockerfile y construye la imagen (opcional) |
| Monitor | `agents/monitor.py` | Calcula las métricas de evaluación y las guarda en `metrics.json` |

## Cómo ejecutarlo

```bash
python -m venv .venv && source .venv/bin/activate    # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Por defecto corre en **modo simulado** (sin API key, sin internet y sin costo). Esto es ideal para
la demo: el primer intento del Programador trae dos defectos a propósito para que se vea el ciclo de
retroalimentación:

1. Intento 1: no valida cantidades negativas -> **falla Pytest** y se devuelve al Programador.
2. Intento 2: arma una consulta SQL con f-string -> **Security detecta SQL injection** y lo devuelve.
3. Intento 3: todo en verde -> DevOps genera el Dockerfile y Monitor guarda las métricas.

Los archivos generados quedan en la carpeta `workspace/` (`cart.py`, `test_cart.py`, `Dockerfile`, `metrics.json`).

### Con un LLM real

```bash
export ANTHROPIC_API_KEY="tu_api_key"
export MOCK_LLM=0
export LLM_MODEL="claude-sonnet-5-5"   # opcional
python main.py
```

Con un modelo real el resultado puede variar: puede acertar al primer intento o necesitar más
reintentos. Para usar otro proveedor (GPT-4o, Llama 3, Mistral) solo hay que cambiar la función
`llamar_llm` en `agents/llm.py`.

### Opciones

| Opción / variable | Efecto |
|---|---|
| `--pedir-aprobacion` | Pide aprobación humana antes de desplegar (human-in-the-loop) |
| `--max-intentos N` | Número máximo de intentos del Programador (por defecto 4) |
| `-r "texto"` | Requerimiento propio |
| `USE_SEMGREP=1` | Agrega Semgrep al análisis de seguridad (`pip install semgrep`) |
| `BUILD_DOCKER=1` | Construye la imagen Docker del proyecto generado (requiere Docker) |

## Pruebas del sistema

```bash
pytest tests --cov=agents --cov=orquestador
```

## Pipeline CI/CD

`.github/workflows/devsecops.yml` ejecuta en cada push o pull request:
Pytest con cobertura mínima de 70 % -> Semgrep (SAST) -> el sistema multiagente completo ->
métricas como artefacto -> construcción de la imagen Docker -> escaneo con Trivy.

Para activarlo, sube esta carpeta a un repositorio de GitHub; el workflow corre solo.

## Contenedor

```bash
docker build -t devsecops-agentes .
docker run --rm devsecops-agentes
```

## Qué NO incluye (queda como trabajo futuro)

Agente Diseñador (UML), DAST con OWASP ZAP, despliegue real, y Prometheus/Grafana (el Monitor
calcula las métricas, pero no las expone a un dashboard).
