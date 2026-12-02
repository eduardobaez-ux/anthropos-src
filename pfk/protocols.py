"""Protocolos de medición a medida: qué variables se miden y qué análisis quedan disponibles.

Cada análisis declara las variables que necesita (tomadas del propio motor, para que no se
desincronicen). Un protocolo es un conjunto de variables; a partir de él se calcula qué análisis
están disponibles, cuáles son parciales (y qué les falta) y qué secciones lleva el informe.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import engine as E
from .variables import ALL_KEYS, GROUPS, VAR

S6 = ["tri", "sub", "supra", "abd", "mus_p", "pan_p"]
S8 = ["tri", "sub", "bic", "cres", "supra", "abd", "mus_p", "pan_p"]
PH_KEYS = [k for k in ALL_KEYS if VAR[k].ph]


@dataclass(frozen=True)
class Analysis:
    id: str
    name: str
    family: str                  # Salud y tamaño | Adiposidad | Composición corporal | Forma y proporción | Calidad
    needs: tuple                 # variables obligatorias
    sex: str = "MF"              # sexo para el que es válida
    needs_age: bool = False
    min_any: tuple = ()          # p. ej. Phantom: talla + al menos `min_count` de estas
    min_count: int = 1
    section: str = ""            # sección del informe que habilita
    note: str = ""


def _eq_analyses():
    out = []
    o = {"sup": "cres"}
    for q in E.EQS:
        if q["id"] == "dwg":   # misma muestra que «dw»; se ofrece solo una
            continue
        out.append(Analysis(
            id=f"eq_{q['id']}", name="% grasa · " + q["name"], family="Adiposidad",
            needs=tuple(dict.fromkeys(q["sites"](o) + ["peso"])), sex=q["sex"],
            needs_age=q["id"] in ("jpF",), section="ecuaciones", note=q["popTxt"]))
    return out


ANALYSES: list[Analysis] = [
    Analysis("imc", "Índice de masa corporal (IMC)", "Salud y tamaño", ("peso", "talla"), section="indices"),
    Analysis("cin", "Perímetro de cintura", "Salud y tamaño", ("cin",), section="indices"),
    Analysis("ict", "Índice cintura/estatura", "Salud y tamaño", ("cin", "talla"), section="indices"),
    Analysis("icc", "Índice cintura/cadera", "Salud y tamaño", ("cin", "cad"), section="indices"),
    Analysis("s6", "Σ 6 pliegues", "Adiposidad", tuple(S6), section="indices"),
    Analysis("s8", "Σ 8 pliegues", "Adiposidad", tuple(S8), section="indices"),
    *_eq_analyses(),
    Analysis("kerr", "Fraccionamiento en 5 componentes (Kerr, 1988)", "Composición corporal",
             tuple(E.KERR_NEEDS), section="kerr", note="Incluye índices músculo/óseo y adiposo/muscular."),
    Analysis("lee", "Masa muscular esquelética (Lee et al., 2000)", "Composición corporal",
             ("peso", "talla", "brel", "tri", "mmed", "mus_p", "pan", "pan_p"), needs_age=True, section="otros"),
    Analysis("4c", "4 componentes (De Rose y Guimarães, 1980)", "Composición corporal",
             ("peso", "talla", "bie", "fem", "tri", "sub", "cres", "abd"), section="otros"),
    Analysis("amb", "Área muscular del brazo", "Composición corporal", ("brel", "tri"), section="indices"),
    Analysis("soma", "Somatotipo de Heath-Carter", "Forma y proporción", tuple(E.SOMA_NEEDS), section="soma"),
    Analysis("phantom", "Proporcionalidad Phantom", "Forma y proporción", ("talla",), min_any=tuple(PH_KEYS),
             min_count=10, section="phantom",
             note="Perfil útil desde 10 variables Phantom; el perfil completo necesita todas."),
    Analysis("cor", "Índice córmico", "Forma y proporción", ("sentado", "talla"), section="indices"),
    Analysis("madurez", "Maduración somática: offset de madurez y edad del PHV (Mirwald, 2002; Moore, 2015)",
             "Perfil por edad", ("peso", "talla", "sentado"), needs_age=True, section="perfil",
             note="Niños y jóvenes de 8 a 16 años; necesita fecha de nacimiento y talla sentado."),
    Analysis("am_tamizaje", "Adulto mayor: IMC, perímetro de pantorrilla y cintura", "Perfil por edad",
             ("peso", "talla", "pan", "cin"), section="perfil",
             note="Cortes del adulto mayor (MINSAL), AWGS 2019 / MNA y FID; masa muscular con Lee si hay sus 8 medidas."),
    Analysis("env", "Envergadura relativa", "Forma y proporción", ("env", "talla"), section="indices"),
    Analysis("braq", "Índice braquial", "Forma y proporción", ("rad", "acr"), section="indices"),
    Analysis("aci", "Índice acromio-ilíaco", "Forma y proporción", ("biil", "biac"), section="indices"),
]
ANALYSIS = {a.id: a for a in ANALYSES}
FAMILIES = list(dict.fromkeys(a.family for a in ANALYSES))

# Secciones de informe y qué las habilita
SECTIONS_IND = {"perfil": "Perfil por edad (niños y jóvenes / adulto mayor)",
                "kerr": "Fraccionamiento en 5 componentes", "indices": "Índices",
                "ecuaciones": "Ecuaciones de % de grasa", "otros": "Otros modelos (Lee, 4 componentes)",
                "soma": "Somatotipo", "phantom": "Proporcionalidad Phantom", "medidas": "Medidas y ETM"}
SECTIONS_CMP = {"resumen": "Resumen de cambios", "crecimiento": "Crecimiento: IMC para la edad (OMS 2007)",
                "mapa": "Mapa corporal de pliegues y perímetros",
                "paneles": "Seguimiento por variable",
                "kerr": "Composición en 5 componentes", "pliegues": "Pliegues sitio por sitio",
                "soma": "Somatotipo", "phantom": "Proporcionalidad Phantom", "etm": "ETM usado"}


# ----------------------------------------------------------------- coincidencias
def status(a: Analysis, vars_: set, sex: str = ""):
    """('ok' | 'parcial' | 'no' | 'sexo', faltantes)."""
    if sex and sex not in a.sex:
        return "sexo", []
    miss = [k for k in a.needs if k not in vars_]
    if a.min_any:
        have = sum(k in vars_ for k in a.min_any)
        if have < a.min_count:
            miss.append(f"(≥ {a.min_count} variables Phantom; hay {have})")
    if not miss:
        return "ok", []
    some = any(k in vars_ for k in a.needs) or any(k in vars_ for k in a.min_any)
    return ("parcial" if some else "no"), miss


def available(vars_, sex=""):
    vars_ = set(vars_)
    return [a.id for a in ANALYSES if status(a, vars_, sex)[0] == "ok"]


def vars_for(analysis_ids, sex=""):
    """Conjunto mínimo de variables para un grupo de análisis (en el orden del perfil ISAK)."""
    need = set()
    for i in analysis_ids:
        a = ANALYSIS[i]
        need |= set(a.needs)
    return [k for k in ALL_KEYS if k in need]


def sections_for(vars_, sex="", kind="ind"):
    av = set(available(vars_, sex))
    vs = set(vars_)
    if kind == "ind":
        s = {ANALYSIS[i].section for i in av}
        s.add("medidas")
        if {"peso", "talla"} <= vs or "cin" in vs or "pan" in vs:   # algún indicador del perfil por edad
            s.add("perfil")
        return [k for k in SECTIONS_IND if k in s]
    s = {"resumen", "paneles", "etm"}
    if "kerr" in av:
        s.add("kerr")
    if any(k in vs for k in S8):
        s.add("pliegues")
    from .bodymap import SITES
    if any(k in vs for k in SITES):
        s.add("mapa")
    if {"peso", "talla"} <= vs:          # se muestra solo si alguna evaluación tiene 5–19 años
        s.add("crecimiento")
    if "soma" in av:
        s.add("soma")
    if "phantom" in av:
        s.add("phantom")
    return [k for k in SECTIONS_CMP if k in s]


# ----------------------------------------------------------------- tiempo estimado
# Segundos orientativos por medida (lectura) y por sitio (localización y marcaje). Editables.
SEC_MEASURE = {"bas": 25, "pl": 20, "pe": 15, "di": 15, "lo": 25}
SEC_MARK = {"bas": 0, "pl": 20, "pe": 5, "di": 5, "lo": 25}
SETUP_S = 180


def time_estimate(vars_, replicates=2):
    """Minutos estimados (preparación + marcaje + réplicas). Masa y estatura una sola medida extra."""
    total = SETUP_S
    for k in vars_:
        g = VAR[k].group
        reps = 1 if k == "peso" else replicates
        total += SEC_MARK[g] + SEC_MEASURE[g] * reps
    return total / 60


# ----------------------------------------------------------------- protocolos
@dataclass
class Protocol:
    id: str
    name: str
    vars: list
    description: str = ""
    replicates: int = 2
    sections_ind: list = field(default_factory=list)   # vacío = todas las disponibles
    sections_cmp: list = field(default_factory=list)
    builtin: bool = False
    side: str = "derecho"        # lado de medición de los sitios bilaterales (ISAK: derecho)
    perfil: str = ""             # «ninos» | «adulto_mayor» | «» (según la edad del evaluado)

    def analyses(self, sex=""):
        return available(self.vars, sex)

    def minutes(self):
        return time_estimate(self.vars, self.replicates)

    def report_sections(self, sex="", kind="ind"):
        avail = sections_for(self.vars, sex, kind)
        chosen = self.sections_ind if kind == "ind" else self.sections_cmp
        return [s for s in avail if s in chosen] if chosen else avail


def _slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "protocolo"


RESTRICTED = ["peso", "talla", "sentado", *S8, "brel", "bflex", "cin", "cad", "pan", "hum", "fem"]
BUILTIN = [
    Protocol("completo", "Perfil completo ISAK", list(ALL_KEYS),
             "Todas las variables: Kerr, somatotipo, Phantom completo, ecuaciones e índices.", 2, builtin=True),
    Protocol("restringido", "Perfil restringido ISAK", [k for k in ALL_KEYS if k in RESTRICTED],
             "Básicas, 8 pliegues, 5 perímetros y 2 diámetros. Somatotipo, Σ pliegues, ecuaciones e índices de salud.",
             2, builtin=True),
    Protocol("tamizaje", "Tamizaje: % grasa, IMC, cintura y somatotipo",
             vars_for(["imc", "ict", "icc", "eq_yuhC", "soma"]),
             "Para evaluados alejados de la referencia Phantom o con poco tiempo: sin Kerr ni Phantom.", 2,
             sections_ind=["indices", "ecuaciones", "soma", "medidas"],
             sections_cmp=["resumen", "mapa", "paneles", "pliegues", "soma", "etm"], builtin=True),
    Protocol("somatotipo", "Somatotipo de Heath-Carter", vars_for(["soma"]),
             "Las 10 variables del somatotipo antropométrico.", 2, builtin=True),
    Protocol("kerr", "Fraccionamiento de Kerr (5 componentes)", vars_for(["kerr"]),
             "Las 22 variables que pide el modelo de 5 componentes.", 2, builtin=True),
    Protocol("deportista", "Seguimiento de deportista (Kerr + somatotipo + Σ8)", vars_for(["kerr", "soma", "s8", "ict"]),
             "Composición en 5 componentes, somatotipo y Σ 8 pliegues para el seguimiento.", 2, builtin=True),
    Protocol("ninos", "Niños y jóvenes: maduración, adiposidad y somatotipo",
             [k for k in ALL_KEYS if k in ("peso", "talla", "sentado", "tri", "sub", "supra", "abd", "mus_p", "pan_p",
                                           "brel", "bflex", "cin", "pan", "hum", "fem")],
             "Offset de madurez y edad del PHV (Mirwald; Moore), % grasa pediátrico (Slaughter), cintura/estatura, "
             "Σ pliegues y somatotipo. Registra la fecha de nacimiento.", 2,
             sections_ind=["perfil", "indices", "ecuaciones", "soma", "medidas"],
             sections_cmp=["resumen", "crecimiento", "mapa", "paneles", "pliegues", "soma", "etm"], builtin=True,
             perfil="ninos"),
    Protocol("adulto_mayor", "Adulto mayor: estado nutricional y tamizaje de sarcopenia",
             [k for k in ALL_KEYS if k in ("peso", "talla", "tri", "sub", "brel", "cin", "cad", "mmed", "mus_p",
                                           "pan", "pan_p")],
             "IMC del adulto mayor, perímetro de pantorrilla (AWGS 2019, MNA), cintura (FID/OMS), área muscular "
             "del brazo y masa muscular esquelética (Lee) con su índice.", 2,
             sections_ind=["perfil", "indices", "otros", "medidas"],
             sections_cmp=["resumen", "mapa", "paneles", "etm"], builtin=True, perfil="adulto_mayor"),
]

ROOT = Path(__file__).resolve().parents[1]
USER_FILE = ROOT / "datos" / "protocolos.json"


def load_user():
    try:
        return [Protocol(**{**o, "builtin": False}) for o in json.loads(USER_FILE.read_text(encoding="utf-8"))]
    except (OSError, ValueError, TypeError):
        return []


def all_protocols():
    return BUILTIN + load_user()


def get(pid):
    return next((p for p in all_protocols() if p.id == pid), None)


def save_user(p: Protocol):
    users = [u for u in load_user() if u.id != p.id]
    if not p.id or any(b.id == p.id for b in BUILTIN):
        p.id = _slug(p.name)
        while any(x.id == p.id for x in BUILTIN + users):
            p.id += "-2"
    p.builtin = False
    users.append(p)
    USER_FILE.parent.mkdir(parents=True, exist_ok=True)
    USER_FILE.write_text(json.dumps([asdict(u) for u in users], ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def delete_user(pid):
    users = [u for u in load_user() if u.id != pid]
    USER_FILE.write_text(json.dumps([asdict(u) for u in users], ensure_ascii=False, indent=1), encoding="utf-8")


def infer(vars_):
    """Protocolo integrado más pequeño que contiene todas las variables medidas (para PFK importadas)."""
    vs = set(vars_)
    cands = [p for p in BUILTIN if not p.perfil and vs <= set(p.vars)]   # los perfiles por edad se eligen a mano
    return min(cands, key=lambda p: len(p.vars)) if cands else BUILTIN[0]


def group_of(k):
    return next(g for g in GROUPS if g["id"] == VAR[k].group)
