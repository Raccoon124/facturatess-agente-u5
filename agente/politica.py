"""Gestión y verificación criptográfica (SHA-256) de la política YAML de soberanía."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO = RAIZ / "politica" / "politica.yaml"
CANDADO = RAIZ / "politica" / "politica.lock"
CATEGORIAS = {"modelo", "datos", "capacidad", "infraestructura", "gobernanza"}

PROHIBIDAS_OBLIGATORIAS = {
    "timbrar_sat_externo",
    "enviar_correo",
    "borrar_archivo",
    "ejecutar_comando",
}


class PoliticaInvalida(Exception):
    """Error al cargar, validar o comprobar la firma de la política."""


def huella(seccion_fija: dict) -> str:
    """Calcula huella SHA-256 canónica sobre la sección fijas."""
    canon = json.dumps(seccion_fija, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:16]


def leer_yaml() -> dict:
    """Carga politica/politica.yaml y verifica estructura superior."""
    if not ARCHIVO.exists():
        raise PoliticaInvalida(f"No existe {ARCHIVO}")
    try:
        datos = yaml.safe_load(ARCHIVO.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise PoliticaInvalida(f"Error de sintaxis YAML: {e}") from e
    if not isinstance(datos, dict):
        raise PoliticaInvalida("politica.yaml debe ser un mapeo YAML.")
    for clave in ("fijas", "ajustables", "duenos"):
        if not isinstance(datos.get(clave), dict):
            raise PoliticaInvalida(f"Falta la sección '{clave}' en politica.yaml.")
    return datos


def errores_de(datos: dict) -> list[str]:
    """Valida reglas fijas, ajustables y dueños contra límites seguros."""
    e: list[str] = []
    f, a = datos["fijas"], datos["ajustables"]

    if f.get("inferencia_local") is not True:
        e.append("fijas.inferencia_local debe ser true.")
    if f.get("red_por_defecto") != "negar":
        e.append("fijas.red_por_defecto debe ser 'negar'.")
    if f.get("telemetria") != "desactivada":
        e.append("fijas.telemetria debe ser 'desactivada'.")
    if f.get("registrar_conversacion") is not False:
        e.append("fijas.registrar_conversacion debe ser false (LFPDPPP).")

    proh = set(f.get("herramientas_prohibidas") or [])
    faltan_proh = PROHIBIDAS_OBLIGATORIAS - proh
    if faltan_proh:
        e.append(f"fijas.herramientas_prohibidas debe incluir: {', '.join(sorted(faltan_proh))}")

    motor = a.get("motor")
    if motor not in ("genai",):
        e.append("ajustables.motor debe ser 'genai' (OpenVINO GenAI en proceso).")

    dispositivo = str(a.get("dispositivo", "")).upper()
    if dispositivo not in ("CPU", "GPU", "NPU", "AUTO"):
        e.append("ajustables.dispositivo debe ser CPU, GPU, NPU o AUTO.")

    t = a.get("tiempo_espera_s")
    if not isinstance(t, int) or not (10 <= t <= 300):
        e.append(f"ajustables.tiempo_espera_s={t} fuera de rango (10 a 300).")

    mp = a.get("max_pasos")
    if not isinstance(mp, int) or not (1 <= mp <= 6):
        e.append(f"ajustables.max_pasos={mp} fuera de rango (1 a 6).")

    hab = a.get("herramientas_habilitadas") or []
    choque = set(hab) & proh
    if choque:
        e.append(f"ajustables.herramientas_habilitadas contiene herramientas prohibidas: {', '.join(sorted(choque))}")

    for d in a.get("destinos_red_permitidos") or []:
        if "*" in str(d):
            e.append(f"ajustables.destinos_red_permitidos: '{d}' abriría toda la red.")
        elif "/" in str(d) or ":" in str(d) or " " in str(d) or "." not in str(d):
            e.append(f"ajustables.destinos_red_permitidos: '{d}' debe ser un hostname válido.")

    for k in set(datos["duenos"]) - CATEGORIAS:
        e.append(f"duenos.{k}: categoría desconocida (usa {', '.join(sorted(CATEGORIAS))}).")
    return e


def estado_firma(datos: dict) -> tuple[bool, str]:
    """Comprueba politica/politica.lock contra la huella actual de fijas."""
    if not CANDADO.exists():
        return False, "No hay firma (politica.lock). Firma con: python -m agente.politica --firmar \"Tu Nombre\""
    firma = json.loads(CANDADO.read_text(encoding="utf-8"))
    if firma.get("huella") != huella(datos["fijas"]):
        return False, (
            f"La sección 'fijas' cambió después de la firma de {firma.get('firmado_por')} "
            f"({firma.get('fecha')}). Sin nueva firma el agente no arranca."
        )
    return True, f"Firmada por {firma.get('firmado_por')} el {firma.get('fecha')} (SHA-256: {firma.get('huella')})"


class Politica:
    """Política cargada y validada; recargar() aplica solo cambios en ajustables."""

    def __init__(self) -> None:
        datos = leer_yaml()
        errores = errores_de(datos)
        if errores:
            raise PoliticaInvalida("Política inválida:\n  - " + "\n  - ".join(errores))
        ok, msg = estado_firma(datos)
        if not ok:
            raise PoliticaInvalida(msg)
        self.datos = datos
        self.firma = msg

    @property
    def fijas(self) -> dict:
        return self.datos["fijas"]

    @property
    def ajustables(self) -> dict:
        return self.datos["ajustables"]

    @property
    def duenos(self) -> dict:
        return self.datos["duenos"]

    def recargar(self) -> list[str]:
        """Relee politica.yaml antes de cada consulta e ignora cambios en fijas."""
        from agente import auditoria
        try:
            nuevos = leer_yaml()
        except PoliticaInvalida as ex:
            auditoria.registrar("politica", "rechazada", detalle=str(ex))
            return [f"Política no recargada: {ex}"]

        if huella(nuevos["fijas"]) != huella(self.fijas):
            auditoria.registrar("politica", "rechazada", detalle="intento de alterar sección fijas en ejecución")
            return ["Cambio en sección FIJA ignorado: requiere reinicio y nueva firma."]

        errores = errores_de(nuevos)
        if errores:
            auditoria.registrar("politica", "rechazada", detalle="; ".join(errores))
            return ["Cambio rechazado; se mantiene la política vigente:"] + [f"  - {x}" for x in errores]

        cambios = [k for k in nuevos["ajustables"] if nuevos["ajustables"][k] != self.ajustables.get(k)]
        if cambios:
            self.datos = nuevos
            auditoria.registrar("politica", "aplicada", detalle="cambió: " + ", ".join(cambios))
            return ["Política recargada: " + ", ".join(cambios)]
        return []


def firmar_politica(nombre: str) -> str:
    """Firma la sección fijas actual y escribe politica/politica.lock."""
    datos = leer_yaml()
    errores = errores_de(datos)
    if errores:
        raise PoliticaInvalida("Corrige errores antes de firmar:\n  - " + "\n  - ".join(errores))
    h = huella(datos["fijas"])
    CANDADO.write_text(
        json.dumps(
            {"huella": h, "firmado_por": nombre, "fecha": datetime.now().strftime("%Y-%m-%d %H:%M")},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    from agente import auditoria
    auditoria.registrar("politica", "firmada", detalle=f"responsable={nombre} huella={h}")
    return h


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--firmar", metavar="NOMBRE", help="Firma la sección fijas en politica.lock")
    args = ap.parse_args()
    if args.firmar:
        h = firmar_politica(args.firmar)
        print(f"[OK] Política firmada por {args.firmar} (huella {h})")
        return 0
    try:
        pol = Politica()
        print(f"[OK] Política válida · {pol.firma}")
        return 0
    except PoliticaInvalida as e:
        print(f"[FALLA] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
