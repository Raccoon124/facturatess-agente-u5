"""Guardia único de salida a red (negar por defecto, HTTPS obligatorio, bitácora JSONL)."""

from __future__ import annotations

from urllib.parse import urlparse

import requests

from agente import auditoria


class RedBloqueada(Exception):
    """Se lanza cuando una herramienta intenta conectarse fuera de la lista permitida."""


def solicitar(url: str, herramienta: str, politica, detalle: str = "", timeout: int = 10) -> requests.Response:
    """Única puerta de salida HTTP autorizada por el agente."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()

    if parsed.scheme != "https":
        auditoria.registrar("red", "bloqueada", herramienta=herramienta, red=host, detalle="requiere HTTPS")
        raise RedBloqueada(f"Conexión bloqueada: {url} no usa HTTPS.")

    permitidos = {str(h).lower() for h in politica.ajustables.get("destinos_red_permitidos") or []}
    if politica.fijas.get("red_por_defecto") == "negar" and host not in permitidos:
        auditoria.registrar(
            "red",
            "bloqueada",
            herramienta=herramienta,
            red=host,
            detalle="host fuera de destinos_red_permitidos",
        )
        raise RedBloqueada(
            f"Conexión bloqueada por política soberana: '{host}' no está en destinos_red_permitidos."
        )

    auditoria.registrar("red", "permitida", herramienta=herramienta, red=host, detalle=detalle)
    return requests.get(url, timeout=timeout)
