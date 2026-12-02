"""Motor de cálculo cineantropométrico.

Traducción fiel del motor JavaScript de la «Calculadora cineantropométrica» (ANTRO),
que a su vez se basa en la Planilla de Fraccionamiento Kineantropométrico
(PFK, E. Báez San Martín, 2008). Las pruebas en tests/ comparan este módulo con el
motor JS original, ejecutado con node, para garantizar resultados idénticos.

Todas las funciones reciben V: dict {clave: valor final} (None = sin dato).
"""
from __future__ import annotations

import math
from statistics import median as _median

from .variables import GROUPS, PH_H, PH_SIT, VAR


def isf(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _mean(a):
    return sum(a) / len(a)


# ---------------------------------------------------------------- réplicas y ETM
def final_value(m):
    """Valor final ISAK: mediana con 3 medidas, media con 2."""
    v = [x for x in (m or []) if isf(x)]
    if not v:
        return None
    return _median(v[:3]) if len(v) >= 3 else _mean(v)


def replicate(m, tol_pct):
    m = list(m or []) + [None] * 3
    v = [x for x in m[:3] if isf(x)]
    out = {"n": len(v), "final": final_value(m[:3]), "diffPct": None, "tem": None,
           "temPct": None, "needThird": False}
    if isf(m[0]) and isf(m[1]):
        mm = (m[0] + m[1]) / 2
        out["diffPct"] = abs(m[0] - m[1]) / mm * 100 if mm else 0
        out["needThird"] = out["diffPct"] > tol_pct and not isf(m[2])
    if len(v) >= 2:
        mu = _mean(v)
        sd = math.sqrt(sum((x - mu) ** 2 for x in v) / (len(v) - 1))
        out["tem"] = sd
        out["temPct"] = sd / mu * 100 if mu else None
    return out


def tem_group(rows):
    """ETM de un grupo de sujetos con 2 o 3 medidas cada uno (DE intrasujeto agrupada;
    Perini et al., 2005). rows: lista de listas de réplicas."""
    R = [[x for x in r if isf(x)] for r in rows]
    R = [r for r in R if len(r) >= 2]
    if not R:
        return None
    ss = df = 0.0
    allv = []
    for r in R:
        mu = _mean(r)
        for x in r:
            ss += (x - mu) ** 2
            allv.append(x)
        df += len(r) - 1
    tem = math.sqrt(ss / df)
    gm = _mean(allv)
    sd_tot = math.sqrt(sum((x - gm) ** 2 for x in allv) / (len(allv) - 1)) if len(allv) > 1 else 0
    rel = 1 - tem * tem / (sd_tot * sd_tot) if sd_tot > 0 else None
    return {"n": len(R), "k": max(len(r) for r in R), "tem": tem,
            "temPct": tem / gm * 100 if gm else None, "mean": gm, "R": rel}


# ---------------------------------------------------------------- utilidades
def need(V, keys):
    return [k for k in keys if not isf(V.get(k))]


def age_of(birth, eval_date):
    if birth is None or eval_date is None:
        return None
    a = (eval_date - birth).days / 365.25
    return a if 0 < a < 120 else None


def bsa(peso, talla, sexo, edad):
    """Superficie corporal con las constantes de Kerr (1988)."""
    if not isf(peso) or not isf(talla):
        return None
    c = 70.691 if isf(edad) and edad <= 12 else 68.308 if sexo == "M" else 73.704
    return c * peso ** 0.425 * talla ** 0.725 / 10000


# ---------------------------------------------------------------- Kerr (1988)
KERR_NEEDS = ["peso", "talla", "sentado", "tri", "sub", "supra", "abd", "mus_p", "pan_p", "cab",
              "brel", "ant", "tor", "cin", "mmax", "pan", "tort", "torap", "biac", "biil", "hum", "fem"]

COMP_NAMES = {"adip": "Masa adiposa", "musc": "Masa muscular", "osea": "Masa ósea",
              "resid": "Masa residual", "piel": "Masa de piel"}


def kerr(V, sexo, edad=None, ajustar=False):
    miss = need(V, KERR_NEEDS)
    if not sexo:
        miss.append("sexo")
    if miss:
        return {"ok": False, "missing": miss}
    PI = math.pi
    H = V["talla"]
    k = PH_H / H
    k3 = k ** 3
    S = bsa(V["peso"], H, sexo, edad)
    thick = 2.07 if sexo == "M" else 1.96
    piel = S * thick * 1.05
    s6 = V["tri"] + V["sub"] + V["supra"] + V["abd"] + V["mus_p"] + V["pan_p"]
    zA = (s6 * k - 116.41) / 34.79
    adip = (zA * 5.85 + 25.6) / k3
    corr = {"brazo": V["brel"] - PI * V["tri"] / 10, "torax": V["tor"] - PI * V["sub"] / 10,
            "muslo": V["mmax"] - PI * V["mus_p"] / 10, "pant": V["pan"] - PI * V["pan_p"] / 10,
            "cintura": V["cin"] - PI * V["abd"] / 10}
    sM = corr["brazo"] + V["ant"] + corr["torax"] + corr["muslo"] + corr["pant"]
    zM = (sM * k - 207.21) / 13.74
    musc = (zM * 5.4 + 24.5) / k3
    ks = PH_SIT / V["sentado"]
    sR = V["torap"] + V["tort"] + corr["cintura"]
    zR = (sR * ks - 109.35) / 7.08
    resid = (zR * 1.24 + 6.1) / ks ** 3
    zH = (V["cab"] - 56) / 1.44
    osea_cab = zH * 0.18 + 1.20
    sB = V["biac"] + V["biil"] + 2 * V["hum"] + 2 * V["fem"]
    zB = (sB * k - 98.88) / 5.33
    osea_cue = (zB * 1.34 + 6.7) / k3
    osea = osea_cab + osea_cue
    est = piel + adip + musc + resid + osea
    dif = est - V["peso"]
    dif_pct = dif / V["peso"] * 100

    def adj(m):
        return m - dif * (m / est) if ajustar else m

    comp = [
        {"k": "adip", "kg": adip, "z": zA},
        {"k": "musc", "kg": musc, "z": zM},
        {"k": "osea", "kg": osea, "z": zB, "sub": [("cabeza", osea_cab, zH), ("cuerpo", osea_cue, zB)]},
        {"k": "resid", "kg": resid, "z": zR},
        {"k": "piel", "kg": piel, "z": None},
    ]
    for c in comp:
        c["name"] = COMP_NAMES[c["k"]]
        c["raw"] = c["kg"]
        c["kg"] = adj(c["kg"])
        c["pctPeso"] = c["kg"] / V["peso"] * 100
        c["pctEst"] = c["raw"] / est * 100
        c["idx"] = c["kg"] / (H / 100) ** 2
    return {"ok": True, "comp": comp, "est": est, "dif": dif, "difPct": dif_pct,
            "valid": abs(dif_pct) <= 5, "bsa": S, "corr": corr,
            "sums": {"s6": s6, "sM": sM, "sR": sR, "sB": sB}, "ajustado": bool(ajustar),
            "by": {c["k"]: c for c in comp}}


# ---------------------------------------------------------------- Heath-Carter
SOMA_NEEDS = ["peso", "talla", "tri", "sub", "supra", "hum", "fem", "bflex", "pan", "pan_p"]


def somatotype(V):
    miss = need(V, SOMA_NEEDS)
    if miss:
        return {"ok": False, "missing": miss}
    H = V["talla"]
    X3 = (V["tri"] + V["sub"] + V["supra"]) * (PH_H / H)
    endo = -0.7182 + 0.1451 * X3 - 0.00068 * X3 ** 2 + 0.0000014 * X3 ** 3
    meso = (0.858 * V["hum"] + 0.601 * V["fem"] + 0.188 * (V["bflex"] - V["tri"] / 10)
            + 0.161 * (V["pan"] - V["pan_p"] / 10) - 0.131 * H + 4.5)
    hwr = H / V["peso"] ** (1 / 3)
    if hwr >= 40.75:
        ecto = 0.732 * hwr - 28.58
    elif hwr > 38.25:
        ecto = 0.463 * hwr - 17.63
    else:
        ecto = 0.1
    ecto = max(ecto, 0.1)
    return soma_from(endo, meso, ecto, X3=X3, hwr=hwr)


def soma_from(endo, meso, ecto, **extra):
    X = ecto - endo
    Y = 2 * meso - (endo + ecto)
    return {"ok": True, "endo": endo, "meso": meso, "ecto": ecto, "X": X, "Y": Y,
            "cls": classify(endo, meso, ecto), **extra}


def classify(en, me, ec):
    """13 categorías de Carter y Heath (1990)."""
    d = lambda a, b: abs(a - b)  # noqa: E731
    if d(en, me) <= 1 and d(me, ec) <= 1 and d(en, ec) <= 1:
        return "Central"
    c = [("endo", en), ("meso", me), ("ecto", ec)]
    s = sorted(c, key=lambda t: -t[1])
    N = {"endo": ("endomorfo", "endomórfico"), "meso": ("mesomorfo", "mesomórfico"),
         "ecto": ("ectomorfo", "ectomórfico")}
    if d(s[0][1], s[1][1]) <= 0.5:
        order = ["endo", "meso", "ecto"]
        pair = sorted([s[0][0], s[1][0]], key=order.index)
        return {"endo,meso": "Mesomorfo-endomorfo", "meso,ecto": "Mesomorfo-ectomorfo",
                "endo,ecto": "Endomorfo-ectomorfo"}[",".join(pair)]
    dom = s[0][0]
    cap = N[dom][0][0].upper() + N[dom][0][1:]
    if d(s[1][1], s[2][1]) <= 0.5:
        return cap + " balanceado"
    return cap + " " + N[s[1][0]][1]


def soma_refs(refs, current=None):
    """Completa X, Y y, si hay somatotipo actual, SDD y SAD de cada referencia {name, endo, meso, ecto}."""
    out = []
    for r in refs or []:
        if not all(isf(r.get(k)) for k in ("endo", "meso", "ecto")):
            continue
        s = soma_from(float(r["endo"]), float(r["meso"]), float(r["ecto"]))
        s["name"] = r.get("name") or "Referencia"
        if current and current.get("ok"):
            s["SDD"], s["SAD"] = sdd(current, s), sad(current, s)
        out.append(s)
    return out


def sdd(a, b):
    return math.sqrt(3 * (a["X"] - b["X"]) ** 2 + (a["Y"] - b["Y"]) ** 2)


def sad(a, b):
    return math.sqrt((a["endo"] - b["endo"]) ** 2 + (a["meso"] - b["meso"]) ** 2
                     + (a["ecto"] - b["ecto"]) ** 2)


# ---------------------------------------------------------------- Phantom
def phantom(V):
    if not isf(V.get("talla")):
        return {"ok": False, "missing": ["talla"]}
    k = PH_H / V["talla"]
    rows = []
    for g in GROUPS:
        for key, name, unit, ph in g["vars"]:
            if not ph:
                continue
            v = V.get(key)
            if not isf(v):
                continue
            P, s, dd = ph
            prop = v * k ** dd
            rows.append({"key": key, "name": name, "unit": unit, "group": g["id"], "v": v,
                         "prop": prop, "P": P, "s": s, "z": (prop - P) / s})
    return {"ok": True, "rows": rows}


# ---------------------------------------------------------------- 2 componentes
def siri(D):
    return (4.95 / D - 4.50) * 100


def brozek(D):
    return (4.57 / D - 4.142) * 100


_DW = {"M": [(17, 20, 1.1620, 0.0630), (20, 30, 1.1631, 0.0632), (30, 40, 1.1422, 0.0544),
             (40, 50, 1.1620, 0.0700), (50, 73, 1.1715, 0.0779)],
       "F": [(16, 20, 1.1549, 0.0678), (20, 30, 1.1599, 0.0717), (30, 40, 1.1423, 0.0632),
             (40, 50, 1.1333, 0.0612), (50, 69, 1.1339, 0.0645)]}


def _dw(V, s, e, o):
    L = math.log10(V["bic"] + V["tri"] + V["sub"] + V["cres"])
    b = next((r for r in _DW[s] if e >= r[0] and e < r[1]), None) if isf(e) else None
    c, m = (b[2], b[3]) if b else ((1.1765, 0.0744) if s == "M" else (1.1567, 0.0717))
    note = f"tramo {b[0]}–{b[1] - 1} años" if b else "ecuación general (edad fuera de los tramos)"
    return {"D": c - m * L, "note": note}


def _dwg(V, s, e, o):
    L = math.log10(V["bic"] + V["tri"] + V["sub"] + V["cres"])
    return {"D": 1.1765 - 0.0744 * L if s == "M" else 1.1567 - 0.0717 * L}


def _jpf(V, s, e, o):
    S = V["tri"] + V["supra"] + V["mus_p"]
    if not isf(e):
        return {"err": "requiere la edad"}
    return {"D": 1.0994921 - 0.0009929 * S + 0.0000023 * S * S - 0.0001392 * e}


def _s6(V, sup="supra"):
    return V["tri"] + V["sub"] + V[sup] + V["abd"] + V["mus_p"] + V["pan_p"]


EQS = [
    dict(id="dw", name="Durnin y Womersley (1974) · por edad", ref="Durnin y Womersley, 1974", kind="D",
         sex="MF", age=lambda s: (17, 72) if s == "M" else (16, 68), pop=["general"],
         sites=lambda o: ["bic", "tri", "sub", "cres"],
         popTxt="Población general británica de 16 a 72 años; no desarrollada en deportistas.", f=_dw),
    dict(id="dwg", name="Durnin y Womersley (1974) · general", ref="Durnin y Womersley, 1974", kind="D",
         sex="MF", age=lambda s: (17, 72) if s == "M" else (16, 68), pop=["general"],
         sites=lambda o: ["bic", "tri", "sub", "cres"],
         popTxt="Ecuación de todas las edades (hombres 17–72, mujeres 16–68).", f=_dwg),
    dict(id="withM", name="Withers et al. (1987) · hombres", ref="Withers et al., 1987", kind="D", sex="M",
         age=lambda s: (15, 39), pop=["deportista"],
         sites=lambda o: ["tri", "sub", "bic", "supra", "abd", "mus_p", "pan_p"],
         popTxt="Deportistas varones australianos de 15 a 39 años.",
         f=lambda V, s, e, o: {"D": 1.0988 - 0.0004 * (V["tri"] + V["sub"] + V["bic"] + V["supra"]
                                                         + V["abd"] + V["mus_p"] + V["pan_p"])}),
    dict(id="withF", name="Withers et al. (1987) · mujeres", ref="Withers et al., 1987b", kind="D", sex="F",
         age=lambda s: (11, 41), pop=["deportista"], sites=lambda o: ["tri", "sub", "supra", "pan_p"],
         popTxt="Deportistas mujeres australianas; ecuación logarítmica de 4 pliegues.",
         f=lambda V, s, e, o: {"D": 1.17484 - 0.07229 * math.log10(V["tri"] + V["sub"] + V["supra"] + V["pan_p"])}),
    dict(id="sloanM", name="Sloan (1967) · hombres", ref="Sloan, 1967", kind="D", sex="M",
         age=lambda s: (18, 26), pop=["general"], sites=lambda o: ["mus_p", "sub"],
         popTxt="Universitarios sudafricanos de 18 a 26 años.",
         f=lambda V, s, e, o: {"D": 1.1043 - 0.001327 * V["mus_p"] - 0.001310 * V["sub"]}),
    dict(id="sloanF", name="Sloan et al. (1962) · mujeres", ref="Sloan et al., 1962", kind="D", sex="F",
         age=lambda s: (17, 25), pop=["general"], sites=lambda o: ["cres", "tri"],
         popTxt="Universitarias de 17 a 25 años.",
         f=lambda V, s, e, o: {"D": 1.0764 - 0.00081 * V["cres"] - 0.00088 * V["tri"]}),
    dict(id="jpF", name="Jackson et al. (1980) · mujeres, 3 pliegues", ref="Jackson et al., 1980", kind="D",
         sex="F", age=lambda s: (18, 55), pop=["general"], sites=lambda o: ["tri", "supra", "mus_p"],
         popTxt=('Mujeres adultas de 18 a 55 años. El "suprailíaco" de Jackson y Pollock (línea axilar '
                 'anterior) se aproxima con el supraespinal ISAK.'), f=_jpf),
    dict(id="yuh", name="Yuhasz (1974)", ref="Yuhasz, 1974", kind="pct", sex="MF", age=lambda s: (18, 30),
         pop=["deportista"], sites=lambda o: ["tri", "sub", o["sup"], "abd", "mus_p", "pan_p"],
         popTxt="Deportistas de 18 a 30 años (ecuación original).",
         f=lambda V, s, e, o: {"pct": 0.097 * _s6(V, o["sup"]) + 3.64 if s == "M" else 0.143 * _s6(V, o["sup"]) + 4.56}),
    dict(id="yuhC", name="Yuhasz modificada por Carter (1982)", ref="Carter, 1982", kind="pct", sex="MF",
         age=lambda s: (17, 35), pop=["deportista"],
         sites=lambda o: ["tri", "sub", "supra", "abd", "mus_p", "pan_p"],
         popTxt="Deportistas (Montreal Olympic Games Anthropological Project); usa los 6 pliegues ISAK.",
         f=lambda V, s, e, o: {"pct": 0.1051 * _s6(V) + 2.585 if s == "M" else 0.1548 * _s6(V) + 3.580}),
    dict(id="faul", name="Faulkner (1968)", ref="Faulkner, 1968", kind="pct", sex="MF", age=lambda s: (18, 40),
         pop=["deportista"], sites=lambda o: ["tri", "sub", o["sup"], "abd"],
         popTxt="Nadadores varones; se usa en ambos sexos, con tendencia a subestimar en mujeres.",
         f=lambda V, s, e, o: {"pct": 0.153 * (V["tri"] + V["sub"] + V[o["sup"]] + V["abd"]) + 5.783}),
    dict(id="evans", name="Evans et al. (2005) · deportistas, 3 pliegues", ref="Evans et al., 2005", kind="pct",
         sex="MF", age=lambda s: (18, 25), pop=["deportista"], sites=lambda o: ["abd", "mus_p", "tri"],
         popTxt=("Deportistas universitarios (modelo de 4 compartimentos como criterio). Supone etnia no "
                 "afrodescendiente (término = 0)."),
         f=lambda V, s, e, o: {"pct": 8.997 + 0.24658 * (V["abd"] + V["mus_p"] + V["tri"]) - 6.343 * (1 if s == "M" else 0)}),
    dict(id="slau", name="Slaughter et al. (1988) · tríceps + pantorrilla", ref="Slaughter et al., 1988",
         kind="pct", sex="MF", age=lambda s: (8, 18), pop=["infantil"], sites=lambda o: ["tri", "pan_p"],
         popTxt="Niños y adolescentes de 8 a 18 años.",
         f=lambda V, s, e, o: {"pct": 0.735 * (V["tri"] + V["pan_p"]) + 1.0 if s == "M" else 0.610 * (V["tri"] + V["pan_p"]) + 5.1}),
]
POPN = {"general": "población general", "deportista": "deportistas", "infantil": "niños y adolescentes"}
_WARN_WORDS = ("fuera", "Desarrollada", "menor", "plausible")


def two_comp(V, sexo, edad=None, pop="deportista", sup="cres", conv="siri"):
    o = {"sexo": sexo, "edad": edad, "pop": pop, "sup": sup, "conv": conv}
    cf = brozek if conv == "brozek" else siri
    out = []
    for q in EQS:
        r = {"id": q["id"], "name": q["name"], "ref": q["ref"], "popTxt": q["popTxt"], "kind": q["kind"],
             "alerts": [], "status": "ok"}
        out.append(r)
        if not sexo:
            r["status"] = "na"; r["alerts"].append("Falta el sexo."); continue
        if sexo not in q["sex"]:
            r["status"] = "na"; r["alerts"].append(f"Solo para {'hombres' if q['sex'] == 'M' else 'mujeres'}."); continue
        sites = q["sites"](o)
        miss = need(V, sites + ["peso"])
        if miss:
            r["status"] = "na"; r["missing"] = miss
            r["alerts"].append("Faltan: " + ", ".join(VAR[k].name.lower() if k in VAR else k for k in miss) + ".")
            continue
        res = q["f"](V, sexo, edad, o)
        if "err" in res:
            r["status"] = "na"; r["alerts"].append("La ecuación " + res["err"] + "."); continue
        if res.get("D") is not None:
            r["D"] = res["D"]; r["pct"] = cf(res["D"]); r["conv"] = "Brozek" if conv == "brozek" else "Siri"
        else:
            r["pct"] = res["pct"]
        if res.get("note"):
            r["note"] = res["note"]
        a0, a1 = q["age"](sexo)
        if q["pop"][0] == "infantil" and isf(edad) and edad > 18.99:
            r["status"] = "na"; r["alerts"] = [f"Solo para {a0}–{a1} años."]
            r.pop("pct", None); r.pop("D", None); continue
        if not isf(edad):
            r["alerts"].append("Sin edad: no se puede comprobar el rango de la ecuación.")
        elif edad < a0 or edad > a1:
            r["alerts"].append(f"Edad fuera del rango de validación ({a0}–{a1} años).")
        if pop and pop not in q["pop"]:
            r["alerts"].append(f"Desarrollada en {' / '.join(POPN[p] for p in q['pop'])}; el evaluado es de {POPN[pop]}.")
        if pop != "infantil" and isf(edad) and edad < 18 and q["pop"][0] != "infantil":
            r["alerts"].append("Evaluado menor de 18 años: preferir ecuaciones pediátricas.")
        if q["id"] == "jpF":
            r["alerts"].append("Sitio aproximado: suprailíaco ≈ supraespinal ISAK.")
        elif q["id"] in ("yuh", "faul") and sup:
            r["alerts"].append(f'"Suprailíaco" tomado como {"cresta ilíaca" if sup == "cres" else "supraespinal"}.')
        if not (2 < r["pct"] < 60):
            r["alerts"].append("Resultado fuera de un rango fisiológico plausible.")
        r["status"] = "warn" if any(any(w in a for w in _WARN_WORDS) for a in r["alerts"]) else "ok"
        r["fatKg"] = V["peso"] * r["pct"] / 100
        r["ffmKg"] = V["peso"] - r["fatKg"]
    return out


def lee_smm(V, sexo, edad, etnia=""):
    """Masa muscular esquelética (Lee et al., 2000)."""
    miss = need(V, ["talla", "brel", "tri", "mmed", "mus_p", "pan", "pan_p"])
    if not sexo:
        miss.append("sexo")
    if not isf(edad):
        miss.append("edad")
    if miss:
        return {"ok": False, "missing": miss}
    PI = math.pi
    cag = V["brel"] - PI * V["tri"] / 10
    ctg = V["mmed"] - PI * V["mus_p"] / 10
    ccg = V["pan"] - PI * V["pan_p"] / 10
    race = {"asiatica": -2.0, "afro": 1.1}.get(etnia, 0)
    smm = ((V["talla"] / 100) * (0.00744 * cag * cag + 0.00088 * ctg * ctg + 0.00441 * ccg * ccg)
           + 2.4 * (1 if sexo == "M" else 0) - 0.048 * edad + race + 7.8)
    alerts = []
    if edad < 20 or edad > 81:
        alerts.append("Edad fuera del rango de validación (20–81 años).")
    if isf(V.get("peso")) and V["peso"] / (V["talla"] / 100) ** 2 >= 30:
        alerts.append("Validada en adultos no obesos (IMC < 30).")
    return {"ok": True, "smm": smm, "pct": smm / V["peso"] * 100 if isf(V.get("peso")) and V["peso"] else None,
            "alerts": alerts}


def four_comp(V, sexo, sup="cres"):
    """4 componentes (De Rose y Guimarães, 1980)."""
    miss = need(V, ["peso", "talla", "bie", "fem", "tri", "sub", sup, "abd"])
    if not sexo:
        miss.append("sexo")
    if miss:
        return {"ok": False, "missing": miss}
    pctG = 0.153 * (V["tri"] + V["sub"] + V[sup] + V["abd"]) + 5.783
    grasa = V["peso"] * pctG / 100
    h = V["talla"] / 100
    osea = 3.02 * (h * h * (V["bie"] / 100) * (V["fem"] / 100) * 400) ** 0.712
    resid = V["peso"] * (0.241 if sexo == "M" else 0.209)
    musc = V["peso"] - grasa - osea - resid
    return {"ok": True, "grasa": grasa, "osea": osea, "resid": resid, "musc": musc, "pctG": pctG}


# ---------------------------------------------------------------- índices
def _safe(f):
    try:
        v = f()
        return v if isf(v) else None
    except (TypeError, ZeroDivisionError, KeyError, ValueError):
        return None


def indices(V, K=None, soma=None):
    h = (V.get("talla") or 0) / 100
    out = []

    def add(k, name, fn, unit="", note=""):
        v = _safe(fn)
        if v is not None:
            out.append({"k": k, "name": name, "v": v, "unit": unit, "note": note})

    add("imc", "Índice de masa corporal", lambda: V["peso"] / (h * h), "kg·m⁻²")
    add("s6", "Σ 6 pliegues", lambda: V["tri"] + V["sub"] + V["supra"] + V["abd"] + V["mus_p"] + V["pan_p"], "mm",
        "tríceps, subescapular, supraespinal, abdominal, muslo, pantorrilla")
    add("s8", "Σ 8 pliegues", lambda: V["tri"] + V["sub"] + V["bic"] + V["cres"] + V["supra"] + V["abd"]
        + V["mus_p"] + V["pan_p"], "mm")
    add("icc", "Índice cintura/cadera", lambda: V["cin"] / V["cad"])
    add("ict", "Índice cintura/estatura", lambda: V["cin"] / V["talla"])
    if K and K.get("ok"):
        b = K["by"]
        add("imo", "Índice músculo/óseo", lambda: b["musc"]["kg"] / b["osea"]["kg"])
        add("iam", "Índice adiposo/muscular", lambda: b["adip"]["kg"] / b["musc"]["kg"])
        add("imm", "Índice de masa muscular", lambda: b["musc"]["kg"] / (h * h), "kg·m⁻²")
        add("iad", "Índice de masa adiposa", lambda: b["adip"]["kg"] / (h * h), "kg·m⁻²")
    add("sc", "Superficie corporal", lambda: K["bsa"] if K and K.get("ok") else None, "m²")
    add("hwr", "Índice ponderal (estatura/∛masa)", lambda: V["talla"] / V["peso"] ** (1 / 3))
    add("cor", "Índice córmico", lambda: V["sentado"] / V["talla"] * 100, "%")
    add("man", "Índice esquelético de Manouvrier", lambda: (V["talla"] - V["sentado"]) / V["sentado"] * 100)
    add("env", "Envergadura relativa", lambda: V["env"] / V["talla"] * 100, "%")
    add("braq", "Índice braquial", lambda: V["rad"] / V["acr"] * 100, "%")
    add("aci", "Índice acromio-ilíaco", lambda: V["biil"] / V["biac"] * 100, "%")
    add("amb", "Área muscular del brazo (no corregida)",
        lambda: (V["brel"] - math.pi * V["tri"] / 10) ** 2 / (4 * math.pi), "cm²")
    return out
