# Revisión de Soberanía y Decisión de Liberación (`SOVEREIGNTY.md`)

**Proyecto:** FacturaTess Local Soberano (`facturatess-agente-u5`)  
**Responsable:** Alberto Sanchez · **Fecha:** 2026-12-18  
**Afirmación evaluada:** *Inferencia local en CPU (`OpenVINO GenAI` en proceso), operación sin red (`offline-capable`) en todas las tareas fiscales definidas y gobierno por política YAML firmada.*

---

## 1. Conteo de localidad (componentes en ejecución)
| Componente | Dónde corre | ¿Control local? | Datos que salen en runtime |
|---|---|---|---|
| `agente_soberano.py` + `nucleo.py` | En proceso Python (local) | Sí (código propio) | Ninguno |
| `MotorGenAI` (`Qwen3-1.7B-int4-ov`) | En proceso (`CPU i5-14600K`) | Sí (pesos locales) | Ninguno (`OPENVINO_TELEMETRY_OPTOUT=1`) |
| `politica.yaml` + `politica.lock` | En disco local (SHA-256) | Sí (firma del responsable) | Ninguno |
| `skills/` (3 skills aprobadas) | En proceso (TF-IDF local) | Sí (revisadas y aprobadas) | Ninguno |
| `herramientas.py` (7 herramientas locales) | En proceso (`expedientes/` / `salidas/`) | Sí (path-traversal bloqueado) | Ninguno |
| `auditoria.jsonl` (`registrar_conversacion=false`) | En disco local (`evidencias/`) | Sí (solo métricas y conteos) | Ninguno |
| `red.py` (`red_por_defecto: negar`) | En proceso (bloquea sockets) | Sí (allowlist `[]`) | Bloqueado |
| `PyPI` + `Hugging Face Hub` (instalación inicial) | Internet (solo setup) | Parcial (origen externo declarado) | Solo descarga inicial de paquetes/modelos |

**Conteo exacto:** **7 de 7 componentes en tiempo de ejecución corren 100% en local** (y **7 de 8 componentes del ciclo de vida completo** son locales, excluyendo únicamente la descarga inicial de instalación declarada en `README.md`).

---

## 2. Evaluación NIST AI RMF y Matriz de Riesgos (Unidad 5)
| Función / Riesgo | Estado / Prob. / Imp. | Control implementado y evidencia |
|---|---|---|
| **GOVERN · Política y firma** | Controlado (Baja / Alta) | Sección `fijas` bloquea carpetas, telemetría, logs en texto y herramientas peligrosas; firma SHA-256 (`be1042c42d44c4ca`) impide arranque si se altera `fijas`. |
| **MAP · Exposición de red y activos** | Controlado (Baja / Alta) | `netstat -ano` muestra `0` puertos abiertos (`8000`/`8501`); `SinRed` confirma `0` intentos de salida; `sbom.cdx.json` y `MODELOS.md` inventarían librerías y pesos SHA-256. |
| **MEASURE · Precisión de modelo INT4** | Mitigado (Media → Baja / Alta) | **Antes:** `Qwen3-1.7B-int4` solo obtuvo `1/4` aciertos. **Después:** con `calcular_retencion_cfdi` + `FT_Info.csv` alcanzó **`4/4` (`2.49 s`, `23.9 tok/s`)**. |
| **MEASURE · Fuga de PII/RFC en bitácora** | Mitigado (Baja / Alta) | `registrar_conversacion: false` deja `0` RFCs ni prompts en `evidencias/auditoria.jsonl`. |
| **MANAGE · Skills externas y lectura indebida** | Mitigado (Baja / Media) | Skill externa `timbrar-y-enviar-sat` rechazada en `skills_por_revisar/`; `ruta_segura()` deniega `../.env`; escritura en `salidas/` exige aprobación `[s/n]`. |

---

## 3. Verificación de Soberanía y Paquete
- **Resultado de `python prueba_soberania.py`:** **`PASA (PASS)`** (12 controles verificados, `0` fallas, `0` avisos, corrida fría `12.27 s` y mediana en caliente `3.54 s` con `SinRed` activo e `intentos_salida = 0`).
- **Paquete reproducible (`python empaquetar.py`):** ZIP `dist/facturatess_soberano_v1.0.0.zip` (`1,703.8 KB`, sin `.env`, sin pesos de modelo ni logs PII) con `sbom.cdx.json` (CycloneDX 1.5) verificado en carpeta temporal limpia.

---

## 4. Decisión de liberación
### **Decisión: `PASS` (para uso demostrativo y flujo local con datos sintéticos; `CONDITIONAL` para operación real en despacho)**
- **Evidencia que sustenta `PASS`:** Todas las pruebas críticas y complementarias pasaron en ejecución real medida (`0` puertos abiertos, `0` conexiones salientes bajo `SinRed`, `4/4` exactitud tras mitigación determinista, `0` PII en `auditoria.jsonl`, firma criptográfica activa y paquete verificado en limpio).
- **Qué impediría liberarlo en entorno real de inmediato (limitación abierta):** En producción con clientes reales sería obligatorio activar cifrado de disco completo (BitLocker en reposo), integrar un módulo local validado de timbrado PAC bajo contrato HTTPS explícito en `destinos_red_permitidos`, y ejecutar controles de acceso por usuario Windows + aviso de privacidad LFPDPPP firmado.

## 5. Aprendizajes y limitación principal
1. **Aprendizaje 1 (Modelos pequeños + herramientas deterministas):** Un modelo `1.7B INT4` por sí solo falla cálculos fiscales exactos (`1/4`), pero al acoplarlo con herramientas deterministas locales en Python logra `4/4` en `2.49 s` usando solo `1.24 GB` de RAM.
2. **Aprendizaje 2 (Telemetría oculta y bitácora sin PII):** Correr un modelo en local no garantiza soberanía por defecto; fue necesario desactivar explícitamente la telemetría de OpenVINO (`OPENVINO_TELEMETRY_OPTOUT=1`) y fijar `registrar_conversacion: false` para que ni estadísticas ni RFCs salieran o quedaran expuestos en texto plano.
3. **Limitación restante:** Los expedientes en ejecución en memoria (`en uso`) no cuentan con aislamiento por enclave de hardware (Intel TDX/SGX) en esta estación de escritorio, y el razonamiento multi-paso con modelos de `1.7B` puede requerir prompts acotados o fallback a la arquitectura U4 si surgieran consultas jurídicas abiertas complejas.
