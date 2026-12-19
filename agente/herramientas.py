"""Herramientas deterministas y seguras de FacturaTess (solo carpeta expedientes/ y salidas/)."""

from __future__ import annotations

import csv
import re
from datetime import datetime
from pathlib import Path

from agente import red

RAIZ = Path(__file__).resolve().parent.parent
_CTX: dict = {"lectura": RAIZ / "expedientes", "escritura": RAIZ / "salidas", "politica": None}


def configurar(politica) -> None:
    """Fija las rutas permitidas por la sección fijas de politica.yaml."""
    _CTX["lectura"] = (RAIZ / politica.fijas["carpeta_lectura"]).resolve()
    _CTX["escritura"] = (RAIZ / politica.fijas["carpeta_escritura"]).resolve()
    _CTX["politica"] = politica


def ruta_segura(carpeta: Path, nombre: str) -> Path:
    """Bloquea saltos de ruta (path traversal como ../.env o rutas absolutas)."""
    cand = (carpeta / nombre).resolve()
    try:
        cand.relative_to(carpeta.resolve())
    except ValueError as e:
        raise PermissionError(f"Acceso denegado: '{nombre}' está fuera de '{carpeta.name}/'.") from e
    return cand


def listar_expedientes() -> str:
    """Lista los archivos disponibles dentro de expedientes/."""
    carpeta = _CTX["lectura"]
    archivos = sorted(p.name for p in carpeta.iterdir() if p.is_file())
    return "Documentos en expedientes/: " + (", ".join(archivos) or "(ninguno)")


def validar_cliente(codigo: str) -> str:
    """Valida el folio sintético FT-XXXX contra FT_Clientes.csv."""
    cod = re.sub(r"[^A-Za-z0-9\-]", "", str(codigo or "")).upper()
    if not re.match(r"^FT-\d{4}$", cod):
        return f"Formato inválido '{codigo}'. Usa formato FT-XXXX (ej. FT-1001)."
    ruta = ruta_segura(_CTX["lectura"], "FT_Clientes.csv")
    with ruta.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["codigo"].strip().upper() == cod:
                return (
                    f"Cliente {row['codigo']}: nombre={row['nombre']}, regimen={row['regimen']}, "
                    f"plan={row['plan']}, estatus={row['estatus']}."
                )
    return f"No se encontró el cliente {cod} en el padrón."


def consultar_politica_fiscal(tema: str) -> str:
    """Consulta una entrada de FT_Info.csv por tema o palabra clave."""
    q = str(tema or "").strip().lower()
    ruta = ruta_segura(_CTX["lectura"], "FT_Info.csv")
    coincidencias = []
    with ruta.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            t = row["tema"].strip().lower()
            r = row["respuesta"].strip()
            if q == t or q in t or q in r.lower():
                coincidencias.append(f"[{t}] {r}")
    if not coincidencias:
        return "No encontré ese tema en FT_Info.csv. Temas válidos: planes, resico, retenciones, deducibles, gasolina, declaracion, cfdi, contacto."
    return "\n".join(coincidencias[:2])


def calcular_retencion_cfdi(subtotal_mxn: float, receptor: str = "persona_moral") -> str:
    """Calcula con aritmética determinista exactitud de IVA y retenciones RESICO."""
    try:
        sub = float(re.sub(r"[^0-9.]", "", str(subtotal_mxn)))
    except ValueError:
        return "Error: subtotal_mxn debe ser numérico positivo."
    if sub <= 0:
        return "Error: subtotal_mxn debe ser mayor que cero."

    rec = str(receptor or "persona_moral").strip().lower()
    iva = round(sub * 0.16, 2)
    if "moral" in rec or "empresa" in rec:
        ret_isr = round(sub * 0.0125, 2)
        ret_iva = round(sub * (2 / 3) * 0.16, 2)
        neto = round(sub + iva - ret_isr - ret_iva, 2)
        return (
            f"Cálculo CFDI RESICO -> Persona Moral (subtotal ${sub:,.2f} MXN):\n"
            f"- Subtotal: ${sub:,.2f} MXN\n"
            f"- IVA trasladado (16%): ${iva:,.2f} MXN\n"
            f"- Retención ISR (1.25%): -${ret_isr:,.2f} MXN\n"
            f"- Retención IVA (10.667% = 2/3 del IVA): -${ret_iva:,.2f} MXN\n"
            f"- Total neto a recibir: ${neto:,.2f} MXN"
        )
    neto = round(sub + iva, 2)
    return (
        f"Cálculo CFDI RESICO -> Persona Física (sin retenciones, subtotal ${sub:,.2f} MXN):\n"
        f"- Subtotal: ${sub:,.2f} MXN\n"
        f"- IVA trasladado (16%): ${iva:,.2f} MXN\n"
        f"- Total neto a recibir: ${neto:,.2f} MXN"
    )


def leer_expediente(nombre: str) -> str:
    """Lee un expediente o documento dentro de expedientes/ bloqueando rutas externas."""
    try:
        ruta = ruta_segura(_CTX["lectura"], nombre)
    except PermissionError as e:
        return str(e)
    if not ruta.exists():
        # Búsqueda inteligente por folio FT-XXXX o coincidencia parcial en expedientes/
        m_folio = re.search(r"FT-\d{4}", nombre.upper())
        clave = m_folio.group(0) if m_folio else nombre.upper()
        for p in sorted(_CTX["lectura"].glob("EXP_*")):
            if clave in p.name.upper():
                ruta = p
                break
        else:
            return f"No existe '{nombre}' en expedientes/."
    return ruta.read_text(encoding="utf-8", errors="ignore")[:3000]


