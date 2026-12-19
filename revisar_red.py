"""Inspecciona exposición de red entrante (netstat -ano) y política saliente (negar por defecto)."""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path

from agente import red
from agente.politica import Politica, PoliticaInvalida

RAIZ = Path(__file__).resolve().parent
REPORTE = RAIZ / "03_Evaluation_and_Risk_Assessment" / "revision_red.md"


def puertos_escuchando() -> list[tuple[int, str]]:
    """Ejecuta netstat -ano y revisa puertos relevantes (8000 OVMS, 8501 Streamlit/UI)."""
    res = subprocess.run(["netstat", "-ano"], capture_output=True, text=True)
    hallados = []
    for linea in res.stdout.splitlines():
        if "LISTENING" not in linea.upper():
            continue
        for puerto in (8000, 8501):
            if f":{puerto} " in linea:
                partes = linea.split()
                dir_local = partes[1] if len(partes) > 1 else ""
                hallados.append((puerto, dir_local))
    return hallados


def main() -> int:
    try:
        pol = Politica()
    except PoliticaInvalida as e:
        print(f"[FALLA] {e}")
        return 1

    print("\n=== Revisión de Exposición de Red (FacturaTess Local) ===\n")
    puertos = puertos_escuchando()
    print("ENTRANTE · netstat -ano (puertos 8000 y 8501):")
    if not puertos:
        print("  [OK] Ningún servidor escuchando en puertos 8000 ni 8501 (inferencia OpenVINO GenAI en proceso).")
    else:
        for p, d in puertos:
            estado = "[OK]" if d.startswith("127.0.0.1:") else "[RIESGO 0.0.0.0]"
            print(f"  {estado} Puerto {p} escuchando en {d}")

    print("\nSALIENTE · política de red:")
    print(f"  red_por_defecto         : {pol.fijas['red_por_defecto']}")
    print(f"  destinos_red_permitidos : {pol.ajustables['destinos_red_permitidos']}")
    print(f"  telemetria OpenVINO     : {pol.fijas['telemetria']}")

    pruebas = [
        ("https://api.frankfurter.dev/v1/latest?base=USD&symbols=MXN", "consultar_tipo_cambio"),
        ("http://ejemplo-sin-cifrar.local/dato", "prueba_http"),
    ]
    bloqs = []
    print("\nPRUEBA DE BLOQUEO SALIENTE:")
    for url, tool in pruebas:
        try:
            red.solicitar(url, tool, pol, detalle="revision_red")
            bloqs.append((url, "PERMITIDA (INESPERADO)"))
        except red.RedBloqueada as e:
            print(f"  [BLOQUEADA] {e}")
            bloqs.append((url, str(e)))

    lines = [
        f"# Revisión de Red · {datetime.now():%Y-%m-%d %H:%M}",
        "",
        "## Exposición entrante (`netstat -ano`)",
        "- Puertos 8000 / 8501 activos: " + (", ".join(f"{p} ({d})" for p, d in puertos) if puertos else "Ninguno (0 puertos expuestos; modelo en proceso)"),
        "",
        "## Política saliente",
        f"- `red_por_defecto`: `{pol.fijas['red_por_defecto']}`",
        f"- `destinos_red_permitidos`: `{pol.ajustables['destinos_red_permitidos']}`",
        f"- `telemetria`: `{pol.fijas['telemetria']}` (`OPENVINO_TELEMETRY_OPTOUT=1`)",
        "",
        "## Pruebas de guardia saliente",
        "| URL probada | Resultado |",
        "|---|---|",
    ] + [f"| `{u}` | {r} |" for u, r in bloqs]

    REPORTE.parent.mkdir(parents=True, exist_ok=True)
    REPORTE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nGuardado en {REPORTE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
