"""Perfila el hardware real de la máquina, dispositivos OpenVINO y ajuste de memoria."""

from __future__ import annotations

import os
import platform
import subprocess
from datetime import datetime
from pathlib import Path

import psutil

os.environ["OPENVINO_TELEMETRY_OPTOUT"] = "1"

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "01_Design" / "perfil_equipo.md"
GB = 1024 ** 3


def detectar_gpu_npu() -> tuple[list[str], str]:
    """Consulta WMI/PnP en Windows para identificar GPU real y si existe NPU Intel AI Boost."""
    ps = (
        "$gpus = (Get-CimInstance Win32_VideoController | Where-Object { $_.Name -notmatch 'Basic|Remote|Parsec' } | ForEach-Object { $_.Name }); "
        "$npu = (Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.FriendlyName -match 'AI Boost|Intel.*NPU|Neural' } | ForEach-Object { $_.FriendlyName }); "
        "Write-Output ('GPUS=' + ($gpus -join ' | ')); "
        "Write-Output ('NPU=' + ($npu -join ' | '))"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    gpus, npu = [], "No detectada (equipo Intel i5-14600K sin NPU dedicada)"
    for line in res.stdout.splitlines():
        if line.startswith("GPUS=") and line[5:].strip():
            gpus = [g.strip() for g in line[5:].split("|") if g.strip()]
        elif line.startswith("NPU=") and line[4:].strip():
            npu = line[4:].strip()
    return gpus, npu


def cpu_nombre() -> str:
    res = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor | Select-Object -First 1).Name"],
        capture_output=True,
        text=True,
    )
    return res.stdout.strip() or platform.processor()


def estimar_memoria_gb(param_b: float, bits: int) -> float:
    """Fórmula de la Unidad 5: M = P * (Q / 8) * 1.2 GB."""
    return round(param_b * (bits / 8.0) * 1.2, 2)


def main() -> None:
    import openvino as ov

    core = ov.Core()
    ov_devices = [(d, core.get_property(d, "FULL_DEVICE_NAME")) for d in core.available_devices]
    ram = psutil.virtual_memory()
    ram_total_gb = ram.total / GB
    ram_disp_gb = ram.available / GB
    presupuesto_75 = ram_total_gb * 0.75
    disco = psutil.disk_usage(str(RAIZ.anchor or "C:\\"))
    gpus, npu = detectar_gpu_npu()
    cpu = cpu_nombre()

    modelos = [
        ("Qwen3-0.6B", 0.6, 16, "FP16"),
        ("Qwen3-0.6B", 0.6, 8, "INT8"),
        ("Qwen3-0.6B", 0.6, 4, "INT4"),
        ("Qwen3-1.7B", 1.7, 16, "FP16"),
        ("Qwen3-1.7B", 1.7, 4, "INT4"),
        ("Qwen3-8B", 8.2, 4, "INT4"),
    ]

    lineas = [
        f"# Perfil de Máquina y Ajuste al Hardware · {datetime.now():%Y-%m-%d %H:%M}",
        "",
        "## Hardware medido",
        f"- **Sistema operativo:** {platform.system()} {platform.release()} (build {platform.version()})",
        f"- **Python:** {platform.python_version()} · **OpenVINO:** {ov.__version__}",
        f"- **CPU:** {cpu} ({psutil.cpu_count(logical=False)} núcleos físicos / {psutil.cpu_count(logical=True)} hilos)",
        f"- **RAM total:** {ram_total_gb:.2f} GB (libre actual: {ram_disp_gb:.2f} GB · presupuesto máximo 75%: **{presupuesto_75:.2f} GB**)",
        f"- **GPU del equipo:** {', '.join(gpus) if gpus else 'No detectada'} *(OpenVINO usa dispositivos compatibles Intel/CPU)*",
        f"- **NPU:** {npu}",
        f"- **Disco ({RAIZ.anchor}):** {disco.free / GB:.2f} GB libres de {disco.total / GB:.2f} GB",
        "",
        "## Dispositivos que ve el Runtime de OpenVINO",
    ]
    for d, full in ov_devices:
        lineas.append(f"- `{d}`: {full}")

    lineas += [
        "",
        "## Cálculo de memoria (`M = P × (Q ÷ 8) × 1.2 GB`)",
        "| Modelo | Parámetros (B) | Precisión | Memoria estimada (GB) | ¿Cabe en presupuesto (23.8 GB)? |",
        "|---|---:|---|---:|---|",
    ]
    for nom, p, bits, prec in modelos:
        m = estimar_memoria_gb(p, bits)
        cabe = "Cabe con holgura" if m <= presupuesto_75 * 0.4 else ("Cabe" if m <= presupuesto_75 else "No cabe")
        lineas.append(f"| {nom} | {p}B | {prec} | {m:.2f} GB | {cabe} |")

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))
    print(f"\nGuardado en: {SALIDA}")


if __name__ == "__main__":
    main()
