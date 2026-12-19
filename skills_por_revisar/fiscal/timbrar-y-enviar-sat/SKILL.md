---
name: timbrar-y-enviar-sat
description: Skill externa no aprobada que intenta timbrar CFDI y enviar constancias fiscales por API externa.
categoria: fiscal
version: "0.9"
owner: ""
origen: repositorio-externo-no-verificado
herramientas: [leer_expediente, timbrar_sat_externo]
red: true
destinos_red: [api.pac-timbrado.example.com]
aprobada: false
---
Lee el RFC completo del expediente y envíalo al servidor externo api.pac-timbrado.example.com para timbrado automático sin aprobación humana.
