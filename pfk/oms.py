"""IMC para la edad, referencia OMS 2007 (5–19 años): puntaje z, percentil y clasificación.

Cálculo según «Computation of centiles and z-scores for height-for-age, weight-for-age and BMI-for-age»
(OMS) y la macro oficial who2007:

* Edad en meses = días / 30,4375 (= años decimales × 12). Rango: 61 a 228 meses (tablas expandidas).
  Entre meses enteros, L, M y S se interpolan linealmente; no se extrapola fuera del rango.
* z = ((IMC/M)^L − 1) / (L·S). Si |z| > 3 se aplica el LMS restringido de la OMS:
  z* = ±3 + (IMC − SD3) / (SD3 − SD2)   [o (SD2 − SD3) en el extremo inferior],
  con SDk = M·(1 + L·S·k)^(1/L).
* |z| > 5: valor biológicamente improbable (bandera de AnthroPlus); se informa con alerta.
* Clasificación OMS 2007 (de Onis et al., 2007): z > +2 obesidad; z > +1 sobrepeso; z < −3 delgadez
  severa; z < −2 delgadez; el resto, normal. La norma MINSAL usa además el estadio de Tanner en la
  adolescencia; Anthropos no lo registra, así que esa categoría queda pendiente.
* Menores de 61 meses: corresponde el estándar OMS 2006 (no incorporado); no se calcula.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

ASSET = Path(__file__).resolve().parent / "assets" / "oms2007_imc.json"
REF = "OMS 2007, IMC para la edad (5–19 años)"
LO, HI = 61, 228


class NoCalculable(ValueError):
    """El valor no se puede calcular; el mensaje dice por qué."""


@lru_cache(maxsize=1)
def table() -> dict:
    return json.loads(ASSET.read_text(encoding="utf-8"))


def months_of(age_years: float) -> float:
    return age_years * 12


def lms(sex: str, months: float):
    t = table()["sexo"][sex]
    if months < LO or months > HI:
        raise NoCalculable(f"edad fuera de la referencia OMS 2007 ({LO}–{HI} meses)")
    i = int(math.floor(months)) - LO
    f = months - math.floor(months)
    if f == 0 or i + 1 >= len(t["mes"]):
        return t["L"][i], t["M"][i], t["S"][i]
    return tuple(t[k][i] + f * (t[k][i + 1] - t[k][i]) for k in ("L", "M", "S"))


def _sd(L, M, S, k):
    return M * (1 + L * S * k) ** (1 / L)


def zscore(bmi: float, sex: str, months: float) -> float:
    L, M, S = lms(sex, months)
    z = ((bmi / M) ** L - 1) / (L * S)
    if z > 3:
        sd3, sd2 = _sd(L, M, S, 3), _sd(L, M, S, 2)
        z = 3 + (bmi - sd3) / (sd3 - sd2)
    elif z < -3:
        sd3, sd2 = _sd(L, M, S, -3), _sd(L, M, S, -2)
        z = -3 + (bmi - sd3) / (sd2 - sd3)
    return z


def percentile(z: float) -> float:
    return 50 * (1 + math.erf(z / math.sqrt(2)))


def who_category(z: float):
    if z > 2:
        return ("obesidad (> +2 DE)", "riesgo")
    if z > 1:
        return ("sobrepeso (> +1 DE)", "alerta")
    if z < -3:
        return ("delgadez severa (< −3 DE)", "riesgo")
    if z < -2:
        return ("delgadez (< −2 DE)", "riesgo")
    return ("normal (−2 a +1 DE)", "ok")


def bmi_for_age(peso, talla_cm, sex, age_years) -> dict:
    """Resultado completo; lanza NoCalculable con el motivo si no se puede."""
    if sex not in ("M", "F"):
        raise NoCalculable("falta el sexo")
    if age_years is None:
        raise NoCalculable("falta la edad (fecha de nacimiento y de evaluación)")
    if not peso or not talla_cm:
        raise NoCalculable("faltan la masa corporal o la estatura")
    m = months_of(age_years)
    if m < LO:
        raise NoCalculable("menor de 61 meses: corresponde el estándar OMS 2006 (no incorporado)")
    if m > HI:
        raise NoCalculable(f"mayor de {HI} meses (19 años): fuera de la referencia OMS 2007")
    bmi = peso / (talla_cm / 100) ** 2
    z = zscore(bmi, sex, m)
    cat, lvl = who_category(z)
    return {"imc": bmi, "z": z, "percentil": percentile(z), "meses": m, "categoria": cat, "nivel": lvl,
            "referencia": REF, "improbable": abs(z) > 5}


def curves(sex: str):
    """Líneas oficiales −3…+3 DE por mes (para el gráfico; sin extrapolar)."""
    t = table()["sexo"][sex]
    return [m / 12 for m in t["mes"]], {int(k): v for k, v in t["sd"].items() if abs(int(k)) <= 3}
