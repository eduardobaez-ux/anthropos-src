"""Evaluaciones ficticias para las pruebas públicas (no corresponden a ninguna persona).

Base: el «Deportista ficticio» de la calculadora HTML original; las evaluaciones de seguimiento
son variaciones deterministas de esa base.
"""
import datetime as dt
import random

from pfk.model import Evaluation

BASE = {"peso": [75.6], "talla": [176.2], "sentado": [91.5], "env": [180.1], "tri": [8.2, 8.4, 8.3], "sub": [9.6, 9.9, 9.8],
        "bic": [3.6, 3.8, 3.7], "cres": [13.2, 13.8, 13.5], "supra": [7.4, 7.8, 7.5], "abd": [12.6, 13.4, 13.0],
        "mus_p": [10.2, 10.6, 10.4], "pan_p": [5.8, 6.0, 5.9], "cab": [56.8], "cue": [38.1], "brel": [31.2, 31.4],
        "bflex": [33.9, 34.1], "ant": [27.6, 27.8], "mun": [16.9, 17.0], "tor": [98.4, 98.8], "cin": [78.6, 78.9],
        "cad": [95.2, 95.6], "mmax": [57.4, 57.8], "mmed": [53.2, 53.4], "pan": [37.1, 37.3], "tob": [22.3, 22.4],
        "biac": [40.2, 40.4], "tort": [29.4, 29.6], "torap": [19.6, 19.8], "biil": [28.4, 28.6], "hum": [7.0, 7.0],
        "fem": [9.7, 9.8], "bie": [5.6, 5.6], "bim": [7.2, 7.3], "acr": [33.6, 33.8], "rad": [25.9, 26.1],
        "dac": [19.4, 19.5], "ilio": [98.2, 98.6], "troc": [90.4, 90.8], "trtib": [44.1, 44.3], "tibl": [46.2, 46.4],
        "tibm": [38.0, 38.2], "pie": [26.4, 26.6]}


def evaluacion(n=0, sexo="M"):
    """n = 0 es la base; n > 0 son evaluaciones posteriores con pequeños cambios reproducibles."""
    rnd = random.Random(1000 + n)
    M = {}
    for k, v in BASE.items():
        f = 1 + (rnd.uniform(-0.03, 0.03) if n else 0)
        M[k] = ([round(x * f, 1) for x in v] + [None] * 3)[:3]
    return Evaluation(name="Deportista ficticio", sex=sexo, date=dt.date(2025, 3, 1) + dt.timedelta(days=120 * n),
                      birth=dt.date(2001, 3, 15), activity="Judo", M=M, source=f"ficticio_{n}.json")


def serie(k=3, sexo="M"):
    return [evaluacion(i, sexo) for i in range(k)]
