"""Fiabilidad test-retest del evaluador: error típico de Hopkins y cambio mínimo detectable.

Diseño del estudio
------------------
El evaluador mide a n sujetos (≥ 5; idealmente 10–20 o más) en 2 o más días distintos. Cada
día toma sus réplicas habituales (M1–M3); por día se usa el valor final. Así el error incluye
la variación biológica entre días y la del evaluador, que es lo que importa en el seguimiento.

Cálculo (Hopkins, 2000, Sports Med 30(1):1-15)
----------------------------------------------
* Error típico (TE): DE residual del ANOVA sujeto × día. Con 2 días equivale a
  TE = DE(día2 − día1) / √2. A diferencia del ETM de ISAK, √(Σd²/2n), no incluye el sesgo
  entre días (el cambio en la media), que se informa aparte.
* IC 90 % del TE: χ² con gl = (n−1)(k−1).
* TE como coeficiente de variación: el mismo cálculo sobre ln(x); CV = 100·(e^TE_ln − 1).
  Se usa en pliegues y sumatorias, cuyo error crece con el espesor (Hopkins lo recomienda).
* Cambio en la media (primer → último día) con IC 95 % (t, gl = n−1).
* CCI(3,1) de consistencia, a partir del mismo ANOVA.
* CMD95 = 1,96 · √2 · TE.

Formato de un estudio (JSON)
----------------------------
{"id", "fecha", "descripcion", "intervalo",
 "sujetos": [{"id": "S1", "sexo": "M", "edad": 21.0, "dias": [{clave: valor}, {clave: valor}]}]}
"""
from __future__ import annotations

import datetime as dt
import hashlib
import math

from . import engine as E
from .variables import ALL_KEYS, GROUPS, VAR, tol_of

Z95 = 1.959964
MIN_N = 5          # mínimo para estimar
GOOD_N = 10        # bajo esto, la estimación es preliminar (IC muy ancho)

# variables cuyo error es proporcional a su tamaño: TE en % por logaritmos
LOG_RAW_GROUPS = {"pl"}
LOG_DERIVED = {"s6", "s8", "adip_kg", "iam"}


# ------------------------------------------------------------------ cuantiles (sin scipy)
def _gammp(a: float, x: float) -> float:
    """Gamma incompleta regularizada P(a, x) (serie / fracción continua)."""
    if x <= 0:
        return 0.0
    gln = math.lgamma(a)
    if x < a + 1:
        ap, s, d = a, 1 / a, 1 / a
        for _ in range(500):
            ap += 1
            d *= x / ap
            s += d
            if abs(d) < abs(s) * 1e-14:
                break
        return s * math.exp(-x + a * math.log(x) - gln)
    b, c, d = x + 1 - a, 1e300, 1 / (x + 1 - a)
    h = d
    for i in range(1, 500):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        h *= d * c
        if abs(d * c - 1) < 1e-14:
            break
    return 1 - math.exp(-x + a * math.log(x) - gln) * h


def chi2_q(p: float, df: float) -> float:
    """Cuantil exacto de χ² (bisección sobre la función de distribución)."""
    lo, hi = 0.0, max(10.0, df * 10)
    for _ in range(200):
        mid = (lo + hi) / 2
        if _gammp(df / 2, mid / 2) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def t_q975(df: float) -> float:
    """Cuantil 0,975 de t de Student (expansión de Cornish-Fisher; error < 0,5 % para gl ≥ 3)."""
    z = Z95
    return (z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2)
            + (3 * z ** 7 + 19 * z ** 5 + 17 * z ** 3 - 15 * z) / (384 * df ** 3))


# ------------------------------------------------------------------ estadística
def _anova(Y):
    """ANOVA de dos vías sin réplica (sujeto × día). Y: n filas × k columnas, completas."""
    n, k = len(Y), len(Y[0])
    gm = sum(map(sum, Y)) / (n * k)
    sm = [sum(r) / k for r in Y]
    tm = [sum(Y[i][j] for i in range(n)) / n for j in range(k)]
    ss_e = sum((Y[i][j] - sm[i] - tm[j] + gm) ** 2 for i in range(n) for j in range(k))
    ss_s = k * sum((m - gm) ** 2 for m in sm)
    df_e, df_s = (n - 1) * (k - 1), n - 1
    ms_e = ss_e / df_e if df_e else float("nan")
    ms_s = ss_s / df_s if df_s else float("nan")
    return gm, tm, ms_e, ms_s, df_e


