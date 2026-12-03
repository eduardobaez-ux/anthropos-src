"""Clasificación de los sujetos: disciplina, posición, nivel competitivo y los campos que agregue el usuario.

No hay catálogos fijos: los valores son texto libre y la base crece con lo que se va registrando
(población general, distintas disciplinas y niveles). Para que no se formen grupos duplicados:

* ``norm`` compara sin mayúsculas, tildes ni signos («Jiu-Jitsu» = «jiu jitsu»); conserva el signo de
  un número al inicio de una palabra («−76 kg» ≠ «76 kg», «+100 kg»).
* ``valores`` agrupa las variantes y muestra la forma más usada; sirve para el autocompletado.
* ``renombrar`` fusiona o corrige etiquetas en todas las evaluaciones a la vez.

La disciplina se guarda en ``Evaluation.activity`` (compatible con la PFK y versiones anteriores); los demás
campos en ``Evaluation.clas`` = {nombre del campo: valor}. El nombre del campo es la clave, así el dato se
explica solo al pasar entre el escritorio y la versión web.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

DISCIPLINA = "Disciplina o actividad"
BASE = ["Posición o modalidad", "Nivel competitivo", "Categoría"]
FILE = Path(__file__).resolve().parents[1] / "datos" / "clasificacion.json"


def norm(s) -> str:
    s = re.sub("[−–‐‑]", "-", str(s or ""))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"(^|\s)-(?=\d)", r"\1§", s)          # signo de un número al inicio de una palabra
    s = re.sub(r"[^a-z0-9+§]+", " ", s).replace("§", "-")
    return re.sub(r"\s+", " ", s).strip()


def clean(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()


# ------------------------------------------------------------------ campos
def load_campos(path: Path | None = None) -> list[str]:
    try:
        o = json.loads((path or FILE).read_text(encoding="utf-8"))
        out = [clean(c) for c in o.get("campos", []) if clean(c)]
        return out if o.get("definido") else _union(BASE, out)
    except (OSError, ValueError, AttributeError):
        return list(BASE)


def save_campos(campos: list[str], path: Path | None = None):
    p = path or FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"definido": True, "campos": campos}, ensure_ascii=False, indent=1), encoding="utf-8")


def _union(a, b):
    out, seen = [], set()
    for c in [*a, *b]:
        if norm(c) and norm(c) not in seen:
            seen.add(norm(c))
            out.append(c)
    return out


def campos(evals, definidos: list[str] | None = None) -> list[str]:
    """Campos definidos más los que traen las evaluaciones importadas (sin duplicar por nombre)."""
    usados = [k for e in evals for k, v in (e.clas or {}).items() if clean(v)]
    return _union(definidos if definidos is not None else load_campos(), usados)


def get(ev, campo: str) -> str:
    if campo == DISCIPLINA:
        return clean(ev.activity)
    n = norm(campo)
    return next((clean(v) for k, v in (ev.clas or {}).items() if norm(k) == n), "")


def put(ev, campo: str, valor: str):
    valor = clean(valor)
    if campo == DISCIPLINA:
        ev.activity = valor
        return
    n = norm(campo)
    ev.clas = {k: v for k, v in (ev.clas or {}).items() if norm(k) != n}
    if valor:
        ev.clas[campo] = valor


def resumen(ev, definidos=None) -> str:
    """«BJJ · Defensa · Nacional» para encabezados de informe."""
    vals = [get(ev, DISCIPLINA)] + [get(ev, c) for c in campos([ev], definidos)]
    return " · ".join(v for v in vals if v)


# ------------------------------------------------------------------ valores y fusiones
def subject_key(ev) -> str:
    return norm(ev.name) or ev.id


def valores(evals, campo: str) -> list[dict]:
    """[{clave, etiqueta, variantes, evaluaciones, sujetos}] ordenado por número de sujetos."""
    g: dict[str, dict] = {}
    for e in evals:
        v = get(e, campo)
        if not v:
            continue
        d = g.setdefault(norm(v), {"clave": norm(v), "formas": Counter(), "evaluaciones": 0, "suj": set()})
        d["formas"][v] += 1
        d["evaluaciones"] += 1
        d["suj"].add(subject_key(e))
    out = []
    for d in g.values():
        formas = sorted(d["formas"].items(), key=lambda kv: (-kv[1], kv[0]))
        out.append({"clave": d["clave"], "etiqueta": formas[0][0], "variantes": [f for f, _ in formas],
                    "evaluaciones": d["evaluaciones"], "sujetos": len(d["suj"])})
    return sorted(out, key=lambda r: (-r["sujetos"], r["etiqueta"].lower()))


def sugerencias(evals, campo: str) -> list[str]:
    return [r["etiqueta"] for r in valores(evals, campo)]


def canonico(evals, campo: str, valor: str) -> str:
    """Si el valor ya existe con otra escritura, devuelve la forma más usada."""
    n = norm(valor)
    return next((r["etiqueta"] for r in valores(evals, campo) if r["clave"] == n), clean(valor))


def renombrar(evals, campo: str, desde: list[str], hacia: str) -> list:
    """Cambia a «hacia» cada valor cuyo norm coincide con alguno de «desde». «hacia» vacío borra el valor.
    Devuelve las evaluaciones modificadas."""
    claves = {norm(x) for x in desde if norm(x)}
    out = []
    for e in evals:
        v = get(e, campo)
        if v and norm(v) in claves and v != clean(hacia):
            put(e, campo, hacia)
            out.append(e)
    return out


def renombrar_campo(evals, viejo: str, nuevo: str) -> list:
    n = norm(viejo)
    out = []
    for e in evals:
        hit = [k for k in (e.clas or {}) if norm(k) == n]
        if hit:
            val = e.clas[hit[0]]
            for k in hit:
                e.clas.pop(k)
            if clean(nuevo) and clean(val):
                put(e, nuevo, val)
            out.append(e)
    return out
