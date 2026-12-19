# FacturaTess Local Soberano · Unidad 5 (OpenVINO GenAI)

Agente fiscal y operativo local en **Python** para contribuyentes **RESICO** y **PFAE** en México, evolucionado desde la versión en la nube (Unidad 4) a ejecución **100% local en CPU** con **OpenVINO™ GenAI**, compresión **INT4 (NNCF)**, política YAML firmada con huella **SHA-256**, skills gobernadas con divulgación progresiva, guardia de red cerrada por defecto (`red_por_defecto: negar`) y empaquetado verificable con **SBOM CycloneDX 1.5**.

> **Afirmación precisa:** *Inferencia local en CPU (`OpenVINO GenAI` en proceso, 0 puertos abiertos), capacidad de operación sin red (`offline-capable`) y soberanía gobernada por política firmada.*

---

## Estructura del proyecto

```text
Proyecto_U5_FacturaTess_Local/
├── agente/                          # Núcleo Python, motor GenAI, política, red, skills y auditoría
├── expedientes/                     # Datos y expedientes sintéticos locales (LFPDPPP)
├── politica/                        # politica.yaml (fijas/ajustables/dueños) y politica.lock (SHA-256)
├── skills/                          # Skills aprobadas (calculo-retencion-resico, auditoria-deducibles, etc.)
├── skills_por_revisar/              # Ejemplo de skill externa insegura rechazada por auditoría
├── 01_Design/                       # perfil_equipo.md, HARDWARE_PLAN.md, conversion_ir.md, diagrama_arquitectura.png
├── 03_Evaluation_and_Risk_Assessment/# comparacion_precisiones.csv/.md, revision_red.md, PRUEBAS_Y_SOBERANIA.md
├── 04_Package/                      # sbom.cdx.json, requirements.lock, MODELOS.md, SOVEREIGNTY.md, VERIFICACION_PAQUETE.md
├── agente_soberano.py               # CLI interactivo del agente local
├── perfil_equipo.py                 # Perfil de máquina (CPU, RAM, disco, OpenVINO devices, fórmula M)
├── convertir_modelo.py              # Exportación INT4 con optimum-cli y análisis XML vs BIN
├── comparar_precisiones.py          # Benchmark FP16/INT8/INT4 y mitigación Antes vs Después
├── revisar_red.py                   # Auditoría netstat -ano y guardia de salida HTTP
├── validar_skills.py                # Auditoría de skills aprobadas/rechazadas y prueba --elegir
├── prueba_soberania.py              # Suite de pruebas en 4 categorías + ejecución SinRed (frío/caliente)
└── empaquetar.py                    # Generador de SBOM, ZIP reproducible y prueba en carpeta limpia
```

*(Por política de seguridad y peso, el repositorio **no incluye** pesos de modelos, `.env`, `.venv/` ni bitácoras `.jsonl`.)*

---

## Instalación reproducible paso a paso (Windows · PowerShell)

1. **Clonar el repositorio:**
   ```powershell
   git clone https://github.com/Raccoon124/facturatess-agente-u5.git
   cd facturatess-agente-u5
   ```

2. **Crear entorno virtual (Python 3.10–3.13) e instalar dependencias fijadas:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
   *(Si ya cuentas con el kit de la Unidad 5 en `C:\IA\unidad5\.venv`, puedes activarlo directamente en PowerShell: `C:\IA\unidad5\.venv\Scripts\Activate.ps1`).*

3. **Configurar variables sin llaves ni telemetría:**
   ```powershell
   copy env_example.txt .env
   ```
   Verifica en `.env` que `OPENVINO_TELEMETRY_OPTOUT=1` y que `FACTURATESS_MODELOS_DIR` apunte a tu carpeta de modelos (ej. `C:\IA\unidad5\modelos`).

4. **Dónde descargar los modelos locales (fuera del repositorio):**
   Con internet únicamente durante la instalación inicial, descarga el modelo operativo (`OpenVINO/Qwen3-1.7B-int4-ov`) y el modelo base (`Qwen/Qwen3-0.6B`) en `C:\IA\unidad5\modelos\`:
   ```powershell
   opt_in_out --opt_out
   python -c "from huggingface_hub import snapshot_download; snapshot_download('OpenVINO/Qwen3-1.7B-int4-ov', local_dir=r'C:\IA\unidad5\modelos\qwen3-1.7b-int4'); snapshot_download('Qwen/Qwen3-0.6B', local_dir=r'C:\IA\unidad5\modelos\originales\Qwen3-0.6B')"
   ```
   *(Opcional para conversión local sin internet después: `python convertir_modelo.py`).*

---

## Cómo ejecutar y verificar (Demo y Pruebas)

```powershell
# 1. Validar política firmada (politica.lock) y skills
python -m agente.politica
python validar_skills.py

# 2. Arrancar agente local interactivo (funciona 100% sin red una vez descargados los modelos)
python agente_soberano.py

# 3. Consulta directa en una línea (ejemplo tarea principal RESICO; usa comillas simples en PowerShell por el signo $)
python agente_soberano.py --consulta 'Calcula las retenciones de un CFDI de $12,000 MXN para FT-1001 hacia Persona Moral'

# 4. Evidencias de red, pruebas de soberanía SinRed y empaquetado con SBOM
python revisar_red.py
python prueba_soberania.py
python empaquetar.py --version 1.0.0
```

---

## Evidencias y Respaldo Visual

### Arquitectura: Antes (U4/Nube) vs. Frontera Local Soberana (U5)
![Arquitectura FacturaTess U4 vs U5](01_Design/diagrama_arquitectura.png)

### Benchmark de Compresión y Mitigación en CPU (`Intel Core i5-14600K`)
![Comparación FP16/INT8/INT4 y Mitigación](03_Evaluation_and_Risk_Assessment/benchmark_mitigacion.png)

| Categoría | Evidencia principal en repositorio | Resultado medido |
|---|---|---|
| Hardware / Runtime | [perfil_equipo.md](01_Design/perfil_equipo.md) · [HARDWARE_PLAN.md](01_Design/HARDWARE_PLAN.md) | `i5-14600K` · `31.74 GB` RAM · `Qwen3-1.7B INT4` (`1.24 GB`) · `fría 12.27s`, `mediana caliente 3.54s` |
| Compresión INT4 | [conversion_ir.md](01_Design/conversion_ir.md) | `Qwen3-0.6B` con `optimum-cli`: `1,448.8 MB -> 386.6 MB` (`-73.3%`) |
| Mitigación Antes/Después | [comparacion_precisiones.md](03_Evaluation_and_Risk_Assessment/comparacion_precisiones.md) | `1/4` (`4.88s`) -> **`4/4` (`2.49s`, `23.9 tok/s`)** con herramientas deterministas |
| Localidad y Red | [revision_red.md](03_Evaluation_and_Risk_Assessment/revision_red.md) · [PRUEBAS_Y_SOBERANIA.md](03_Evaluation_and_Risk_Assessment/PRUEBAS_Y_SOBERANIA.md) | `0` puertos (`8000`/`8501`); `api.frankfurter.dev` bloqueado; `SinRed`: `0` salidas (`PASA 12/12`) |
| Gobernanza y SBOM | [politica.yaml](politica/politica.yaml) · [sbom.cdx.json](04_Package/sbom.cdx.json) · [SOVEREIGNTY.md](04_Package/SOVEREIGNTY.md) | `3` skills OK / `1` rechazada; `64` libs + `3` modelos; ZIP limpio verificado (`PASS` sintético / `CONDITIONAL` real) |
