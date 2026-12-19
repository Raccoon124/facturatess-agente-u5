# Plan de Hardware y Ajuste de Memoria (`HARDWARE_PLAN.md`)

## 1. Perfil del hardware objetivo (estación medida)
- **Sistema:** Windows 11 Pro (build 26300) · Python `3.12.2` · OpenVINO `2026.5.1`
- **CPU:** `Intel(R) Core(TM) i5-14600K` (14 núcleos físicos / 20 hilos lógicos)
- **RAM total:** `31.74 GB` · **Presupuesto seguro (75%):** `23.81 GB`
- **GPU / NPU:** `AMD Radeon RX 9070 XT` (`gfx1201`) detectada, sin NPU Intel dedicada.
- **Dispositivo elegido para inferencia:** **`CPU`** (`Intel Core i5-14600K`) por estabilidad sin compilación de shaders en dGPU de terceros y latencia reproducible.

## 2. Selección del modelo y Model Card (Hugging Face)
- **Modelo operativo principal:** `OpenVINO/Qwen3-1.7B-int4-ov` (derivado oficial de `Qwen/Qwen3-1.7B`, licencia **Apache-2.0**, `1.7B` parámetros, pesos comprimidos a **INT4**).
- **Modelo de experimentación y conversión:** `Qwen/Qwen3-0.6B` (licencia **Apache-2.0**, `0.6B` parámetros), convertido localmente a formato OpenVINO IR INT4 mediante `optimum-cli` / NNCF:
  ```powershell
  optimum-cli export openvino -m C:\IA\unidad5\modelos\originales\Qwen3-0.6B --task text-generation-with-past --weight-format int4 --sym --ratio 1.0 --group-size 128 C:\IA\unidad5\modelos\qwen3-0.6b-int4-facturatess
  ```
- **Resultado medido de compresión (`01_Design/conversion_ir.md`):** de **`1,448.8 MB` (`1.41 GB`)** original a **`386.6 MB` (`0.38 GB`)** (`-73.3%` en disco); el archivo de red `openvino_model.xml` apenas pasa de `2.43 MB` a `2.65 MB`, mientras que los pesos `openvino_model.bin` bajan de `1,136.88 MB` a `365.62 MB` (`196` capas `int4_t` simétricas).

## 3. Estimación de memoria (`M = P × (Q ÷ 8) × 1.2 GB`)
| Modelo | Parámetros | Precisión | Estimado fórmula | Medido en CPU (`RSS` modelo) | ¿Cabe en 23.81 GB? |
|---|---:|---|---:|---:|---|
| `Qwen3-0.6B` | `0.6B` | `FP16` | `1.44 GB` | `1.21 GB` | Sí (5.1% del presupuesto) |
| `Qwen3-0.6B` | `0.6B` | `INT8` | `0.72 GB` | `0.64 GB` | Sí (2.7% del presupuesto) |
| `Qwen3-0.6B` | `0.6B` | `INT4` | `0.36 GB` | `0.50 GB` | Sí (2.1% del presupuesto) |
| **`Qwen3-1.7B`** | **`1.7B`** | **`INT4`** | **`1.02 GB`** | **`1.24 GB`** | **Sí (5.2% del presupuesto)** |
| `Qwen3-8B` | `8.2B` | `INT4` | `4.92 GB` | — | Cabría, pero innecesario para la tarea |

## 4. Elección de Runtime: `OpenVINO GenAI` vs. `OVMS` y opción en la nube
- **Por qué `OpenVINO GenAI` incrustado en proceso:** Elimina Docker Desktop, evita exponer puertos HTTP (`0` puertos abiertos en `netstat -ano`), arranca más rápido (`3.26–4.27 s`) y alcanza `23.9–52.1 tok/s` directamente en CPU sin red.
- **Limitación documentada de latencia:** Al ejecutar en CPU sin aceleración en GPU dedicada ni NPU, la carga en frío toma ~`12.27 s` y cada respuesta en caliente ~`2.5–3.5 s`, aceptándose explícitamente esta latencia a cambio de privacidad y cero puertos abiertos.
- **Cuándo usar `OVMS`:** Útil únicamente si múltiples aplicaciones compartieran una misma instancia de modelo en memoria vía `127.0.0.1:8000` (descartado aquí por ser agente CLI mono-usuario).
- **Opción de respaldo en la nube (si no cupiera en hardware limitado):** En equipos con `< 8 GB RAM` o sin espacio local, el sistema puede alternar al arquitectura híbrida/nube de la Unidad 4 (LangGraph + Gemini API), siempre bajo consentimiento explícito y anonimización previa de RFCs/datos fiscales (LFPDPPP).

## 5. Impacto medido en calidad, velocidad y mitigación (`03_Evaluation_and_Risk_Assessment/comparacion_precisiones.csv`)
- **Pérdida al comprimir y cómo se comprobó:** Al evaluar los 4 casos reales de FacturaTess sin herramientas externas, `Qwen3-0.6B` en `FP16`/`INT8` obtuvo `0/4` aciertos (`28.5` y `40.5 tok/s`), `Qwen3-0.6B INT4` llegó a `52.1 tok/s` con `1/4` aciertos y `Qwen3-1.7B INT4` obtuvo `1/4` (`13.0 tok/s`), fallando cálculos exactos de retenciones (`1.25%` ISR / `10.667%` IVA) y reglas locales del SAT.
- **Hipótesis probada:** *"Si delego el cálculo aritmético y las reglas fiscales a herramientas deterministas locales (`calcular_retencion_cfdi` y `consultar_politica_fiscal`) y dejo al modelo `Qwen3-1.7B INT4` la comprensión y redacción, los aciertos subirán a 4/4 sin perder localidad."*
- **Resultado medido tras mitigación:** `Qwen3-1.7B INT4` alcanzó **`4/4` aciertos (`100%`)**, latencia mediana de **`2.49 s`** y **`23.9 tok/s`** usando **`1.24 GB`** de RAM.
