"""Motor de inferencia 100% local con OpenVINO GenAI en proceso (sin puertos ni Docker)."""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

import psutil

RAIZ = Path(__file__).resolve().parent.parent
try:
    from dotenv import load_dotenv
    load_dotenv(RAIZ / ".env")
except ImportError:
    pass

GB = 1024 ** 3


def resolver_modelos_dir() -> Path:
    """Encuentra el directorio de modelos locales sin depender de rutas absolutas rígidas."""
    env_dir = os.environ.get("FACTURATESS_MODELOS_DIR", "").strip()
    if env_dir and Path(env_dir).exists():
        return Path(env_dir)
    if (RAIZ / "modelos").exists():
        return RAIZ / "modelos"
    default_kit = Path(r"C:\IA\unidad5\modelos")
    if default_kit.exists():
        return default_kit
    return RAIZ / "modelos"


def limpiar(texto: str) -> str:
    """Elimina bloques <think>...</think> generados por modelos Qwen3."""
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL)
    return texto.replace("<think>", "").replace("</think>", "").strip()


def ram_proceso_gb() -> float:
    return psutil.Process().memory_info().rss / GB


class MotorGenAI:
    """Carga OpenVINO GenAI directamente en memoria del proceso Python (0 puertos de red)."""

    tipo = "genai"

    def __init__(self, ruta_o_nombre: str | Path, dispositivo: str = "CPU") -> None:
        os.environ["OPENVINO_TELEMETRY_OPTOUT"] = "1"
        import openvino as ov
        import openvino_genai as ov_genai

        modelos_dir = resolver_modelos_dir()
        ruta = Path(ruta_o_nombre)
        if not ruta.is_absolute() and not ruta.exists():
            ruta = modelos_dir / ruta_o_nombre
        self.ruta = ruta.resolve()
        if not (self.ruta / "openvino_model.xml").exists():
            raise FileNotFoundError(
                f"No se encontró openvino_model.xml en {self.ruta}. "
                "Consulta README.md para descargar los modelos locales."
            )

        self.dispositivo = dispositivo.upper()
        self.nombre = self.ruta.name
        core = ov.Core()
        self.dispositivos_disponibles = core.available_devices

        ram_antes = ram_proceso_gb()
        inicio = time.perf_counter()
        cache = modelos_dir / ".cache"
        cache.mkdir(parents=True, exist_ok=True)
        self.pipe = ov_genai.LLMPipeline(str(self.ruta), self.dispositivo, CACHE_DIR=str(cache))
        self.segundos_carga = time.perf_counter() - inicio
        self.ram_modelo_gb = max(0.0, ram_proceso_gb() - ram_antes)
        self.tokenizer = self.pipe.get_tokenizer()
        self.ov_genai = ov_genai

    def _prompt(self, mensajes: list[dict]) -> str:
        try:
            return self.tokenizer.apply_chat_template(
                mensajes, add_generation_prompt=True, extra_context={"enable_thinking": False}
            )
        except TypeError:
            copia = [dict(m) for m in mensajes]
            copia[-1]["content"] += " /no_think"
            return self.tokenizer.apply_chat_template(copia, add_generation_prompt=True)

    def chat(self, mensajes: list[dict], max_tokens: int = 512) -> tuple[str, dict]:
        config = self.ov_genai.GenerationConfig()
        config.max_new_tokens = max_tokens
        config.do_sample = False
        config.repetition_penalty = 1.1
        config.apply_chat_template = False

        inicio = time.perf_counter()
        resultado = self.pipe.generate([self._prompt(mensajes)], config)
        segundos = time.perf_counter() - inicio
        pm = resultado.perf_metrics
        return limpiar(resultado.texts[0]), {
            "segundos": round(segundos, 3),
            "tokens_entrada": int(pm.get_num_input_tokens()),
            "tokens_salida": int(pm.get_num_generated_tokens()),
            "ttft_ms": round(float(pm.get_ttft().mean), 1),
            "tokens_por_segundo": round(float(pm.get_throughput().mean), 1),
            "ram_proceso_gb": round(ram_proceso_gb(), 2),
        }

    def describir(self) -> dict:
        return {
            "motor": "OpenVINO GenAI (en proceso)",
            "modelo": self.nombre,
            "ruta": str(self.ruta),
            "dispositivo": self.dispositivo,
            "dispositivos_openvino": self.dispositivos_disponibles,
            "endpoint": "ninguno (sin servidor ni puertos)",
            "local": True,
            "segundos_carga": round(self.segundos_carga, 2),
            "ram_modelo_gb": round(self.ram_modelo_gb, 2),
        }


def crear_desde_politica(politica) -> MotorGenAI:
    """Instancia el motor local leyendo la sección ajustables de politica.yaml."""
    a = politica.ajustables
    if a.get("motor") != "genai":
        raise ValueError("Solo se soporta motor='genai' en FacturaTess Local Soberano.")
    return MotorGenAI(a["modelo"], a.get("dispositivo", "CPU"))
