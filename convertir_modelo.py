"""Convierte Qwen3-0.6B a formato OpenVINO IR INT4 (--sym) e inspecciona XML/BIN antes y después."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

os.environ["OPENVINO_TELEMETRY_OPTOUT"] = "1"

import openvino as ov
import psutil

from agente.motor import resolver_modelos_dir

RAIZ = Path(__file__).resolve().parent
REPORTE = RAIZ / "01_Design" / "conversion_ir.md"
GB = 1024 ** 3


def tamano_carpeta_mb(carpeta: Path) -> float:
    return sum(p.stat().st_size for p in carpeta.rglob("*") if p.is_file() and ".cache" not in p.parts) / (1024 ** 2)


def inspeccionar_ir(carpeta: Path) -> dict:
    core = ov.Core()
    xml = carpeta / "openvino_model.xml"
    bin_f = carpeta / "openvino_model.bin"
    model = core.read_model(str(xml))
    ops = model.get_ops()
    tipos = Counter(op.get_type_name() for op in ops)
    pesos = Counter(str(op.get_element_type()) for op in ops if op.get_type_name() == "Constant")
    return {
        "nombre": carpeta.name,
        "xml_mb": round(xml.stat().st_size / (1024 ** 2), 2),
        "bin_mb": round(bin_f.stat().st_size / (1024 ** 2), 2),
        "total_mb": round(tamano_carpeta_mb(carpeta), 1),
        "capas": len(ops),
        "top_ops": tipos.most_common(5),
        "precision_const": dict(pesos),
    }


def main() -> int:
    modelos = resolver_modelos_dir()
    origen = modelos / "originales" / "Qwen3-0.6B"
    destino = modelos / "qwen3-0.6b-int4-facturatess"
    if not origen.exists():
        print(f"[FALLA] No existe {origen}. Descarga primero Qwen/Qwen3-0.6B.")
        return 1

    cmd = [
        str(Path(sys.executable).parent / "optimum-cli.exe"),
        "export",
        "openvino",
        "-m",
        str(origen),
        "--task",
        "text-generation-with-past",
        "--weight-format",
        "int4",
        "--sym",
        "--ratio",
        "1.0",
        "--group-size",
        "128",
        str(destino),
    ]
    print("\n=== Conversión a OpenVINO IR INT4 con optimum-cli / NNCF ===")
    print("Comando:", " ".join(cmd), "\n")
    t0 = time.perf_counter()
    res = subprocess.run(cmd, check=False)
    dur = time.perf_counter() - t0
    if res.returncode != 0:
        print("[FALLA] optimum-cli devolvió código", res.returncode)
        return res.returncode

    info_fp16 = inspeccionar_ir(modelos / "qwen3-0.6b-fp16") if (modelos / "qwen3-0.6b-fp16" / "openvino_model.xml").exists() else None
    info_int4 = inspeccionar_ir(destino)
    orig_mb = tamano_carpeta_mb(origen)

    lineas = [
        "# Conversión y Formato OpenVINO IR (optimum-cli + NNCF)",
        "",
        "```powershell",
        " ".join(cmd),
        "```",
        "",
        f"- **Duración de conversión en CPU:** {dur:.1f} s",
        f"- **Tamaño original HF (`Qwen/Qwen3-0.6B`):** {orig_mb:.1f} MB ({orig_mb/1024:.2f} GB)",
        f"- **Tamaño convertido INT4 (`{destino.name}`):** {info_int4['total_mb']:.1f} MB ({info_int4['total_mb']/1024:.2f} GB)",
        f"- **Reducción de tamaño:** {(1 - info_int4['total_mb'] / orig_mb) * 100:.1f}%",
        "",
        "## Comparación de archivos IR (XML vs BIN)",
        "| Modelo | openvino_model.xml | openvino_model.bin | Total carpeta | Capas | Tipos de constantes |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for info in [x for x in (info_fp16, info_int4) if x]:
        lineas.append(
            f"| {info['nombre']} | {info['xml_mb']} MB | {info['bin_mb']} MB | {info['total_mb']} MB | {info['capas']} | {info['precision_const']} |"
        )

    REPORTE.parent.mkdir(parents=True, exist_ok=True)
    REPORTE.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lineas))
    return 0


if __name__ == "__main__":
    sys.exit(main())
