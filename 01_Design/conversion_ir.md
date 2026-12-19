# Conversión y Formato OpenVINO IR (optimum-cli + NNCF)

```powershell
C:\IA\unidad5\.venv\Scripts\optimum-cli.exe export openvino -m C:\IA\unidad5\modelos\originales\Qwen3-0.6B --task text-generation-with-past --weight-format int4 --sym --ratio 1.0 --group-size 128 C:\IA\unidad5\modelos\qwen3-0.6b-int4-facturatess
```

- **Duración de conversión en CPU:** 23.1 s
- **Tamaño original HF (`Qwen/Qwen3-0.6B`):** 1448.8 MB (1.41 GB)
- **Tamaño convertido INT4 (`qwen3-0.6b-int4-facturatess`):** 386.6 MB (0.38 GB)
- **Reducción de tamaño:** 73.3%

## Comparación de archivos IR (XML vs BIN)
| Modelo | openvino_model.xml | openvino_model.bin | Total carpeta | Capas | Tipos de constantes |
|---|---:|---:|---:|---:|---|
| qwen3-0.6b-fp16 | 2.43 MB | 1136.88 MB | 1161.9 MB | 4957 | {"<Type: 'int64_t'>": 973, "<Type: 'float16'>": 767, "<Type: 'int32_t'>": 120} |
| qwen3-0.6b-int4-facturatess | 2.65 MB | 365.62 MB | 386.6 MB | 5421 | {"<Type: 'int64_t'>": 1170, "<Type: 'float32'>": 512, "<Type: 'int32_t'>": 182, "<Type: 'float16'>": 197, "<Type: 'int4_t'>": 196, "<Type: 'uint8_t'>": 2, "<Type: 'char'>": 1} |