def typical_error(Y, log=False):
    """Estadísticos de fiabilidad para una variable. Y: lista de [día1, día2, …] por sujeto
    (se usan solo los sujetos con todos los días). Devuelve None si hay menos de 3 sujetos."""
    Y = [[float(x) for x in r] for r in Y if r and all(E.isf(x) for x in r)]
    if len(Y) < 3 or len(Y[0]) < 2:
        return None
    k = min(len(r) for r in Y)
    Y = [r[:k] for r in Y]
    n = len(Y)
    gm, tm, ms_e, ms_s, df_e = _anova(Y)
    te = math.sqrt(ms_e)
    lo = te * math.sqrt(df_e / chi2_q(0.95, df_e))
    hi = te * math.sqrt(df_e / chi2_q(0.05, df_e))
    icc = (ms_s - ms_e) / (ms_s + (k - 1) * ms_e) if ms_s + (k - 1) * ms_e > 0 else None
    d = [r[-1] - r[0] for r in Y]
    md = sum(d) / n
    sdd = math.sqrt(sum((x - md) ** 2 for x in d) / (n - 1))
    half = t_q975(n - 1) * sdd / math.sqrt(n)
    # ETM de ISAK con los mismos datos (para comparar; incluye el sesgo)
    tem_isak = math.sqrt(sum(x * x for x in d) / (2 * n)) if k == 2 else None
    cv = cv_lo = cv_hi = None
    if all(x > 0 for r in Y for x in r):
        _, _, ms_el, _, _ = _anova([[math.log(x) for x in r] for r in Y])
        tl = math.sqrt(ms_el)
        f = lambda v: 100 * (math.exp(v) - 1)  # noqa: E731
        cv = f(tl)
        cv_lo, cv_hi = f(tl * math.sqrt(df_e / chi2_q(0.95, df_e))), f(tl * math.sqrt(df_e / chi2_q(0.05, df_e)))
    te_pct = te / gm * 100 if gm else None
    use_log = bool(log and cv is not None)
    pct = cv if use_log else te_pct
    out = {"n": n, "k": k, "media": gm, "medias_dia": tm, "te": te, "te_lo": lo, "te_hi": hi,
           "te_pct": te_pct, "cv": cv, "cv_lo": cv_lo, "cv_hi": cv_hi, "log": use_log, "pct": pct,
           "sesgo": md, "sesgo_lo": md - half, "sesgo_hi": md + half, "icc": icc, "tem_isak": tem_isak,
           "cmd": Z95 * math.sqrt(2) * te, "cmd_pct": Z95 * math.sqrt(2) * pct if pct is not None else None}
    # sesgo sistemático: el IC del cambio en la media excluye 0 y es mayor que la mitad del TE
    out["sesgo_relevante"] = (md - half > 0 or md + half < 0) and abs(md) > 0.5 * te
    out["preliminar"] = n < GOOD_N
    return out


# ------------------------------------------------------------------ análisis de un estudio
def _subject_days(study):
    return [s for s in study.get("sujetos", []) if len(s.get("dias") or []) >= 2]


def analyze(study: dict, opt=None, tol_level="n2"):
    """Resultados por variable bruta y por métrica derivada (TE directo sobre la métrica)."""
    from .tracking import METRIC, outcomes   # import tardío: tracking importa este módulo
    from .model import Options
    opt = opt or Options(tol_level=tol_level)
    subs = _subject_days(study)
    raw = {}
    for k in ALL_KEYS:
        Y = [[(d or {}).get(k) for d in s["dias"]] for s in subs]
        r = typical_error(Y, log=VAR[k].group in LOG_RAW_GROUPS)
        if r:
            r["tol"] = tol_of(k, tol_level)
            r["supera_tol"] = r["pct"] is not None and r["pct"] > r["tol"]
            raw[k] = r
    derived = {}
    per_day = []
    for s in subs:
        sex, age = s.get("sexo") or "", s.get("edad")
        per_day.append([outcomes({k: (d or {}).get(k) for k in ALL_KEYS}, sex, age, opt) if sex else {}
                        for d in s["dias"]])
    for m in METRIC:
        Y = [[o.get(m) for o in days] for days in per_day]
        r = typical_error(Y, log=m in LOG_DERIVED)
        if r:
            derived[m] = r
    n_all = len(subs)
    return {"n": n_all, "k": max((len(s["dias"]) for s in subs), default=0), "raw": raw, "derived": derived}


def summary_label(evaluator: dict, study: dict, res: dict | None = None) -> str:
    n = (res or {}).get("n") or len(_subject_days(study))
    return f"error típico (Hopkins) · {evaluator.get('nombre', 'evaluador')} · n = {n} · {study.get('fecha', '')}"


