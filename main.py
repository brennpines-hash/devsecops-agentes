"""Punto de entrada del prototipo: sistema multiagente DevSecOps (TiendaWeb).

Uso:
    python main.py                       # modo simulado, sin API key
    python main.py --pedir-aprobacion    # pide aprobación humana antes de desplegar
    python main.py -r "El cliente quiere un carrito de compras con total"
"""
import argparse
import json
import sys

from orquestador import ejecutar

REQUERIMIENTO_POR_DEFECTO = (
    "TiendaWeb es una tienda en línea. Los clientes deben poder agregar productos a un "
    "carrito, quitarlos y ver el total a pagar."
)


def main() -> int:
    p = argparse.ArgumentParser(description="Sistema multiagente DevSecOps (prototipo)")
    p.add_argument("-r", "--requerimiento", default=REQUERIMIENTO_POR_DEFECTO)
    p.add_argument("-w", "--workspace", default="workspace", help="carpeta donde los agentes escriben el proyecto")
    p.add_argument("--max-intentos", type=int, default=4)
    p.add_argument("--pedir-aprobacion", action="store_true", help="aprobación humana antes de desplegar")
    args = p.parse_args()

    print("=== Sistema multiagente DevSecOps ===\n")
    estado = ejecutar(args.requerimiento, args.workspace, args.max_intentos, args.pedir_aprobacion)

    print("\n=== Métricas ===")
    print(json.dumps(estado.get("metricas", {}), ensure_ascii=False, indent=2))
    print(f"\nEstado final: {estado.get('estado')}")
    # Código de salida distinto de 0 si el pipeline no terminó desplegado (útil para CI).
    return 0 if estado.get("estado") == "desplegado" else 1


if __name__ == "__main__":
    sys.exit(main())
