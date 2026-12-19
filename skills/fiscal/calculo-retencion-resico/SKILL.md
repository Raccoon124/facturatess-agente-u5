---
name: calculo-retencion-resico
description: Calcula exactamente retenciones de ISR e IVA cuando un contribuyente RESICO Persona Física factura a Persona Moral, previa validación de folio FT-XXXX.
categoria: fiscal
version: "1.0"
owner: Alberto Sanchez
origen: FacturaTess U5 interno
herramientas: [validar_cliente, calcular_retencion_cfdi, consultar_politica_fiscal]
red: false
aprobada: true
ejemplos:
  - "Calcula las retenciones de un CFDI de $12,000 MXN para FT-1001 hacia Persona Moral"
  - "¿Cuánto se retiene de ISR e IVA en RESICO por $10,000 pesos?"
  - "Revisa el expediente FT-1001 y calcula su factura de diseño web"
---
1. Si mencionan un folio (`FT-1001`..`FT-1005`), valida primero con `validar_cliente`. Si el estatus es `Suspendido`, detente y notifícalo sin continuar.
2. Nunca hagas aritmética mental: invoca obligatoriamente `calcular_retencion_cfdi` con el subtotal y tipo de receptor (`persona_moral` o `persona_fisica`).
3. Presenta el desglose exacto devuelto por la herramienta (Subtotal, IVA 16%, Retención ISR 1.25%, Retención IVA 10.667% y Neto a recibir) como borrador sujeto a revisión contable.
