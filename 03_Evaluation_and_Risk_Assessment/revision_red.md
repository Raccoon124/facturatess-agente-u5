# Revisión de Red · 2026-12-18 18:46

## Exposición entrante (`netstat -ano`)
- Puertos 8000 / 8501 activos: Ninguno (0 puertos expuestos; modelo en proceso)

## Política saliente
- `red_por_defecto`: `negar`
- `destinos_red_permitidos`: `[]`
- `telemetria`: `desactivada` (`OPENVINO_TELEMETRY_OPTOUT=1`)

## Pruebas de guardia saliente
| URL probada | Resultado |
|---|---|
| `https://api.frankfurter.dev/v1/latest?base=USD&symbols=MXN` | Conexión bloqueada por política soberana: 'api.frankfurter.dev' no está en destinos_red_permitidos. |
| `http://ejemplo-sin-cifrar.local/dato` | Conexión bloqueada: http://ejemplo-sin-cifrar.local/dato no usa HTTPS. |
