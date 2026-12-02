"""Talla adulta predicha sin edad ósea: método de Khamis–Roche (tablas corregidas de 1995).

Khamis HJ, Roche AF. Predicting adult stature without using skeletal age: the Khamis-Roche method.
Pediatrics. 1994;94(4):504-507. Fe de erratas con los coeficientes corregidos: Pediatrics. 1995;95(3):457.

    talla_adulta (pulg) = b0 + b1·talla (pulg) + b2·peso (lb) + b3·talla parental media (pulg)

Los coeficientes van por sexo y edad, cada medio año de 4,0 a 17,5 años; entre dos edades tabuladas se
interpolan linealmente y no se extrapola. El resultado se devuelve en cm. El modelo se desarrolló con
niños sanos blancos de Estados Unidos (Fels Longitudinal Study): su precisión puede variar en otras
poblaciones.

Los coeficientes se leen de pfk/assets/khamis_roche_1995.csv (sexo, edad, b0, b1, b2, b3), que debe
transcribirse de la fe de erratas de 1995 y revisarse dos veces. Sin esa tabla el cálculo no se hace.
"""
from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

ASSET = Path(__file__).resolve().parent / "assets" / "khamis_roche_1995.csv"
METHOD = "Khamis–Roche, tablas corregidas de 1995"
AGES = [4.0 + 0.5 * i for i in range(28)]          # 4,0 … 17,5
IN, LB = 2.54, 0.45359237


class NoCalculable(ValueError):
    pass


def load(path: Path | None = None) -> dict | None:
    """{sexo: [(edad, b0, b1, b2, b3), …]} o None si falta la tabla. Error si está incompleta."""
    p = path or ASSET
    if not p.exists():
        return None
    rows = {"M": {}, "F": {}}
    with p.open(encoding="utf-8") as f:
        for r in csv.DictReader(line for line in f if not line.startswith("#")):
            sx = (r.get("sexo") or "").strip().upper()[:1]
            if sx not in rows:
                continue
            try:
                rows[sx][round(float(r["edad"]), 1)] = tuple(float(r[k]) for k in ("b0", "b1", "b2", "b3"))
            except (TypeError, ValueError, KeyError):
                raise ValueError(f"Fila incompleta en {p.name}: {r}") from None
    for sx, t in rows.items():
        miss = [a for a in AGES if a not in t]
        if miss:
            raise ValueError(f"{p.name}: faltan edades para el sexo {sx}: {miss}")
    return {sx: [(a, *rows[sx][a]) for a in AGES] for sx in rows}


@lru_cache(maxsize=1)
def table():
    return load()


def coefficients(tab: dict, sex: str, age: float):
    if age < AGES[0] or age > AGES[-1]:
        raise NoCalculable(f"No calculable con Khamis–Roche: edad fuera del rango del método "
                           f"({AGES[0]:.1f}–{AGES[-1]:.1f} años)".replace(".", ","))
    rows = tab[sex]
    for (a0, *c0), (a1, *c1) in zip(rows, rows[1:]):
        if a0 <= age <= a1:
            if age == a0:
                return tuple(c0)
            if age == a1:
                return tuple(c1)
            f = (age - a0) / (a1 - a0)
            return tuple(x + f * (y - x) for x, y in zip(c0, c1))
    return tuple(rows[-1][1:])


def predict(talla_cm, peso_kg, madre_cm, padre_cm, sex, age, tab: dict | None = None) -> dict:
    """Talla adulta predicha (cm) y % alcanzado. Lanza NoCalculable con el motivo."""
    tab = tab if tab is not None else table()
    if tab is None:
        raise NoCalculable("No calculable con Khamis–Roche: falta la tabla de coeficientes de la fe de erratas "
                           "de 1995 (pfk/assets/khamis_roche_1995.csv)")
    falt = [n for n, v in (("talla de la madre", madre_cm), ("talla del padre", padre_cm),
                           ("estatura", talla_cm), ("masa corporal", peso_kg)) if not v]
    if sex not in ("M", "F"):
        falt.append("sexo")
    if age is None:
        falt.append("edad")
    if falt:
        raise NoCalculable("No calculable con Khamis–Roche: falta " + ", ".join(falt))
    b0, b1, b2, b3 = coefficients(tab, sex, age)
    mid_in = (madre_cm + padre_cm) / 2 / IN
    pred = (b0 + b1 * talla_cm / IN + b2 * peso_kg / LB + b3 * mid_in) * IN
    return {"talla_adulta": pred, "pct": 100 * talla_cm / pred, "metodo": METHOD}
