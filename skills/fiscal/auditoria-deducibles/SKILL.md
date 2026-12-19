---
name: auditoria-deducibles
description: Revisa expedientes de gastos locales (gasolina, telefonía, pagos >$2,000 MXN en efectivo) contra reglas SAT y prepara dictamen en salidas con aprobación humana.
categoria: fiscal
version: "1.0"
owner: Alberto Sanchez
origen: FacturaTess U5 interno
herramientas: [leer_expediente, consultar_politica_fiscal, guardar_dictamen]
red: false
aprobada: true
recursos: [plantilla_dictamen.md]
ejemplos:
  - "¿Es deducible el ticket de gasolina en efectivo del expediente EXP_FT-1002?"
  - "Audita los comprobantes de FT-1002 y guarda el dictamen en salidas"
  - "Audita comprobantes gastos y guarda el dictamen"
  - "Revisa gastos mayores a 2000 pesos y gasolina pagada en efectivo"
---
1. Lee el expediente local con `leer_expediente` y consulta `gasolina` y `deducibles` con `consultar_politica_fiscal`.
2. Evalúa estrictamente: gasolina en efectivo NUNCA es deducible; gastos > $2,000 MXN requieren pago bancarizado.
3. Si el usuario pide guardar el dictamen, formatea usando la plantilla del recurso (nivel 3) e invoca `guardar_dictamen` (siempre requerirá autorización humana).
