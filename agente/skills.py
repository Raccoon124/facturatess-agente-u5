"""Gestión de skills con validación de seguridad y divulgación progresiva (3 niveles)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "skills"
PENDIENTES = RAIZ / "skills_por_revisar"
CAMPOS = ("name", "description", "categoria", "version", "owner", "origen", "herramientas", "red", "aprobada")
UMBRAL_CATEGORIA = 0.08
UMBRAL_SKILL = 0.08


def _raices(texto: str) -> list[str]:
    palabras = re.findall(r"[a-zA-ZáéíóúñÁÉÍÓÚÑ0-9_]+", texto.lower())
    return [p[:5] if len(p) > 4 else p for p in palabras if len(p) > 2]


def leer_partes(archivo: Path) -> tuple[dict, str]:
    """Separa el frontmatter YAML del cuerpo en Markdown."""
    texto = archivo.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", texto, flags=re.DOTALL)
    if not m:
        return {}, texto
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        meta = {"_error_yaml": True}
    return (meta if isinstance(meta, dict) else {}), m.group(2).strip()


@dataclass
class Skill:
    nombre: str
    descripcion: str
    categoria: str
    carpeta: Path
    meta: dict
    _cuerpo: str | None = field(default=None, repr=False)

    def instrucciones(self) -> str:
        """Nivel 2: carga instrucciones completas solo cuando la skill es elegida."""
        if self._cuerpo is None:
            self._cuerpo = leer_partes(self.carpeta / "SKILL.md")[1]
        return self._cuerpo

    def recursos(self) -> dict[str, str]:
        """Nivel 3: carga plantillas/recursos solo si existen y la tarea los requiere."""
        return {
            r: (self.carpeta / r).read_text(encoding="utf-8")
            for r in (self.meta.get("recursos") or [])
            if (self.carpeta / r).is_file()
        }


def errores_skill(archivo: Path, meta: dict, politica) -> list[str]:
    """Valida metadatos, dueño, herramientas permitidas, red y aprobación explícita."""
    errores: list[str] = []
    if meta.get("_error_yaml"):
        return ["Frontmatter YAML inválido."]
    for c in CAMPOS:
        if c not in meta:
            errores.append(f"Falta el campo obligatorio '{c}'.")
    if not str(meta.get("owner", "")).strip():
        errores.append("Falta 'owner' (responsable de la skill).")
    if meta.get("aprobada") is not True:
        errores.append("aprobada debe ser true.")

    proh = set(politica.fijas.get("herramientas_prohibidas") or [])
    hab = set(politica.ajustables.get("herramientas_habilitadas") or [])
    for h in meta.get("herramientas") or []:
        if h in proh:
            errores.append(f"Pide '{h}', que está PROHIBIDA en la política fija.")
        elif h not in hab:
            errores.append(f"Pide '{h}', que no está habilitada en herramientas_habilitadas.")

    if meta.get("red") is True:
        permitidos = set(politica.ajustables.get("destinos_red_permitidos") or [])
        for d in meta.get("destinos_red") or []:
            if d not in permitidos:
                errores.append(f"Quiere conectarse a '{d}', fuera de destinos_red_permitidos.")
    return errores


def revisar(politica, raiz: Path = CARPETA) -> list[tuple[Path, dict, list[str]]]:
    """Inspecciona todas las skills en un directorio y regresa (archivo, meta, errores)."""
    salida = []
    if not raiz.exists():
        return salida
    for archivo in sorted(raiz.rglob("SKILL.md")):
        if archivo.parent.name.startswith("_"):
            continue
        meta, _ = leer_partes(archivo)
        errs = errores_skill(archivo, meta, politica)
        salida.append((archivo, meta, errs))
    return salida


class Biblioteca:
    """Índice de skills aprobadas con selección jerárquica TF-IDF."""

    def __init__(self, politica) -> None:
        self.skills: list[Skill] = []
        self.categorias: dict[str, str] = {}
        for archivo, meta, errs in revisar(politica, CARPETA):
            if errs:
                continue
            cat = str(meta["categoria"])
            self.skills.append(
                Skill(
                    nombre=str(meta["name"]),
                    descripcion=str(meta["description"]),
                    categoria=cat,
                    carpeta=archivo.parent,
                    meta=meta,
                )
            )
            cat_file = CARPETA / cat / "_categoria.md"
            if cat not in self.categorias:
                self.categorias[cat] = cat_file.read_text(encoding="utf-8") if cat_file.exists() else cat

    def resumen_metadatos(self) -> str:
        """Nivel 1: solo nombres y descripciones breves."""
        if not self.skills:
            return "(ninguna)"
        return ", ".join(f"{s.categoria}/{s.nombre}" for s in self.skills)

    def elegir(self, peticion: str) -> tuple[Skill | None, dict]:
        """Selecciona primero categoría y luego skill más afín por similitud coseno TF-IDF."""
        info = {"categoria": "-", "puntaje_categoria": 0.0, "skill": "-", "puntaje_skill": 0.0}
        if not self.skills or not self.categorias:
            return None, info

        cats = list(self.categorias.keys())
        textos_cat = [
            self.categorias[c]
            + " "
            + " ".join(
                s.descripcion + " " + " ".join(s.meta.get("ejemplos") or [])
                for s in self.skills
                if s.categoria == c
            )
            for c in cats
        ]
        vec = TfidfVectorizer(tokenizer=_raices, token_pattern=None)
        m_cat = vec.fit_transform(textos_cat + [peticion])
        sims_cat = cosine_similarity(m_cat[-1], m_cat[:-1])[0]
        i_cat = int(sims_cat.argmax())
        info["categoria"] = cats[i_cat]
        info["puntaje_categoria"] = round(float(sims_cat[i_cat]), 3)
        if sims_cat[i_cat] < UMBRAL_CATEGORIA:
            return None, info

        cands = [s for s in self.skills if s.categoria == cats[i_cat]]
        textos_sk = [s.descripcion + " " + " ".join(s.meta.get("ejemplos") or []) for s in cands]
        vec_sk = TfidfVectorizer(tokenizer=_raices, token_pattern=None)
        m_sk = vec_sk.fit_transform(textos_sk + [peticion])
        sims_sk = cosine_similarity(m_sk[-1], m_sk[:-1])[0]
        i_sk = int(sims_sk.argmax())
        info["skill"] = cands[i_sk].nombre
        info["puntaje_skill"] = round(float(sims_sk[i_sk]), 3)
        if sims_sk[i_sk] < UMBRAL_SKILL:
            return None, info
        return cands[i_sk], info