# ------------------------------------------------------------------ construir un estudio
def new_id(*parts) -> str:
    return hashlib.sha1(("|".join(map(str, parts)) + dt.datetime.now().isoformat()).encode()).hexdigest()[:8]


def from_evaluations(evals, max_days=14, evaluator=""):
    """Arma un estudio test-retest con las evaluaciones de la base: para cada persona, las dos
    primeras evaluaciones separadas por 1 a max_days días (mismo evaluador, si se indica)."""
    from .store import athlete_key
    by = {}
    for e in evals:
        if not e.date or (evaluator and e.evaluator and athlete_key(e.evaluator) != athlete_key(evaluator)):
            continue
        by.setdefault(athlete_key(e.name), []).append(e)
    subs = []
    for key, es in sorted(by.items()):
        es.sort(key=lambda e: e.date)
        pair = next(((a, b) for i, a in enumerate(es) for b in es[i + 1:]
                     if 1 <= (b.date - a.date).days <= max_days), None)
        if not pair:
            continue
        a, b = pair
        subs.append({"id": a.name or key, "sexo": a.sex, "edad": a.age,
                     "fechas": [a.date.isoformat(), b.date.isoformat()],
                     "dias": [{k: v for k, v in a.V.items() if v is not None},
                              {k: v for k, v in b.V.items() if v is not None}]})
    return subs


def group_keys():
    return [(g["id"], g["name"], [k for k, *_ in g["vars"]]) for g in GROUPS]


# ------------------------------------------------------------------ planilla maestra (xlsx)
TEMPLATE_MARK = "ANTHROPOS-TEST-RETEST v1"


def template_columns(keys, days=2, reps=2):
    """Códigos de columna: sujeto, sexo, nacimiento, edad, fecha de cada día y cada medida.
    Con una réplica: «tri_d1»; con varias: «tri_d1_m1», «tri_d1_m2», …"""
    cols = ["sujeto", "sexo", "nacimiento", "edad"] + [f"fecha_d{d}" for d in range(1, days + 1)]
    for k in keys:
        for d in range(1, days + 1):
            cols += [f"{k}_d{d}"] if reps == 1 else [f"{k}_d{d}_m{r}" for r in range(1, reps + 1)]
    return cols


def _label(code):
    fixed = {"sujeto": "Sujeto (nombre o código)", "sexo": "Sexo (M/F)", "nacimiento": "Fecha de nacimiento",
             "edad": "Edad (años; si no hay fecha de nacimiento)"}
    if code in fixed:
        return fixed[code]
    if code.startswith("fecha_d"):
        return f"Fecha del día {code[7:]}"
    k, rest = code.split("_d", 1) if "_d" in code and code.split("_d", 1)[0] in VAR else (code, "")
    d, _, m = rest.partition("_m")
    return f"{VAR[k].name} ({VAR[k].unit}) · día {d}" + (f" · M{m}" if m else "")


