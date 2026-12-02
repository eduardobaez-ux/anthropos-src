"""Variables ISAK, grupos y valores Phantom.

Phantom: Ross & Wilson (1974); Ross & Marfell-Jones (1991).
Cada variable: (clave, nombre, unidad, (P, s, d) o None), d = exponente dimensional.
"""
from __future__ import annotations

from dataclasses import dataclass

PH_H = 170.18   # estatura Phantom (cm)
PH_SIT = 89.92  # talla sentado Phantom (cm)

GROUPS = [
    {"id": "bas", "name": "Básicas", "tol": "otros", "vars": [
        ("peso", "Masa corporal", "kg", (64.58, 8.60, 3)),
        ("talla", "Estatura", "cm", None),
        ("sentado", "Talla sentado", "cm", (89.92, 4.50, 1)),
        ("env", "Envergadura", "cm", (172.35, 7.41, 1))]},
    {"id": "pl", "name": "Pliegues cutáneos", "tol": "pliegues", "vars": [
        ("tri", "Tríceps", "mm", (15.4, 4.47, 1)),
        ("sub", "Subescapular", "mm", (17.2, 5.07, 1)),
        ("bic", "Bíceps", "mm", (8.0, 2.0, 1)),
        ("cres", "Cresta ilíaca", "mm", (22.4, 6.80, 1)),
        ("supra", "Supraespinal", "mm", (15.4, 4.47, 1)),
        ("abd", "Abdominal", "mm", (25.4, 7.78, 1)),
        ("mus_p", "Muslo frontal", "mm", (27.0, 8.33, 1)),
        ("pan_p", "Pantorrilla medial", "mm", (16.0, 4.67, 1))]},
    {"id": "pe", "name": "Perímetros", "tol": "otros", "vars": [
        ("cab", "Cabeza", "cm", (56.0, 1.44, 1)),
        ("cue", "Cuello", "cm", (34.91, 1.73, 1)),
        ("brel", "Brazo relajado", "cm", (26.89, 2.33, 1)),
        ("bflex", "Brazo flexionado en tensión", "cm", (29.41, 2.37, 1)),
        ("ant", "Antebrazo máximo", "cm", (25.13, 1.41, 1)),
        ("mun", "Muñeca", "cm", (16.35, 0.72, 1)),
        ("tor", "Tórax mesoesternal", "cm", (87.86, 5.18, 1)),
        ("cin", "Cintura (mínima)", "cm", (71.91, 4.45, 1)),
        ("cad", "Cadera (máxima)", "cm", (94.67, 5.58, 1)),
        ("mmax", "Muslo (1 cm del pliegue glúteo)", "cm", (55.82, 4.23, 1)),
        ("mmed", "Muslo medio", "cm", None),
        ("pan", "Pantorrilla máxima", "cm", (35.25, 2.30, 1)),
        ("tob", "Tobillo mínimo", "cm", (21.71, 1.33, 1))]},
    {"id": "di", "name": "Diámetros", "tol": "otros", "vars": [
        ("biac", "Biacromial", "cm", (38.04, 1.92, 1)),
        ("tort", "Tórax transverso", "cm", (27.92, 1.74, 1)),
        ("torap", "Tórax anteroposterior", "cm", (17.50, 1.38, 1)),
        ("biil", "Biiliocrestídeo", "cm", (28.84, 1.75, 1)),
        ("hum", "Húmero (biepicondilar)", "cm", (6.48, 0.35, 1)),
        ("fem", "Fémur (biepicondilar)", "cm", (9.52, 0.48, 1)),
        ("bie", "Muñeca (biestiloideo)", "cm", (5.21, 0.28, 1)),
        ("bim", "Tobillo (bimaleolar)", "cm", (6.68, 0.36, 1))]},
    {"id": "lo", "name": "Longitudes", "tol": "otros", "vars": [
        ("acr", "Acromial-radial", "cm", (32.53, 1.77, 1)),
        ("rad", "Radial-estiloidea", "cm", (24.57, 1.37, 1)),
        ("dac", "Medioestiloidea-dactilar", "cm", (18.85, 0.85, 1)),
        ("ilio", "Altura ilioespinal", "cm", (94.11, 4.71, 1)),
        ("troc", "Altura trocantérea", "cm", (86.32, 4.32, 1)),
        ("trtib", "Trocantérea-tibial lateral", "cm", (41.37, 2.48, 1)),
        ("tibl", "Altura tibial lateral", "cm", (44.82, 2.56, 1)),
        ("tibm", "Tibial medial-maleolar medial", "cm", (36.81, 2.10, 1)),
        ("pie", "Pie", "cm", (25.50, 1.16, 1))]},
]


@dataclass(frozen=True)
class Var:
    key: str
    name: str
    unit: str
    ph: tuple | None
    group: str
    tol: str


VAR: dict[str, Var] = {}
for _g in GROUPS:
    for _k, _n, _u, _p in _g["vars"]:
        VAR[_k] = Var(_k, _n, _u, _p, _g["id"], _g["tol"])

ALL_KEYS = list(VAR)

# Tolerancias ISAK para el ETM intraevaluador (%): nivel 1 = 7,5 / 1,5; niveles 2-4 = 5 / 1.
TOL = {"n1": {"pliegues": 7.5, "otros": 1.5}, "n2": {"pliegues": 5.0, "otros": 1.0}}


def tol_of(key: str, level: str = "n2") -> float:
    return TOL[level][VAR[key].tol]