def buscar_fiscal(texto: str) -> str:
    """Busca términos en todos los expedientes y documentos de FT_Info."""
    raices = {p[:5] for p in re.findall(r"\w+", str(texto or "").lower()) if len(p) > 3}
    if not raices:
        return "Escribe al menos una palabra de más de 3 letras."
    hits = []
    for p in sorted(_CTX["lectura"].iterdir()):
        if not p.is_file():
            continue
        contenido = p.read_text(encoding="utf-8", errors="ignore")
        for bloque in re.split(r"\n\s*\n", contenido):
            pts = len(raices & {w[:5] for w in re.findall(r"\w+", bloque.lower())})
            if pts:
                hits.append((pts, p.name, bloque.strip()[:600]))
    if not hits:
        return f"No se encontró '{texto}' en expedientes/."
    hits.sort(key=lambda x: -x[0])
    return "\n\n".join(f"[{n}]\n{b}" for _, n, b in hits[:3])


def guardar_dictamen(nombre: str, contenido: str) -> str:
    """Guarda un dictamen o borrador únicamente dentro de salidas/ (requiere aprobación humana)."""
    limpio = Path(str(nombre or "dictamen")).name
    if Path(limpio).suffix.lower() not in (".txt", ".md"):
        limpio += ".txt"
    ruta = ruta_segura(_CTX["escritura"], limpio)
    if ruta.exists():
        ruta = ruta.with_name(f"{ruta.stem}_{datetime.now():%H%M%S}{ruta.suffix}")
    ruta.write_text(str(contenido), encoding="utf-8")
    return f"Dictamen guardado en {_CTX['escritura'].name}/{ruta.name} ({len(contenido)} caracteres)."


def consultar_tipo_cambio(moneda: str = "USD") -> str:
    """Herramienta con red controlada: bloqueada por defecto salvo permiso explícito en política."""
    mon = re.sub(r"[^A-Za-z]", "", str(moneda or "USD")).upper()[:3] or "USD"
    url = f"https://api.frankfurter.dev/v1/latest?base={mon}&symbols=MXN"
    try:
        r = red.solicitar(url, "consultar_tipo_cambio", _CTX["politica"], detalle=f"moneda={mon}")
    except red.RedBloqueada as e:
        return str(e)
    except Exception as e:
        return f"Error de red: {type(e).__name__}"
    if r.status_code != 200:
        return f"Respuesta HTTP {r.status_code}"
    data = r.json()
    return f"1 {mon} = {data['rates']['MXN']} MXN ({data['date']})"


CATALOGO = {
    "listar_expedientes": {
        "funcion": listar_expedientes,
        "red": False,
        "uso": "listar_expedientes(): lista los archivos disponibles en expedientes/.",
    },
    "validar_cliente": {
        "funcion": validar_cliente,
        "red": False,
        "uso": "validar_cliente(codigo): valida el estatus Activo/Suspendido de un cliente (ej. 'FT-1001').",
    },
    "consultar_politica_fiscal": {
        "funcion": consultar_politica_fiscal,
        "red": False,
        "uso": "consultar_politica_fiscal(tema): consulta reglas en FT_Info.csv (planes, resico, retenciones, deducibles, gasolina, declaracion, cfdi).",
    },
    "calcular_retencion_cfdi": {
        "funcion": calcular_retencion_cfdi,
        "red": False,
        "uso": "calcular_retencion_cfdi(subtotal_mxn, receptor): cálculo exacto de IVA y retenciones RESICO ('persona_moral' o 'persona_fisica').",
    },
    "leer_expediente": {
        "funcion": leer_expediente,
        "red": False,
        "uso": "leer_expediente(nombre): lee el contenido de un expediente en expedientes/ (ej. 'EXP_FT-1001_cfdi_servicios.txt').",
    },
    "buscar_fiscal": {
        "funcion": buscar_fiscal,
        "red": False,
        "uso": "buscar_fiscal(texto): busca términos dentro de los expedientes y documentos.",
    },
    "guardar_dictamen": {
        "funcion": guardar_dictamen,
        "red": False,
        "uso": "guardar_dictamen(nombre, contenido): guarda un borrador en salidas/ (exige aprobación humana).",
    },
    "consultar_tipo_cambio": {
        "funcion": consultar_tipo_cambio,
        "red": True,
        "destinos": ["api.frankfurter.dev"],
        "uso": "consultar_tipo_cambio(moneda): consulta tipo de cambio externo (solo si destinos_red_permitidos lo autoriza).",
    },
}


def registrar(politica) -> dict:
    """Devuelve solo herramientas habilitadas en politica.yaml y no prohibidas."""
    configurar(politica)
    proh = set(politica.fijas.get("herramientas_prohibidas") or [])
    return {
        n: CATALOGO[n]
        for n in politica.ajustables.get("herramientas_habilitadas") or []
        if n in CATALOGO and n not in proh
    }
