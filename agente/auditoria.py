"""Bitácora estructurada en JSONL sin datos personales ni prompts en texto plano."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO = RAIZ / "evidencias" / "auditoria.jsonl"


def registrar(
    tipo: str,
    accion: str,
    herramienta: str = "",
    detalle: str = "",
    red: str = "",
    duracion_s: float | None = None,
) -> None:
    """Agrega un evento estructurado de auditoría en evidencias/auditoria.jsonl."""
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    evento = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "tipo": tipo,
        "accion": accion,
    }
    if herramienta:
        evento["herramienta"] = herramienta
    if detalle:
        evento["detalle"] = detalle[:220]
    if red:
        evento["red"] = red
    if duracion_s is not None:
        evento["duracion_s"] = round(duracion_s, 3)
    with ARCHIVO.open("a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n")


def leer_eventos() -> list[dict]:
    """Lee todos los eventos registrados en evidencias/auditoria.jsonl."""
    if not ARCHIVO.exists():
        return []
    eventos = []
    for linea in ARCHIVO.read_text(encoding="utf-8").splitlines():
        if linea.strip():
            eventos.append(json.loads(linea))
    return eventos
