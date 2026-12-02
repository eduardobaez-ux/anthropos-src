"""Seguimiento longitudinal: series por variable, error de medida y cambio mínimo detectable.

Error de medida
---------------
Cada medida bruta tiene un ETM (error técnico de medición). Para variables derivadas
(Σ6, masa adiposa, % adiposo, masa muscular, somatotipo, índices) el ETM se propaga por
simulación de Monte Carlo: se perturba cada medida con N(0, ETM) y se recalcula todo.
La DE de cada resultado simulado es su ETM propagado.

Cambio mínimo detectable al 95 % (CMD95) = 1,96 × √2 × ETM.
Un cambio entre dos evaluaciones mayor que el CMD95 se considera real (supera el error
de medida); si no, queda «dentro del error».

Fuente del error por variable (en orden):
  1. error típico de Hopkins del estudio test-retest del evaluador (pfk.reliability);
     si el estudio permite calcular la métrica derivada (Σ6, masa muscular…), su CMD se toma
     directamente de ese error típico, sin propagar;
  2. ETM ingresado a mano por el usuario, en %;
  3. ETM agrupado de las réplicas M1–M3 de las evaluaciones cargadas (≥ 2 sujetos/sesiones con réplica);
  4. masa corporal, estatura, talla sentado y envergadura: valor por defecto (0,2–0,3 %);
  5. resto: tolerancia ISAK del nivel elegido (pliegues 5 %, otras 1 % en niveles 2–4) — conservador.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import engine as E
from .model import Evaluation, Options
from .variables import ALL_KEYS, VAR, tol_of

Z95 = 1.959964


@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    unit: str
    dec: int
    group: str   # grasa | musculo | estructura | soma | basicas


def _comp(K, k, f="kg"):
    return K["by"][k][f] if K.get("ok") else None


def _idx(I, k):
    return next((x["v"] for x in I if x["k"] == k), None)


def _sum(V, keys):
    vals = [V.get(k) for k in keys]
    return sum(vals) if all(E.isf(v) for v in vals) else None


S6 = ["tri", "sub", "supra", "abd", "mus_p", "pan_p"]
S8 = ["tri", "sub", "bic", "cres", "supra", "abd", "mus_p", "pan_p"]

# Métricas de seguimiento: (clave, etiqueta, unidad, decimales, grupo) y cómo obtenerlas.
METRICS = [
    Metric("peso", "Masa corporal", "kg", 1, "basicas"),
    Metric("s6", "Σ 6 pliegues", "mm", 1, "grasa"),
    Metric("s8", "Σ 8 pliegues", "mm", 1, "grasa"),
    Metric("adip_kg", "Masa adiposa", "kg", 2, "grasa"),
    Metric("adip_pct", "Masa adiposa", "%", 1, "grasa"),
    Metric("pct_yuhC", "% grasa (Yuhasz-Carter)", "%", 1, "grasa"),
    Metric("musc_kg", "Masa muscular", "kg", 2, "musculo"),
    Metric("musc_pct", "Masa muscular", "%", 1, "musculo"),
    Metric("imo", "Índice músculo/óseo", "", 2, "musculo"),
    Metric("iam", "Índice adiposo/muscular", "", 3, "grasa"),
    Metric("osea_kg", "Masa ósea", "kg", 2, "estructura"),
    Metric("resid_kg", "Masa residual", "kg", 2, "estructura"),
    Metric("piel_kg", "Masa de piel", "kg", 2, "estructura"),
    Metric("imc", "IMC", "kg·m⁻²", 1, "basicas"),
    Metric("endo", "Endomorfia", "", 2, "soma"),
    Metric("meso", "Mesomorfia", "", 2, "soma"),
    Metric("ecto", "Ectomorfia", "", 2, "soma"),
    Metric("cin", "Perímetro de cintura", "cm", 1, "basicas"),
    Metric("ict", "Índice cintura/estatura", "", 3, "basicas"),
    Metric("bflex", "Brazo flexionado", "cm", 1, "musculo"),
]
METRIC = {m.key: m for m in METRICS}
DEFAULT_PANEL = ["s6", "adip_pct", "adip_kg", "pct_yuhC", "musc_kg", "musc_pct", "peso", "imo", "cin", "ict",
                 "endo", "meso", "ecto"]


def outcomes(V, sex, age, opt: Options):
    """Valores de todas las métricas para un conjunto de valores finales V."""
    K = E.kerr(V, sex, age, ajustar=opt.adjust)
    S = E.somatotype(V)
    I = E.indices(V, K, S)
    yc = None
    if sex and E.isf(V.get("peso")):
        s6 = _sum(V, S6)
        if s6 is not None:
            yc = 0.1051 * s6 + 2.585 if sex == "M" else 0.1548 * s6 + 3.580
    return {
        "peso": V.get("peso"), "s6": _sum(V, S6), "s8": _sum(V, S8),
        "adip_kg": _comp(K, "adip"), "adip_pct": _comp(K, "adip", "pctPeso"),
        "pct_yuhC": yc,
        "musc_kg": _comp(K, "musc"), "musc_pct": _comp(K, "musc", "pctPeso"),
        "osea_kg": _comp(K, "osea"), "resid_kg": _comp(K, "resid"), "piel_kg": _comp(K, "piel"),
        "imo": _idx(I, "imo"), "iam": _idx(I, "iam"), "imc": _idx(I, "imc"),
        "endo": S["endo"] if S["ok"] else None, "meso": S["meso"] if S["ok"] else None,
        "ecto": S["ecto"] if S["ok"] else None,
        "cin": V.get("cin"), "ict": _idx(I, "ict"), "bflex": V.get("bflex"),
    }


# ------------------------------------------------------------------ ETM por variable
# Medidas básicas que suelen tomarse una sola vez: la tolerancia ISAK del 1 % sobrestima
# su error (1 % de 60 kg = 0,6 kg). Valores por defecto conservadores, editables en la app.
BASIC_DEFAULT = {"peso": 0.2, "talla": 0.2, "sentado": 0.3, "env": 0.3}


def tem_table(evals: list[Evaluation], tol_level="n2", user_tem_pct: dict | None = None,
              reliability: dict | None = None) -> pd.DataFrame:
    """Error (%) por variable bruta y su fuente. reliability: {"raw": {...}, "label": str} de
    pfk.reliability.analyze."""
    user_tem_pct = user_tem_pct or {}
    rel_raw = (reliability or {}).get("raw") or {}
    rel_label = (reliability or {}).get("label") or "estudio test-retest"
    rows = []
    for k in ALL_KEYS:
        reps = [ev.M.get(k) or [] for ev in evals]
        g = E.tem_group(reps)
        r = rel_raw.get(k)
        # «aplicable»: umbral propio del evaluador o de estas evaluaciones (no un valor genérico)
        if r and r.get("pct") is not None and r["n"] >= 5:
            pct, src, ap = float(r["pct"]), rel_label + (" (CV log)" if r.get("log") else ""), True
        elif k in user_tem_pct and user_tem_pct[k]:
            pct, src, ap = float(user_tem_pct[k]), "ETM manual (réplicas intrasesión)", True
        elif g and g["n"] >= 2 and g["temPct"] is not None:
            pct, src, ap = g["temPct"], f"réplicas M1–M3 ({g['n']} sesiones)", True
        elif k in BASIC_DEFAULT:
            pct, src, ap = BASIC_DEFAULT[k], "valor por defecto", False
        else:
            pct, src, ap = tol_of(k, tol_level), "tolerancia ISAK", False
        rows.append({"key": k, "variable": VAR[k].name, "grupo": VAR[k].group, "unidad": VAR[k].unit,
                     "etm_pct": pct, "fuente": src, "aplicable": ap, "tolerancia": tol_of(k, tol_level),
                     "sesiones_con_replica": g["n"] if g else 0})
    return pd.DataFrame(rows).set_index("key")


def propagate(ev: Evaluation, tem_pct: dict, opt: Options, n=1500, seed=7):
    """ETM propagado de cada métrica por Monte Carlo."""
    rng = np.random.default_rng(seed)
    V0 = ev.V
    keys = [k for k in ALL_KEYS if E.isf(V0.get(k))]
    sd = np.array([V0[k] * tem_pct.get(k, 0) / 100 for k in keys])
    draws = rng.standard_normal((n, len(keys))) * sd + np.array([V0[k] for k in keys])
    acc = {m.key: [] for m in METRICS}
    age = ev.age
    for row in draws:
        V = dict(V0)
        V.update(zip(keys, row.tolist()))
        o = outcomes(V, ev.sex, age, opt)
        for k, v in o.items():
            if v is not None:
                acc[k].append(v)
    return {k: (float(np.std(v, ddof=1)) if len(v) > 10 else None) for k, v in acc.items()}


# ------------------------------------------------------------------ serie longitudinal
@dataclass
class Tracking:
    evals: list
    values: pd.DataFrame      # filas = evaluación (fecha), columnas = métricas
    tem: pd.DataFrame         # ETM propagado por métrica (filas = evaluación)
    mdc: pd.Series            # CMD95 por métrica (NaN si el CMD está desactivado)
    tem_raw: pd.DataFrame     # ETM % por variable bruta
    raw: pd.DataFrame         # valores finales de variables brutas por evaluación
    cmd_on: bool = True
    mdc_src: dict = None      # métrica -> «error típico directo» | «propagado (Monte Carlo)»
    rel_label: str = ""       # estudio de fiabilidad usado («» = ninguno)

    def changes(self, ref="prev"):
        """Tabla de cambios por métrica: Δ, Δ%, CMD95 y si el cambio es real."""
        out = []
        v = self.values
        for m in METRICS:
            if m.key not in v or v[m.key].isna().all():
                continue
            s = v[m.key]
            for i in range(1, len(s)):
                j = i - 1 if ref == "prev" else 0
                a, b = s.iloc[j], s.iloc[i]
                if pd.isna(a) or pd.isna(b):
                    continue
                d = b - a
                mdc = self.mdc.get(m.key)
                real = None if mdc is None or pd.isna(mdc) else abs(d) > mdc
                out.append({"metrica": m.key, "variable": m.label + (f" ({m.unit})" if m.unit else ""),
                            "desde": s.index[j], "hasta": s.index[i], "inicial": a, "final": b, "delta": d,
                            "delta_pct": d / a * 100 if a else None, "cmd95": mdc, "real": real,
                            "dec": m.dec})
        return pd.DataFrame(out)

    def raw_changes(self, keys=None):
        """Cambio primera → última evaluación por variable bruta, con su CMD95."""
        keys = keys or list(self.raw.columns)
        rows = []
        for k in keys:
            s = self.raw[k].dropna()
            if len(s) < 2:
                continue
            a, b = s.iloc[0], s.iloc[-1]
            mdc = Z95 * math.sqrt(2) * self.tem_raw.loc[k, "etm_pct"] / 100 * (a + b) / 2 if self.cmd_on else None
            rows.append({"key": k, "variable": VAR[k].name, "unidad": VAR[k].unit, "inicial": a, "final": b,
                         "delta": b - a, "cmd95": mdc, "real": None if mdc is None else abs(b - a) > mdc})
        return pd.DataFrame(rows)


# ------------------------------------------------------------------ mapa corporal (pliegues y perímetros)
SITE_TEXT = {"aumento": "Aumento que supera el CMD95", "disminucion": "Disminución que supera el CMD95",
             "no_supera": "No supera el CMD95", "no_disponible": "CMD95 no disponible"}
SITE_SHORT = {"aumento": "supera el CMD95", "disminucion": "supera el CMD95",
              "no_supera": "no supera el CMD95", "no_disponible": "CMD95 no disponible"}


def site_changes(T: "Tracking", keys=None, ref: str = "prev", side: str = "derecho") -> list[dict]:
    """Valor anterior, actual y cambio de cada pliegue y perímetro del mapa corporal.

    ref = «prev»: evaluación anterior a la última con ese sitio medido; «first»: la primera.
    El CMD95 de una medida bruta es 1,96·√2·error%·media(anterior, actual). Solo se usa si el umbral es
    aplicable al evaluador y a estas evaluaciones (estudio test-retest, ETM manual o réplicas); si el
    error viene de un valor genérico (tolerancia ISAK), el estado es «CMD95 no disponible».
    Con el CMD desactivado, estado = None y solo se informan los valores y su diferencia.
    """
    from .bodymap import SITES
    keys = [k for k in (keys or list(SITES)) if k in SITES and k in T.raw]
    out = []
    for k in keys:
        s = T.raw[k].dropna()
        if len(s) < 2:
            continue
        b, db = float(s.iloc[-1]), s.index[-1]
        a, da = (float(s.iloc[-2]), s.index[-2]) if ref == "prev" else (float(s.iloc[0]), s.index[0])
        d = b - a
        cmd = estado = None
        if T.cmd_on:
            t = T.tem_raw.loc[k]
            if bool(t.get("aplicable", False)):
                cmd = Z95 * math.sqrt(2) * float(t["etm_pct"]) / 100 * (a + b) / 2
                estado = ("aumento" if d > 0 else "disminucion") if abs(d) > cmd else "no_supera"
            else:
                estado = "no_disponible"
        tipo, vista, lado = SITES[k]
        dec = 1
        out.append({"key": k, "nombre": VAR[k].name, "tipo": tipo, "unidad": VAR[k].unit, "dec": dec,
                    "vista": f"{vista} · {'línea media' if lado == 'centro' else 'lado ' + side}",
                    "anterior": a, "actual": b, "fecha_anterior": da, "fecha_actual": db, "delta": d,
                    "cmd95": cmd, "fuente_cmd": str(T.tem_raw.loc[k, "fuente"]) if cmd is not None else "",
                    "estado": estado, "texto": SITE_TEXT.get(estado, ""), "corto": SITE_SHORT.get(estado, "")})
    return out


def build_tracking(evals: list[Evaluation], opt: Options | None = None, user_tem_pct=None, n_mc=1500,
                   reliability: dict | None = None, cmd_on: bool = True) -> Tracking:
    """reliability: resultado de pfk.reliability.analyze más «label» (estudio del evaluador).
    cmd_on=False: no se calcula el CMD (los cambios se muestran sin interpretar)."""
    opt = opt or Options()
    evals = sorted([e for e in evals if e.date], key=lambda e: e.date)
    idx = pd.Index([e.date for e in evals], name="fecha")
    values = pd.DataFrame([outcomes(e.V, e.sex, e.age, opt) for e in evals], index=idx).astype(float)
    raw = pd.DataFrame([e.V for e in evals], index=idx).astype(float)
    tt = tem_table(evals, opt.tol_level, user_tem_pct, reliability)
    tem_pct = tt["etm_pct"].to_dict()
    tem = pd.DataFrame([propagate(e, tem_pct, opt, n=n_mc) for e in evals], index=idx).astype(float)
    mdc = Z95 * math.sqrt(2) * tem.mean(axis=0, skipna=True)
    src = {k: "propagado (Monte Carlo)" for k in mdc.index if not pd.isna(mdc[k])}
    for k, r in ((reliability or {}).get("derived") or {}).items():
        if k not in values or values[k].isna().all() or r["n"] < 5:
            continue
        if r.get("log") and r.get("pct") is not None:   # error proporcional: CV × valor medio de la serie
            mdc[k] = Z95 * math.sqrt(2) * r["pct"] / 100 * float(values[k].mean(skipna=True))
        else:
            mdc[k] = r["cmd"]
        src[k] = "error típico directo del estudio test-retest"
    if not cmd_on:
        mdc = mdc * float("nan")
        src = {}
    return Tracking(evals, values, tem, mdc, tt, raw, cmd_on=cmd_on, mdc_src=src,
                    rel_label=(reliability or {}).get("label", "") if cmd_on else "")
