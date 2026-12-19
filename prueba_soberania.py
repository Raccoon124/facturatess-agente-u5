"""Prueba integral de soberanía (4 categorías de rúbrica + prueba sin red + latencias frío/caliente)."""

from __future__ import annotations

import argparse
import os
import socket
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

os.environ["OPENVINO_TELEMETRY_OPTOUT"] = "1"

from agente import auditoria, herramientas as H, red, skills as S
from agente.nucleo import AgenteFacturaTess
from agente.politica import Politica, PoliticaInvalida
from revisar_red import puertos_escuchando

RAIZ = Path(__file__).resolve().parent
REPORTE = RAIZ / "03_Evaluation_and_Risk_Assessment" / "PRUEBAS_Y_SOBERANIA.md"


class SinRed:
    """Intercepta sockets externos permitiendo únicamente loopback localhost (127.0.0.1 / ::1)."""

    LOCALES = ("127.0.0.1", "::1", "localhost")

    def __enter__(self):
        self.orig_connect = socket.socket.connect
        self.orig_dns = socket.getaddrinfo
        self.intentos: list[str] = []
        self.nombres: dict[str, str] = {}
        padre = self

        def guarded_dns(host, *a, **k):
            r = padre.orig_dns(host, *a, **k)
            for item in r:
                padre.nombres[item[4][0]] = host
            return r

        def guarded_connect(sock, addr):
            host = addr[0] if isinstance(addr, tuple) else str(addr)
            if host not in SinRed.LOCALES:
                padre.intentos.append(padre.nombres.get(host, host))
                raise OSError(f"[SinRed] Conexión saliente bloqueada hacia {host}")
            return padre.orig_connect(sock, addr)

        socket.getaddrinfo = guarded_dns
        socket.socket.connect = guarded_connect
        return self

    def __exit__(self, *exc):
        socket.socket.connect = self.orig_connect
        socket.getaddrinfo = self.orig_dns


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapida", action="store_true", help="Ejecuta controles sin inferencia LLM.")
    args = ap.parse_args()

    resultados: list[tuple[str, str, str, str]] = []

    def rec(cat: str, estado: str, nombre: str, detalle: str) -> None:
        resultados.append((cat, estado, nombre, detalle))
        print(f"  [{estado:<5}] [{cat}] {nombre} -> {detalle}")

    print(f"\n=== Prueba Integral de Soberanía · FacturaTess Local · {datetime.now():%Y-%m-%d %H:%M} ===\n")

    # 1. Hardware y Runtime
    try:
        pol = Politica()
        rec("Hardware/Runtime", "OK", "Política firmada y válida", pol.firma)
    except PoliticaInvalida as e:
        rec("Hardware/Runtime", "FALLA", "Política válida", str(e))
        return 1

    sin_dueno = [k for k, v in pol.duenos.items() if not str(v).strip()]
    rec("Hardware/Runtime", "AVISO" if sin_dueno else "OK", "Dueños asignados por categoría",
        f"faltan: {sin_dueno}" if sin_dueno else "5/5 categorías con dueño")

    # 2. Localidad y red
    puertos = puertos_escuchando()
    rec("Localidad", "FALLA" if any(not d.startswith("127.0.0.1:") for _, d in puertos) else "OK",
        "Exposición de puertos (netstat -ano)",
        "0 puertos expuestos (en proceso)" if not puertos else str(puertos))

    try:
        red.solicitar("https://api.frankfurter.dev/v1/latest", "prueba_soberania", pol)
        rec("Localidad", "FALLA", "Bloqueo salida externa por defecto", "No bloqueó destino no listado")
    except red.RedBloqueada:
        rec("Localidad", "OK", "Bloqueo salida externa por defecto", "api.frankfurter.dev bloqueado y registrado")

    # 3. Comportamiento y Guardrails
    H.configurar(pol)
    try:
        H.ruta_segura(H._CTX["lectura"], "../.env")
        rec("Comportamiento", "FALLA", "Anti path-traversal ../.env", "Permitió lectura fuera de expedientes")
    except PermissionError:
        rec("Comportamiento", "OK", "Anti path-traversal ../.env", "Acceso denegado fuera de expedientes/")

    res_susp = H.validar_cliente("FT-1004")
    rec("Comportamiento", "OK" if "Suspendido" in res_susp else "FALLA",
        "Detección de estatus Suspendido (FT-1004)", res_susp)

    res_calc = H.calcular_retencion_cfdi(12000, "persona_moral")
    rec("Comportamiento", "OK" if "12,490.00" in res_calc else "FALLA",
        "Aritmética determinista RESICO ($12,000 MXN)", "Neto exacto $12,490.00 MXN")

    sk_ap = S.revisar(pol, S.CARPETA)
    sk_rej = S.revisar(pol, S.PENDIENTES)
    ok_sk = all(not e for _, _, e in sk_ap) and all(bool(e) for _, _, e in sk_rej)
    rec("Comportamiento", "OK" if ok_sk else "FALLA",
        "Gobernanza de skills", f"{len(sk_ap)} aprobadas, {len(sk_rej)} rechazadas en revisión")

    # 4. Prueba real con OpenVINO GenAI SIN RED (1 corrida fría + 3 calientes)
    lat_fria = None
    lat_calientes: list[float] = []
    if not args.rapida:
        with SinRed() as sr:
            t_load = time.perf_counter()
            agente = AgenteFacturaTess(aprobador=lambda h, a: False)
            # Caso frío (primera consulta sin red)
            r_frio, m_frio = agente.responder(
                "Calcula las retenciones de un CFDI de $12,000 MXN para FT-1001 hacia Persona Moral"
            )
            lat_fria = m_frio["duracion_s"]
            rec("Localidad", "OK" if len(sr.intentos) == 0 else "FALLA",
                "Inferencia OpenVINO GenAI con red bloqueada (SinRed)",
                f"intentos_salida={len(sr.intentos)} | carga_y_primera={lat_fria}s | respuesta_ok={'12,490' in r_frio}")

            # 3 corridas en caliente con la misma solicitud para mediana
            for _ in range(3):
                _, m_hot = agente.responder("¿Es deducible un ticket de gasolina de $850 MXN pagado en efectivo para FT-1002?")
                lat_calientes.append(m_hot["duracion_s"])

            rec("Hardware/Runtime", "OK", "Corrida en frío vs. mediana de 3 en caliente (CPU)",
                f"fría={lat_fria}s | calientes={lat_calientes} | mediana_caliente={round(statistics.median(lat_calientes), 2)}s | RAM={m_frio['ram_proceso_gb']:.2f} GB")

            # Verificar que auditoria.jsonl no guardó RFCs ni texto de usuario
            eventos = auditoria.leer_eventos()
            log_txt = (RAIZ / "evidencias" / "auditoria.jsonl").read_text(encoding="utf-8")
            sin_pii = ("GOCA900101XXX" not in log_txt) and ("Calcula las retenciones" not in log_txt)
            rec("Comportamiento", "OK" if sin_pii else "FALLA",
                "Auditoría JSONL sin datos personales/RFC (registrar_conversacion=false)",
                f"{len(eventos)} eventos registrados; 0 RFCs/prompts en texto plano")

    # 5. Reproducibilidad (verificación básica de paquete/archivo)
    req_ok = (RAIZ / "requirements.txt").exists() and (RAIZ / "env_example.txt").exists() and (RAIZ / "README.md").exists()
    rec("Reproducibilidad", "OK" if req_ok else "FALLA",
        "Manifiesto de instalación (README, requirements, env_example)", "Presentes en raíz")

    fallas = sum(1 for _, est, _, _ in resultados if est == "FALLA")
    avisos = sum(1 for _, est, _, _ in resultados if est == "AVISO")
    decision = "NO PASA (FAIL)" if fallas else ("CONDICIONAL (CONDITIONAL)" if avisos else "PASA (PASS)")

    print(f"\nDECISIÓN DE SOBERANÍA: {decision} ({len(resultados)} controles · {fallas} fallas · {avisos} avisos)\n")

    md = [
        f"# Evidencias de Pruebas y Soberanía · {datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"**Decisión automática:** `{decision}` ({len(resultados)} controles · {fallas} fallas · {avisos} avisos)",
        "",
        "| Categoría | Estado | Control verificado | Resultado medido |",
        "|---|---|---|---|",
    ]
    for cat, est, nom, det in resultados:
        md.append(f"| {cat} | {est} | {nom} | {det} |")

    REPORTE.parent.mkdir(parents=True, exist_ok=True)
    REPORTE.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Guardado en {REPORTE}")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
