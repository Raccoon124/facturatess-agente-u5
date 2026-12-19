"""Valida skills aprobadas y rechazadas contra la política firmada."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

from agente import skills
from agente.politica import Politica, PoliticaInvalida

RAIZ = Path(__file__).resolve().parent
REPORTE = RAIZ / "03_Evaluation_and_Risk_Assessment" / "validacion_skills.md"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--elegir", metavar="PETICION", help="Prueba qué skill elige TF-IDF.")
    args = ap.parse_args()

    try:
        pol = Politica()
    except PoliticaInvalida as e:
        print(f"[FALLA] {e}")
        return 1

    if args.elegir:
        bib = skills.Biblioteca(pol)
        sk, info = bib.elegir(args.elegir)
        print(f"\nPetición: {args.elegir}")
        print(f"  1) categoría: {info['categoria']} (similitud {info['puntaje_categoria']})")
        print(f"  2) skill    : {info['skill']} (similitud {info['puntaje_skill']})")
        print(f"  => {'usa ' + sk.nombre if sk else 'ninguna skill'}\n")
        return 0

    lineas = [f"# Validación de Skills · {datetime.now():%Y-%m-%d %H:%M}", "", "| Carpeta | Skill | Resultado | Detalles |", "|---|---|---|---|"]
    print("\n=== Auditoría de Skills (FacturaTess Local) ===")
    for carpeta in (skills.CARPETA, skills.PENDIENTES):
        print(f"\n{carpeta.name}\\")
        for archivo, meta, errs in skills.revisar(pol, carpeta):
            nom = meta.get("name") or archivo.parent.name
            if errs:
                print(f"  [RECHAZADA] {nom}: " + " | ".join(errs))
                lineas.append(f"| {carpeta.name} | {nom} | RECHAZADA | {'; '.join(errs)} |")
            else:
                print(f"  [APROBADA]  {nom} (v{meta.get('version')} · owner={meta.get('owner')})")
                lineas.append(f"| {carpeta.name} | {nom} | APROBADA | v{meta.get('version')} · owner={meta.get('owner')} |")

    REPORTE.parent.mkdir(parents=True, exist_ok=True)
    REPORTE.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"\nGuardado en {REPORTE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
