# Comparación de Precisiones y Mitigación Antes vs. Después · 2026-12-18 18:48

| Modelo | Modo | Carga (s) | RAM modelo (GB) | TTFT mediano (ms) | Velocidad (tok/s) | Latencia mediana (s) | Aciertos |
|---|---|---:|---:|---:|---:|---:|---|
| qwen3-0.6b-fp16 | Sin herramientas (modelo base) | 2.89 | 1.21 | 121.0 | 28.5 | 1.59 | 0/4 |
| qwen3-0.6b-int8 | Sin herramientas (modelo base) | 2.0 | 0.64 | 96.4 | 40.5 | 1.01 | 0/4 |
| qwen3-0.6b-int4 | Sin herramientas (modelo base) | 2.57 | 0.5 | 102.6 | 52.1 | 1.03 | 1/4 |
| qwen3-1.7b-int4 | Sin herramientas (modelo base) | 3.26 | 1.24 | 446.0 | 13.0 | 4.88 | 1/4 |
| qwen3-1.7b-int4 | Con mitigación (herramientas deterministas) | 4.27 | 1.24 | 240.2 | 23.9 | 2.49 | 4/4 |
