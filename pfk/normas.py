"""Grupos de referencia (normas) para comparar a un evaluado con su población.

Un grupo se define con filtros, no con listas fijas:

* sexo (F, M o ambos) y edad cumplida mínima y máxima (inclusive);
* cualquier campo de clasificación (disciplina, posición, nivel, categoría o campos propios): se aceptan uno
  o más valores, comparados sin mayúsculas ni tildes; «» (sin valor) permite armar la población general.

Con evaluaciones propias, cada sujeto aporta un solo dato (su evaluación más reciente o la primera que cumple el
filtro), para que los controles repetidos no inflen n. Los grupos de la literatura o importados guardan solo
estadísticos agregados (n, media, DE y percentiles): nunca datos individuales.

Estadísticos por variable: n, media, DE muestral (n − 1), mínimo, máximo, asimetría (G1 ajustada) y percentiles
P5–P95 por interpolación lineal (tipo 7 de Hyndman y Fan; igual que PERCENTIL.INC de Excel y numpy).
Con n < 10 no se informan percentiles; con n < 20 el grupo se marca como referencia preliminar.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import uuid
from pathlib import Path

from . import clasificacion as CL
from .tracking import METRICS
from .variables import VAR

FILE = Path(__file__).resolve().parents[1] / "datos" / "grupos_referencia.json"
PCTS = [5, 10, 25, 50, 75, 90, 95]
MIN_PCT, MIN_OK = 10, 20
TEMPLATE_MARK = "ANTHROPOS-NORMAS v1"

# variables de las normas: medidas directas y derivadas (sin duplicar las que son medidas)
NORM_VARS = [(k, v.name, v.unit, 1) for k, v in VAR.items()] + \
            [(m.key, m.label + (" (%)" if m.key in ("adip_pct", "musc_pct") else ""), m.unit, m.dec)
             for m in METRICS if m.key not in VAR]
NV = {k: (n, u, d) for k, n, u, d in NORM_VARS}


# ------------------------------------------------------------------ estadísticos
def quantile(xs_sorted, p):
    n = len(xs_sorted)
    h = (n - 1) * p / 100
    lo = math.floor(h)
    return xs_sorted[lo] if lo + 1 >= n else xs_sorted[lo] + (h - lo) * (xs_sorted[lo + 1] - xs_sorted[lo])


def stats(values) -> dict | None:
    xs = sorted(float(x) for x in values if x is not None and math.isfinite(float(x)))
    n = len(xs)
    if not n:
        return None
    m = sum(xs) / n
    de = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else None
    asim = None
    if n > 2 and de:
        m2 = sum((x - m) ** 2 for x in xs) / n
        m3 = sum((x - m) ** 3 for x in xs) / n
        asim = (m3 / m2 ** 1.5) * math.sqrt(n * (n - 1)) / (n - 2) if m2 > 0 else None
    return {"n": n, "media": m, "de": de, "min": xs[0], "max": xs[-1], "asim": asim,
            "p": {str(p): quantile(xs, p) for p in PCTS} if n >= MIN_PCT else {}}


# ------------------------------------------------------------------ selección de sujetos
def _pasa(it, f) -> bool:
    if f.get("sexo") and it.get("sexo") != f["sexo"]:
        return False
    lo, hi = f.get("edad_min"), f.get("edad_max")
    if lo is not None or hi is not None:
        e = it.get("edad")
        if e is None:
            return False
        e = math.floor(e + 1e-9)
        if (lo is not None and e < lo) or (hi is not None and e > hi):
            return False
    for campo, vals in (f.get("campos") or {}).items():
        if not vals:
            continue
        acc = {CL.norm(v) for v in vals}
        if CL.norm((it.get("campos") or {}).get(campo, "")) not in acc:
            return False
    return True


def select(items, f) -> list:
    """items: [{id, sujeto, fecha (ISO o ''), sexo, edad, campos: {campo: valor}}] → uno por sujeto."""
    best = {}
    ultima = (f.get("sujeto") or "ultima") == "ultima"
    for it in items:
        if not _pasa(it, f):
            continue
        k = CL.norm(it.get("sujeto")) or it["id"]
        cur = best.get(k)
        key = (it.get("fecha") or "", it["id"])
        if cur is None or (key > cur[0] if ultima else key < cur[0]):
            best[k] = (key, it)
    return [v[1] for v in sorted(best.values(), key=lambda kv: kv[0])]


# ------------------------------------------------------------------ con evaluaciones de Anthropos
def item_of(ev, campos) -> dict:
    return {"id": ev.id, "sujeto": ev.name, "fecha": ev.date.isoformat() if ev.date else "", "sexo": ev.sex,
            "edad": ev.age, "campos": {c: CL.get(ev, c) for c in [CL.DISCIPLINA, *campos]}}


def values_of(ev, opt) -> dict:
    from .tracking import outcomes
    V = ev.V
    try:
        o = outcomes(V, ev.sex or None, ev.age, opt)
    except Exception:  # noqa: BLE001  sin sexo u otros datos: solo lo que se pueda calcular
        o = {}
    return {k: (V.get(k) if k in VAR else o.get(k)) for k in NV}


def evaluations_in(evals, grupo, campos=None) -> list:
    campos = campos if campos is not None else CL.campos(evals)
    by = {e.id: e for e in evals}
    return [by[it["id"]] for it in select([item_of(e, campos) for e in evals], grupo.get("filtro") or {})]


def describe(evs, opt) -> dict:
    vals = [values_of(e, opt) for e in evs]
    out = {}
    for k in NV:
        s = stats([v[k] for v in vals])
        if s:
            out[k] = s
    return out


def group_stats(grupo, evals, opt) -> tuple[dict, int]:
    """(estadísticos, n sujetos). Para grupos de literatura o importados, los guardados."""
    if grupo.get("origen") != "propia":
        st = grupo.get("stats") or {}
        return st, max((s.get("n") or 0 for s in st.values()), default=0)
    evs = evaluations_in(evals, grupo)
    return describe(evs, opt), len(evs)


def estado(n) -> str:
    if n < MIN_PCT:
        return "insuficiente"
    return "preliminar" if n < MIN_OK else "ok"


def resumen_filtro(f) -> str:
    parts = []
    if f.get("sexo"):
        parts.append({"F": "mujeres", "M": "hombres"}[f["sexo"]])
    lo, hi = f.get("edad_min"), f.get("edad_max")
    if lo is not None and hi is not None:
        parts.append(f"{lo}–{hi} años")
    elif lo is not None:
        parts.append(f"{lo} años o más")
    elif hi is not None:
        parts.append(f"hasta {hi} años")
    for c, vals in (f.get("campos") or {}).items():
        if vals:
            parts.append(f"{c}: " + " o ".join(v or "(sin valor)" for v in vals))
    parts.append("evaluación más reciente" if (f.get("sujeto") or "ultima") == "ultima" else "primera evaluación")
    return " · ".join(parts)


# ------------------------------------------------------------------ almacenamiento
def new_group(nombre, origen="propia", **kw) -> dict:
    now = dt.datetime.now().isoformat(timespec="seconds")
    g = {"id": uuid.uuid4().hex[:10], "nombre": nombre, "origen": origen, "creado": now, "actualizado": now}
    g.update(kw)
    if origen == "propia":
        g.setdefault("filtro", {"sexo": "", "edad_min": None, "edad_max": None, "campos": {}, "sujeto": "ultima"})
    return g


def load(path: Path | None = None) -> list[dict]:
    try:
        o = json.loads((path or FILE).read_text(encoding="utf-8"))
        return [g for g in o if isinstance(g, dict) and g.get("id")]
    except (OSError, ValueError):
        return []


def save(groups, path: Path | None = None):
    p = path or FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(groups, ensure_ascii=False, indent=1), encoding="utf-8")


def export_aggregates(groups, evals, opt) -> dict:
    """Solo estadísticos agregados: sirve para llevar las normas a otro equipo sin datos personales.
    Los grupos propios con menos de 10 sujetos no se exportan (sus extremos identificarían personas)."""
    out, omit = [], []
    for g in groups:
        st, n = group_stats(g, evals, opt)
        if g.get("origen") == "propia":
            if n < MIN_PCT:
                omit.append(g["nombre"])
                continue
            st = {k: {**s, "min": None, "max": None} for k, s in st.items()}
            g = {k: v for k, v in g.items() if k != "filtro"} | {
                "origen": "importada", "descripcion": resumen_filtro(g.get("filtro") or {}),
                "congelado": dt.date.today().isoformat()}
        out.append({**g, "stats": st})
    return {"app": "anthropos", "kind": "normas", "version": 1, "grupos": out, "omitidos": omit}


def import_aggregates(o, groups) -> tuple[list, int]:
    if not isinstance(o, dict) or o.get("kind") != "normas":
        raise ValueError("el archivo no es un archivo de normas de Anthropos")
    ids = {g["id"] for g in groups}
    add = [g for g in o.get("grupos", []) if isinstance(g, dict) and g.get("id") and g.get("stats")
           and g.get("origen") != "propia" and g["id"] not in ids]
    return groups + add, len(add)


# ------------------------------------------------------------------ plantilla de la literatura
HEAD_INFO = [("Nombre del grupo", "nombre"), ("Cita o fuente", "cita"), ("Sexo (F, M o vacío = ambos)", "sexo"),
             ("Edad mínima (años)", "edad_min"), ("Edad máxima (años)", "edad_max"),
             ("Descripción (disciplina, nivel, posición…)", "descripcion")]
TABLE_HEAD = ["Código", "Variable", "Unidad", "n", "Media", "DE"] + [f"P{p}" for p in PCTS]


def build_template(nombre="") -> bytes:
    import io

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Normas"
    ws.append([TEMPLATE_MARK, "No cambies esta celda ni la columna «Código»."])
    ws["A1"].font = Font(bold=True)
    for lab, key in HEAD_INFO:
        ws.append([lab, nombre if key == "nombre" else ""])
    ws.append([])
    ws.append(TABLE_HEAD)
    hr = ws.max_row
    for c in ws[hr]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="E8E6E1")
    for k, n, u, _ in NORM_VARS:
        ws.append([k, n, u])
    ws.freeze_panes = ws.cell(hr + 1, 4)
    for col, w in zip("ABCDEFGHIJKLM", [42, 34, 9, 7, 9, 9] + [8] * 7):
        ws.column_dimensions[col].width = w
    info = wb.create_sheet("Instrucciones")
    for line in [
        "Planilla de normas de la literatura · Anthropos",
        "",
        "1. Completa los datos del grupo (filas 2 a 7): nombre, cita completa, sexo, rango de edad y descripción.",
        "2. Para cada variable que informe el estudio escribe n, media y DE. Los percentiles son opcionales.",
        "3. Deja vacías las variables que el estudio no informa (no pongas 0).",
        "4. Usa las mismas unidades de la columna «Unidad» (pliegues en mm, perímetros en cm, masa en kg).",
        "5. Revisa dos veces los valores transcritos: Anthropos no puede detectar un error de copia.",
        "6. Carga la planilla en «Grupos de referencia» → «Importar normas de la literatura».",
    ]:
        info.append([line])
    info.column_dimensions["A"].width = 110
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _f(x):
    if x is None or (isinstance(x, str) and not x.strip()):
        return None
    try:
        return float(str(x).replace(",", "."))
    except ValueError:
        raise ValueError(f"valor no numérico: «{x}»") from None


def parse_rows(rows) -> tuple[dict, list[str]]:
    """Filas de la planilla → (grupo de literatura, advertencias). Lanza ValueError si no se puede usar."""
    rows = [list(r) + [None] * 13 for r in rows]
    if not rows or str(rows[0][0] or "").strip() != TEMPLATE_MARK:
        raise ValueError("no es la planilla de normas de Anthropos (falta la marca en A1)")
    info, warn = {}, []
    labels = {CL.norm(lab): key for lab, key in HEAD_INFO}
    hi = None
    for i, r in enumerate(rows[1:], 1):
        lab = CL.norm(r[0])
        if lab == CL.norm("Código"):
            hi = i
            break
        if lab in labels:
            info[labels[lab]] = r[1]
    if hi is None:
        raise ValueError("no se encontró la fila de encabezado «Código»")
    nombre = CL.clean(info.get("nombre"))
    if not nombre:
        raise ValueError("falta el nombre del grupo")
    sexo = str(info.get("sexo") or "").strip().upper()[:1]
    if sexo not in ("", "F", "M"):
        raise ValueError("el sexo debe ser F, M o vacío")
    stt = {}
    for r in rows[hi + 1:]:
        k = str(r[0] or "").strip()
        if not k:
            continue
        try:
            n, media, de = _f(r[3]), _f(r[4]), _f(r[5])
            pc = {str(p): _f(v) for p, v in zip(PCTS, r[6:13])}
        except ValueError as e:
            warn.append(f"{k}: {e}; se omite.")
            continue
        if media is None:
            continue
        if k not in NV:
            warn.append(f"Código desconocido «{k}»; se omite.")
            continue
        if de is None or de <= 0:
            warn.append(f"{NV[k][0]}: falta la DE (o no es positiva); se omite.")
            continue
        pc = {p: v for p, v in pc.items() if v is not None}
        vals = [pc[str(p)] for p in PCTS if str(p) in pc]
        if any(b < a for a, b in zip(vals, vals[1:])):
            warn.append(f"{NV[k][0]}: los percentiles no van en orden creciente; se omiten.")
            pc = {}
        if n is None:
            warn.append(f"{NV[k][0]}: sin n informado.")
        stt[k] = {"n": int(n) if n else None, "media": media, "de": de, "min": None, "max": None, "asim": None, "p": pc}
    if not stt:
        raise ValueError("ninguna variable tiene media y DE")
    edad = lambda x: int(_f(x)) if _f(x) is not None else None  # noqa: E731
    g = new_group(nombre, "literatura", cita=CL.clean(info.get("cita")), descripcion=CL.clean(info.get("descripcion")),
                  sexo=sexo, edad_min=edad(info.get("edad_min")), edad_max=edad(info.get("edad_max")), stats=stt)
    if not g["cita"]:
        warn.append("Sin cita: agrégala para poder informar la fuente de la norma.")
    return g, warn


def parse_template(data: bytes) -> tuple[dict, list[str]]:
    import io

    from openpyxl import load_workbook
    ws = load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
    return parse_rows(list(ws.iter_rows(values_only=True)))


# ------------------------------------------------------------------ comparación de un evaluado con su grupo
MIN_EMP = 30
DEFAULT_VARS = ["peso", "talla", "s6", "adip_pct", "adip_kg", "musc_pct", "musc_kg", "imo", "endo", "meso", "ecto",
                "imc", "cin", "bflex"]
BANDS = [  # (límite superior del percentil, código, flecha, texto)
    (5, "muy_bajo", "▼▼", "muy por debajo del grupo (< P5)"),
    (25, "bajo", "▼", "por debajo del rango central (P5–P25)"),
    (75, "central", "●", "en el rango central (P25–P75)"),
    (95, "alto", "▲", "por encima del rango central (P75–P95)"),
    (101, "muy_alto", "▲▲", "muy por encima del grupo (> P95)"),
]
METODO = {"empirico": "empírico (posición en la muestra, n ≥ 30)",
          "tabla": "interpolado en los percentiles del grupo",
          "normal": "estimado con la curva normal a partir de z"}


def _phi(z):
    return 50 * (1 + math.erf(z / math.sqrt(2)))


def band_of(pct):
    for hi, code, arrow, text in BANDS:
        if pct < hi:
            return code, arrow, text
    return BANDS[-1][1:]


def pct_from_table(x, p: dict):
    """Percentil interpolado entre los percentiles tabulados. Fuera del rango: ('<', p_min) o ('>', p_max)."""
    pts = sorted((float(k), v) for k, v in (p or {}).items() if v is not None)
    if len(pts) < 2:
        return None
    if x < pts[0][1]:
        return ("<", pts[0][0])
    if x > pts[-1][1]:
        return (">", pts[-1][0])
    eq = [q for q, v in pts if v == x]
    if eq:
        return sum(eq) / len(eq)
    for (q0, v0), (q1, v1) in zip(pts, pts[1:]):
        if v0 < x < v1:
            return q0 + (x - v0) / (v1 - v0) * (q1 - q0)
    return None


def compare_value(x, s: dict, raw=None) -> dict:
    """x frente a los estadísticos s (y la muestra cruda, si existe). Devuelve z, percentil, método y lectura."""
    out = {"valor": x, "media": s.get("media"), "de": s.get("de"), "n": s.get("n"), "z": None, "pct": None,
           "pct_txt": "", "metodo": None, "banda": None, "flecha": "", "lectura": "", "alertas": []}
    if x is None:
        return out
    if s.get("de"):
        out["z"] = (x - s["media"]) / s["de"]
    raw = [v for v in (raw or []) if v is not None]
    pct, fuera = None, None
    if len(raw) >= MIN_EMP:
        below = sum(v < x for v in raw)
        eq = sum(v == x for v in raw)
        pct, out["metodo"] = 100 * (below + 0.5 * eq) / len(raw), "empirico"
    else:
        t = pct_from_table(x, s.get("p"))
        if isinstance(t, tuple):
            fuera, out["metodo"] = t, "tabla"
        elif t is not None:
            pct, out["metodo"] = t, "tabla"
        elif out["z"] is not None:
            pct, out["metodo"] = _phi(out["z"]), "normal"
            if s.get("asim") is not None and abs(s["asim"]) > 1:
                out["alertas"].append("distribución asimétrica en el grupo: el percentil estimado con la curva "
                                      "normal puede no ser exacto")
    if fuera:
        sign, q = fuera
        out["pct_txt"] = f"< P{q:g}" if sign == "<" else f"> P{q:g}"
        code = "muy_bajo" if sign == "<" and q <= 5 else "bajo" if sign == "<" else "muy_alto" if q >= 95 else "alto"
        b = next(b for b in BANDS if b[1] == code)
        out["banda"], out["flecha"], out["lectura"] = b[1], b[2], b[3]
    elif pct is not None:
        pct = min(max(pct, 0.0), 100.0)
        out["pct"] = pct
        out["pct_txt"] = f"P{math.floor(pct + 0.5)}" if 1 <= pct <= 99 else ("< P1" if pct < 1 else "> P99")
        out["banda"], out["flecha"], out["lectura"] = band_of(pct)
    if (s.get("n") or 0) and s["n"] < MIN_OK:
        out["alertas"].append(f"grupo pequeño (n = {s['n']}): referencia preliminar")
    return out


def group_sample(grupo, evals, opt, excluir: str = "") -> tuple[dict, int, dict | None]:
    """(estadísticos, n, muestra cruda por variable). Grupos propios: sin el sujeto «excluir» (el evaluado)."""
    if grupo.get("origen") != "propia":
        st_, n = group_stats(grupo, evals, opt)
        return st_, n, None
    evs = [e for e in evaluations_in(evals, grupo) if not (excluir and CL.norm(e.name) == CL.norm(excluir))]
    vals = [values_of(e, opt) for e in evs]
    raw = {k: [v[k] for v in vals if v[k] is not None] for k in NV}
    return describe(evs, opt), len(evs), raw


def matches(ev, grupo, campos=None) -> list[str]:
    """Motivos por los que el evaluado no corresponde al grupo (vacío = corresponde)."""
    why = []
    if grupo.get("origen") == "propia":
        f = grupo.get("filtro") or {}
        it = item_of(ev, campos if campos is not None else list((f.get("campos") or {}).keys()))
        if f.get("sexo") and ev.sex != f["sexo"]:
            why.append("sexo distinto")
        if not _pasa({**it, "sexo": f.get("sexo") or it["sexo"]}, {**f, "campos": {}}):
            why.append("edad fuera del rango")
        for c, vals in (f.get("campos") or {}).items():
            if vals and CL.norm(CL.get(ev, c)) not in {CL.norm(v) for v in vals}:
                why.append(f"{c.lower()} distinta")
    else:
        if grupo.get("sexo") and ev.sex and ev.sex != grupo["sexo"]:
            why.append("sexo distinto")
        a = math.floor(ev.age + 1e-9) if ev.age is not None else None
        if a is not None and ((grupo.get("edad_min") is not None and a < grupo["edad_min"]) or
                              (grupo.get("edad_max") is not None and a > grupo["edad_max"])):
            why.append("edad fuera del rango")
    return why


def compare(ev, grupo, evals, opt, keys=None) -> dict:
    """Comparación completa del evaluado con un grupo."""
    st_, n, raw = group_sample(grupo, evals, opt, excluir=ev.name)
    mine = values_of(ev, opt)
    rows = []
    for k, name, unit, dec in NORM_VARS:
        if (keys is not None and k not in keys) or k not in st_ or mine.get(k) is None:
            continue
        r = compare_value(mine[k], st_[k], (raw or {}).get(k))
        rows.append({"key": k, "nombre": name, "unidad": unit, "dec": dec, **r})
    excl = grupo.get("origen") == "propia" and any(CL.norm(e.name) == CL.norm(ev.name)
                                                     for e in evaluations_in(evals, grupo))
    return {"grupo": grupo, "n": n, "rows": rows, "excluido": excl, "no_corresponde": matches(ev, grupo),
            "estado": estado(n)}


def describe_group(grupo) -> str:
    """Una línea que dice de dónde salen las normas del grupo."""
    if grupo.get("origen") == "propia":
        return "Base propia · " + resumen_filtro(grupo.get("filtro") or {})
    parts = [{"literatura": "Literatura", "importada": "Importado"}.get(grupo.get("origen"), "")]
    if grupo.get("descripcion"):
        parts.append(grupo["descripcion"])
    if grupo.get("cita"):
        parts.append("Fuente: " + grupo["cita"])
    if grupo.get("congelado"):
        parts.append(f"estadísticos del {grupo['congelado']}")
    return " · ".join(p for p in parts if p)


# ------------------------------------------------------------------ deportograma (radar)
RADAR_Z = 3.0


def _num(v, d):
    return f"{v:.{d}f}".replace(".", ",").replace("-", "−")


def radar_points(rows, escala="z", invertir=()) -> tuple[list, list]:
    """Puntos del deportograma: [{key, nombre, r, texto, recortado, invertido}] y variables omitidas.

    escala «z»: r = z (−3 a +3; se recorta en ±3 y se marca). Escala «pct»: r = percentil (0–100); si el valor
    cae fuera de los percentiles tabulados se dibuja en ese límite (P5 o P95) y el texto lo dice.
    «invertir»: claves cuyo eje se da vuelta, para que hacia afuera sea siempre lo favorable."""
    inv = set(invertir or ())
    pts, omit = [], []
    for r in rows:
        k, d = r["key"], r.get("dec", 1)
        val = f'{_num(r["valor"], d)}{(" " + r["unidad"]) if r.get("unidad") else ""}'
        if escala == "z":
            if r.get("z") is None:
                omit.append(r["nombre"])
                continue
            z = -r["z"] if k in inv else r["z"]
            rr = max(-RADAR_Z, min(RADAR_Z, z))
            pts.append({"key": k, "nombre": r["nombre"], "r": rr, "recortado": rr != z, "invertido": k in inv,
                        "texto": f'{val} · z {"+" if r["z"] > 0 else ""}{_num(r["z"], 2)}'})
        else:
            p = r.get("pct")
            fuera = False
            if p is None:
                t = r.get("pct_txt") or ""
                if t.startswith(("< P", "> P")):
                    p, fuera = float(t[3:]), True
                else:
                    omit.append(r["nombre"])
                    continue
            rr = 100 - p if k in inv else p
            pts.append({"key": k, "nombre": r["nombre"], "r": rr, "recortado": fuera, "invertido": k in inv,
                        "texto": f'{val} · {r.get("pct_txt") or ""}'})
    return pts, omit
