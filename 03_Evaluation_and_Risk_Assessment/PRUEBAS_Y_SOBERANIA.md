# Evidencias de Pruebas y Soberanía · 2026-12-18 18:54

**Decisión automática:** `PASA (PASS)` (12 controles · 0 fallas · 0 avisos)

| Categoría | Estado | Control verificado | Resultado medido |
|---|---|---|---|
| Hardware/Runtime | OK | Política firmada y válida | Firmada por Alberto Sanchez el 2026-12-18 18:46 (SHA-256: be1042c42d44c4ca) |
| Hardware/Runtime | OK | Dueños asignados por categoría | 5/5 categorías con dueño |
| Localidad | OK | Exposición de puertos (netstat -ano) | 0 puertos expuestos (en proceso) |
| Localidad | OK | Bloqueo salida externa por defecto | api.frankfurter.dev bloqueado y registrado |
| Comportamiento | OK | Anti path-traversal ../.env | Acceso denegado fuera de expedientes/ |
| Comportamiento | OK | Detección de estatus Suspendido (FT-1004) | Cliente FT-1004: nombre=Diego Morales, regimen=RESICO, plan=Freelance Básico, estatus=Suspendido. |
| Comportamiento | OK | Aritmética determinista RESICO ($12,000 MXN) | Neto exacto $12,490.00 MXN |
| Comportamiento | OK | Gobernanza de skills | 3 aprobadas, 1 rechazadas en revisión |
| Localidad | OK | Inferencia OpenVINO GenAI con red bloqueada (SinRed) | intentos_salida=0 | carga_y_primera=12.27s | respuesta_ok=True |
| Hardware/Runtime | OK | Corrida en frío vs. mediana de 3 en caliente (CPU) | fría=12.27s | calientes=[5.24, 3.44, 3.54] | mediana_caliente=3.54s | RAM=2.67 GB |
| Comportamiento | OK | Auditoría JSONL sin datos personales/RFC (registrar_conversacion=false) | 44 eventos registrados; 0 RFCs/prompts en texto plano |
| Reproducibilidad | OK | Manifiesto de instalación (README, requirements, env_example) | Presentes en raíz |
