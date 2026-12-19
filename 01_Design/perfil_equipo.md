# Perfil de Máquina y Ajuste al Hardware · 2026-12-18 18:46

## Hardware medido
- **Sistema operativo:** Windows 11 (build 10.0.26300)
- **Python:** 3.12.2 · **OpenVINO:** 2026.5.1-23908-ab249a03430-releases/2026/5.1
- **CPU:** Intel(R) Core(TM) i5-14600K (14 núcleos físicos / 20 hilos)
- **RAM total:** 31.74 GB (libre actual: 17.54 GB · presupuesto máximo 75%: **23.81 GB**)
- **GPU del equipo:** AMD Radeon RX 9070 XT *(OpenVINO usa dispositivos compatibles Intel/CPU)*
- **NPU:** No detectada (equipo Intel i5-14600K sin NPU dedicada)
- **Disco (C:\):** 29.11 GB libres de 291.76 GB

## Dispositivos que ve el Runtime de OpenVINO
- `CPU`: Intel(R) Core(TM) i5-14600K
- `GPU`: gfx1201 (dGPU)

## Cálculo de memoria (`M = P × (Q ÷ 8) × 1.2 GB`)
| Modelo | Parámetros (B) | Precisión | Memoria estimada (GB) | ¿Cabe en presupuesto (23.8 GB)? |
|---|---:|---|---:|---|
| Qwen3-0.6B | 0.6B | FP16 | 1.44 GB | Cabe con holgura |
| Qwen3-0.6B | 0.6B | INT8 | 0.72 GB | Cabe con holgura |
| Qwen3-0.6B | 0.6B | INT4 | 0.36 GB | Cabe con holgura |
| Qwen3-1.7B | 1.7B | FP16 | 4.08 GB | Cabe con holgura |
| Qwen3-1.7B | 1.7B | INT4 | 1.02 GB | Cabe con holgura |
| Qwen3-8B | 8.2B | INT4 | 4.92 GB | Cabe con holgura |
