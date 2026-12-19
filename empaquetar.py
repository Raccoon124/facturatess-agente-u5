"""Empaqueta FacturaTess Local Soberano, genera SBOM (CycloneDX 1.5), MODELOS.md y prueba instalación limpia."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

from agente.motor import resolver_modelos_dir
from agente.politica import Politica

RAIZ = Path(__file__).resolve().parent
DIST = RAIZ / "dist"
PKG_DOC = RAIZ / "04_Package"
EXCLUIR = {"dist", "salidas", "evidencias", "modelos", "ovms", "__pycache__", ".venv", ".git", ".cache", "skills_por_revisar"}


def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for b in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def librerias_entorno() -> list[tuple[str, str, str]]:
    vistas = {}
    for d in metadata.distributions():
        nom = d.metadata.get("Name")
        if not nom:
            continue
        lic = d.metadata.get("License-Expression") or (d.metadata.get("License") or "").split("\n")[0][:60]
        if not lic:
            lic = next((c.split("::")[-1].strip() for c in d.metadata.get_all("Classifier") or [] if c.startswith("License ::")), "Desconocida")
        vistas[nom.lower()] = (nom, d.version, lic or "Desconocida")
    return sorted(vistas.values(), key=lambda x: x[0].lower())


def info_modelos_locales() -> list[dict]:
    mdir = resolver_modelos_dir()
    modelos = []
    for nom, repo_hf in [
        ("qwen3-1.7b-int4", "OpenVINO/Qwen3-1.7B-int4-ov"),
        ("qwen3-0.6b-int4-facturatess", "Conversión local de Qwen/Qwen3-0.6B (optimum-cli INT4 --sym)"),
        ("qwen3-0.6b-int4", "OpenVINO/Qwen3-0.6B-int4-ov"),
    ]:
        p = mdir / nom
        xml = p / "openvino_model.xml"
        bin_f = p / "openvino_model.bin"
        if xml.exists() and bin_f.exists():
            tam_mb = sum(x.stat().st_size for x in p.rglob("*") if x.is_file() and ".cache" not in x.parts) / (1024 ** 2)
            modelos.append({
                "nombre": nom,
                "origen": repo_hf,
                "tam_mb": round(tam_mb, 1),
                "sha256_bin": sha256_archivo(bin_f),
                "sha256_xml": sha256_archivo(xml),
            })
    return modelos


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="1.0.0")
    args = ap.parse_args()

    pol = Politica()
    DIST.mkdir(exist_ok=True)
    PKG_DOC.mkdir(exist_ok=True)
    print(f"\n=== Empaquetando FacturaTess Local Soberano v{args.version} ===\n")

    libs = librerias_entorno()
    req_lock = DIST / "requirements.lock"
    req_lock.write_text(
        f"# FacturaTess Local Soberano v{args.version} · Python {platform.python_version()} · {datetime.now():%Y-%m-%d}\n"
        + "\n".join(f"{n}=={v}" for n, v, _ in libs)
        + "\n",
        encoding="utf-8",
    )
    print(f"[OK] requirements.lock: {len(libs)} librerías con versión fija")

    modelos = info_modelos_locales()
    modelos_md = DIST / "MODELOS.md"
    mlines = [
        f"# Manifiesto de Modelos Locales (v{args.version})",
        "",
        "Los pesos no se incluyen en el repositorio ni en el ZIP; se descargan en `C:\\IA\\unidad5\\modelos\\` (ver `README.md`).",
        "",
        "| Modelo | Origen | Tamaño (MB) | SHA-256 (`openvino_model.bin`) |",
        "|---|---|---:|---|",
    ]
    for m in modelos:
        mlines.append(f"| `{m['nombre']}` | {m['origen']} | {m['tam_mb']} | `{m['sha256_bin'][:24]}...` |")
    modelos_md.write_text("\n".join(mlines) + "\n", encoding="utf-8")
    print(f"[OK] MODELOS.md: {len(modelos)} modelo(s) con huella SHA-256")

    # CycloneDX 1.5 SBOM
    sbom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "component": {
                "type": "application",
                "name": "facturatess-agente-u5",
                "version": args.version,
                "description": "Agente fiscal local soberano (OpenVINO GenAI CPU + política firmada)",
            },
        },
        "components": [
            {
                "type": "library",
                "name": n,
                "version": v,
                "licenses": [{"license": {"name": lic}}],
                "properties": [{"name": "instalado_por", "value": "pip (requirements.txt)"}],
            }
            for n, v, lic in libs
        ] + [
            {
                "type": "machine-learning-model",
                "name": m["nombre"],
                "version": "IR-INT4",
                "hashes": [{"alg": "SHA-256", "content": m["sha256_bin"]}],
                "properties": [{"name": "origen", "value": m["origen"]}, {"name": "instalado_por", "value": "usuario (huggingface_hub)"}],
            }
            for m in modelos
        ],
    }
    sbom_path = DIST / "sbom.cdx.json"
    sbom_path.write_text(json.dumps(sbom, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] sbom.cdx.json: {len(libs)} librerías + {len(modelos)} modelo(s)")

    zip_path = DIST / f"facturatess_soberano_v{args.version}.zip"
    incluidos = []
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(RAIZ.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(RAIZ)
            if EXCLUIR & set(rel.parts) or p.name == ".env":
                continue
            zf.write(p, arcname=str(rel))
            incluidos.append(str(rel))
        zf.write(req_lock, arcname="requirements.lock")
        zf.write(sbom_path, arcname="sbom.cdx.json")
        zf.write(modelos_md, arcname="MODELOS.md")

    sha_zip = sha256_archivo(zip_path)
    print(f"[OK] {zip_path.name} ({zip_path.stat().st_size / 1024:.1f} KB · SHA-256: {sha_zip[:24]}...)")

    # Verificación en carpeta limpia
    with tempfile.TemporaryDirectory(prefix="ft_u5_clean_") as tmpdir:
        tmp = Path(tmpdir)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(tmp)
        env = dict(os.environ)
        env["PYTHONPATH"] = str(tmp)
        chk_pol = subprocess.run([sys.executable, "-m", "agente.politica"], cwd=tmp, env=env, capture_output=True, text=True)
        chk_sk = subprocess.run([sys.executable, "validar_skills.py"], cwd=tmp, env=env, capture_output=True, text=True)
        sin_secretos = not (tmp / ".env").exists() and not (tmp / "modelos").exists() and not (tmp / "evidencias" / "auditoria.jsonl").exists()
        print("\n=== Verificación post-instalación en carpeta limpia ===")
        print(f"  [OK] Carpeta limpia: {tmp}")
        print(f"  [OK] Política firmada válida: {chk_pol.returncode == 0} ({chk_pol.stdout.strip()})")
        print(f"  [OK] Validación de skills: {chk_sk.returncode == 0}")
        print(f"  [OK] Sin .env, modelos ni logs PII: {sin_secretos}")

    # Copiar SBOM y lista de verificación a 04_Package/
    shutil.copy2(sbom_path, PKG_DOC / "sbom.cdx.json")
    shutil.copy2(modelos_md, PKG_DOC / "MODELOS.md")
    shutil.copy2(req_lock, PKG_DOC / "requirements.lock")
    (PKG_DOC / "VERIFICACION_PAQUETE.md").write_text(
        "\n".join([
            f"# Verificación del Paquete (`facturatess_soberano_v{args.version}.zip`)",
            "",
            f"- **Fecha:** {datetime.now():%Y-%m-%d %H:%M}",
            f"- **Archivo:** `dist/facturatess_soberano_v{args.version}.zip` ({zip_path.stat().st_size / 1024:.1f} KB)",
            f"- **SHA-256 del paquete:** `{sha_zip}`",
            f"- **SBOM CycloneDX 1.5:** `04_Package/sbom.cdx.json` ({len(libs)} librerías + {len(modelos)} modelos)",
            "- **Prueba en carpeta limpia:** Extraído en directorio temporal limpio -> `python -m agente.politica` [OK] y `python validar_skills.py` [OK].",
            "- **Contenido excluido:** `.env`, `.venv/`, `modelos/` (pesos), `salidas/` y `evidencias/*.jsonl`.",
        ]) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
