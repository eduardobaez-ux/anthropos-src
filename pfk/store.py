"""Base local de evaluaciones: un archivo JSON por evaluación en datos/evaluaciones/."""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from .model import Evaluation

ROOT = Path(__file__).resolve().parents[1]
DB_DIR = ROOT / "datos" / "evaluaciones"
CONFIG = ROOT / "datos" / "config.json"


def athlete_key(name: str) -> str:
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip() or "sin nombre"


def _fname(ev: Evaluation) -> str:
    d = ev.date.isoformat() if ev.date else "sin-fecha"
    return f"{athlete_key(ev.name).replace(' ', '_')}__{d}__{ev.id}.json"


def save(ev: Evaluation) -> Path:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    for old in DB_DIR.glob(f"*__{ev.id}.json"):
        old.unlink()
    p = DB_DIR / _fname(ev)
    p.write_text(json.dumps(ev.to_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def load_all() -> list[Evaluation]:
    out = []
    if DB_DIR.exists():
        for p in sorted(DB_DIR.glob("*.json")):
            try:
                out.append(Evaluation.from_dict(json.loads(p.read_text(encoding="utf-8"))))
            except Exception:  # noqa: BLE001  archivo dañado: se ignora
                pass
    return out


def delete(ev_id: str) -> int:
    n = 0
    for p in DB_DIR.glob(f"*__{ev_id}.json"):
        p.unlink()
        n += 1
    return n


def load_config() -> dict:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_config(cfg: dict):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ somatotipos de referencia
REFS = ROOT / "datos" / "referencias_somatotipo.json"


def load_refs() -> list[dict]:
    """Somatotipos de referencia (media de un equipo, de un deporte, evaluación anterior…)."""
    try:
        out = json.loads(REFS.read_text(encoding="utf-8"))
        return [r for r in out if isinstance(r, dict)]
    except (OSError, ValueError):
        return []


def save_refs(refs: list[dict]):
    REFS.parent.mkdir(parents=True, exist_ok=True)
    REFS.write_text(json.dumps(refs, ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ logotipo institucional
def logo_path():
    for ext in ("png", "jpg", "jpeg", "svg", "webp"):
        p = ROOT / "datos" / f"logo.{ext}"
        if p.exists():
            return p
    return None


def logo_data_uri():
    import base64
    p = logo_path()
    if not p:
        return ""
    mime = {"svg": "image/svg+xml", "jpg": "image/jpeg", "jpeg": "image/jpeg"}.get(p.suffix[1:], f"image/{p.suffix[1:]}")
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def save_logo(data: bytes, name: str):
    for old in (ROOT / "datos").glob("logo.*"):
        old.unlink()
    ext = name.rsplit(".", 1)[-1].lower()
    p = ROOT / "datos" / f"logo.{ext}"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


def delete_logo():
    for old in (ROOT / "datos").glob("logo.*"):
        old.unlink()


# ------------------------------------------------------------------ evaluadores y estudios de fiabilidad
EVALUATORS = ROOT / "datos" / "evaluadores.json"


def load_evaluators() -> list[dict]:
    """Evaluadores: {id, nombre, nivel, cmd (bool), activo (id de estudio), estudios: [...]}."""
    try:
        out = json.loads(EVALUATORS.read_text(encoding="utf-8"))
        return [e for e in out if isinstance(e, dict) and e.get("id")]
    except (OSError, ValueError):
        return []


def save_evaluators(evs: list[dict]):
    EVALUATORS.parent.mkdir(parents=True, exist_ok=True)
    EVALUATORS.write_text(json.dumps(evs, ensure_ascii=False, indent=1), encoding="utf-8")


def active_study(ev: dict | None):
    """Estudio activo de un evaluador (o el más reciente)."""
    if not ev or not ev.get("estudios"):
        return None
    return next((s for s in ev["estudios"] if s.get("id") == ev.get("activo")), None) or \
        sorted(ev["estudios"], key=lambda s: s.get("fecha", ""))[-1]


def find_evaluator(evs: list[dict], name: str):
    k = athlete_key(name)
    return next((e for e in evs if athlete_key(e.get("nombre", "")) == k), None) if name else None