def build_template(keys, days=2, reps=2, n=20, evaluator="", note="") -> bytes:
    """Planilla maestra para el estudio test-retest (xlsx). Fila 1: marca; fila 2: códigos (no editar);
    fila 3: nombres legibles; desde la fila 4, un sujeto por fila."""
    import io

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    keys = [k for k in VAR if k in set(keys)]
    cols = template_columns(keys, days, reps)
    wb = Workbook()
    ws = wb.active
    ws.title = "Test-retest"
    ws.append([TEMPLATE_MARK, f"{days} días · {reps} medida(s) por día", evaluator or ""])
    ws.append(cols)
    ws.append([_label(c) for c in cols])
    for i in range(n):
        ws.append([f"S{i + 1}"] + [None] * (len(cols) - 1))
    head = PatternFill("solid", fgColor="E8EEF7")
    for c in ws[2]:
        c.font = Font(color="8A8984", size=9)
    for c in ws[3]:
        c.font, c.fill = Font(bold=True), head
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[3].height = 48
    ws.freeze_panes = "B4"
    for j, c in enumerate(cols, start=1):
        ws.column_dimensions[ws.cell(2, j).column_letter].width = 16 if j <= 4 + days else 12
    dv = DataValidation(type="list", formula1='"M,F"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"B4:B{n + 3}")
    info = wb.create_sheet("Instrucciones")
    for line in [
        "Planilla maestra · estudio test-retest de Anthropos",
        "",
        f"1. Mide a cada sujeto en {days} días distintos (idealmente 10–20 sujetos o más; mínimo 5).",
        f"2. Anota {reps} medida(s) por variable cada día" + (": el valor del día es la media de 2 o la mediana de 3."
                                                            if reps > 1 else "."),
        "3. Sexo (M/F) y fecha de nacimiento o edad permiten calcular el error típico de Σ6, masas de Kerr y somatotipo.",
        "4. No cambies la fila 2 (códigos de columna). Puedes agregar filas de sujetos al final.",
        "5. En Anthropos: Evaluadores · fiabilidad → Nuevo estudio → Cargar la planilla completada.",
        "",
        "Unidades: masa en kg; tallas, perímetros, diámetros y longitudes en cm; pliegues en mm.",
        note,
    ]:
        info.append([line])
    info.column_dimensions["A"].width = 110
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _num(v):
    if v is None or v == "":
        return None
    try:
        f = float(str(v).replace(",", ".").strip())
        return f if math.isfinite(f) else None
    except ValueError:
        return None


def _date(v):
    if v is None or v == "":
        return None
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def parse_rows(rows) -> tuple[list[dict], list[str]]:
    """Sujetos del estudio desde las filas de la planilla (también acepta el formato «tri_d1» antiguo).
    Devuelve (sujetos, avisos). El valor de cada día es el valor final ISAK de sus réplicas."""
    rows = [list(r) for r in rows if r is not None]
    hi = next((i for i, r in enumerate(rows) if any(isinstance(c, str) and "_d" in c and c.split("_d", 1)[0] in VAR
                                                      for c in r)), None)
    if hi is None:
        return [], ["No encuentro la fila de códigos (sujeto, sexo, tri_d1_m1, …). Usa la planilla maestra."]
    H = [str(c or "").strip() for c in rows[hi]]
    idx = {c.lower(): i for i, c in enumerate(H)}
    meas = []
    for i, c in enumerate(H):
        k, _, rest = c.partition("_d")
        if k in VAR and rest:
            d, _, m = rest.partition("_m")
            if d.isdigit():
                meas.append((i, k, int(d) - 1, int(m) - 1 if m.isdigit() else 0))
    subs, warns = [], []
    for ri, r in enumerate(rows[hi + 1:], start=hi + 2):
        r = r + [None] * (len(H) - len(r))
        if r and isinstance(r[0], str) and not _num(r[0]) and r[0].startswith(("Sujeto", "Masa", "Estatura")):
            continue                                   # fila de nombres legibles
        reps = {}
        for i, k, d, m in meas:
            v = _num(r[i])
            if v is not None:
                reps.setdefault(d, {}).setdefault(k, [None, None, None])[m] = v
        days = [{k: E.final_value(v) for k, v in reps.get(d, {}).items()} for d in range(max(reps) + 1)] if reps else []
        if sum(1 for d in days if d) < 2:
            continue
        sx = str(r[idx["sexo"]] if "sexo" in idx else "").strip().upper()[:1]
        birth = _date(r[idx["nacimiento"]]) if "nacimiento" in idx else None
        d1 = _date(r[idx["fecha_d1"]]) if "fecha_d1" in idx else None
        age = E.age_of(birth, d1) if birth and d1 else _num(r[idx["edad"]]) if "edad" in idx else None
        name = str(r[idx["sujeto"]] if "sujeto" in idx and r[idx["sujeto"]] not in (None, "") else f"S{len(subs) + 1}")
        fechas = [str(_date(r[idx[f"fecha_d{d + 1}"]])) if f"fecha_d{d + 1}" in idx and _date(r[idx[f"fecha_d{d + 1}"]])
                  else "" for d in range(len(days))]
        if len([f for f in fechas if f]) >= 2 and len(set(f for f in fechas if f)) < len([f for f in fechas if f]):
            warns.append(f"Fila {ri} ({name}): dos días con la misma fecha; el test-retest pide días distintos.")
        subs.append({"id": name, "sexo": sx if sx in ("M", "F") else "", "edad": age,
                     "fechas": fechas, "dias": [d or {} for d in days]})
    if not subs:
        warns.append("La planilla no tiene sujetos con datos en dos días.")
    return subs, warns


def parse_template(data: bytes) -> tuple[list[dict], list[str]]:
    """Lee la planilla maestra (.xlsx) o un CSV con los mismos códigos de columna."""
    import io
    try:
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        rows = list(wb.worksheets[0].iter_rows(values_only=True))
    except Exception:  # noqa: BLE001  — CSV o texto pegado
        import csv
        text = data.decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(text), delimiter=";" if text.count(";") > text.count(",") else ","))
    return parse_rows(rows)
