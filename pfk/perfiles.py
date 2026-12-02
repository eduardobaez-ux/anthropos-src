"""Perfiles de evaluación por grupo de edad: niños y jóvenes, y adulto mayor.

Cada indicador declara su cita, la población en que se validó, el rango de edad, las variables que
necesita y, si corresponde, sus puntos de corte. Si la persona cae fuera del rango de validación,
el resultado se entrega con una alerta en vez de omitirse. Para agregar una ecuación basta con
sumar un `Indicador` a la lista del perfil (el motor y los informes no cambian).

Referencias
-----------
de Onis M, Onyango AW, Borghi E, et al. (2007). Bull World Health Organ 85(9):660-667 (referencia OMS 2007).
Khamis HJ, Roche AF (1994). Pediatrics 94(4):504-507; fe de erratas: Pediatrics 1995;95(3):457.
Mirwald RL, Baxter-Jones ADG, Bailey DA, Beunen GP (2002). Med Sci Sports Exerc 34(4):689-694.
Moore SA, McKay HA, Macdonald H, et al. (2015). Med Sci Sports Exerc 47(8):1755-1764.
Slaughter MH, Lohman TG, Boileau RA, et al. (1988). Hum Biol 60(5):709-723.
McCarthy HD, Ashwell M (2006). Int J Obes 30(6):988-992 (cintura/estatura ≥ 0,5).
Ashwell M, Gunn P, Gibson S (2012). Obes Rev 13(3):275-286.
Chen LK, Woo J, Assantachai P, et al. (2020). AWGS 2019. J Am Med Dir Assoc 21(3):300-307.
Guigoz Y, Vellas B, Garry PJ (1996). Mini Nutritional Assessment. Nutr Rev 54(1):S59-S65.
International Diabetes Federation (2006). The IDF consensus worldwide definition of the metabolic syndrome.
WHO (2008). Waist circumference and waist–hip ratio: report of a WHO expert consultation.
MINSAL Chile. Norma técnica de evaluación nutricional del adulto mayor (IMC: < 23, 23–27,9, 28–31,9, ≥ 32).
Lipschitz DA (1994). Prim Care 21(1):55-67.
Heymsfield SB, McManus C, Smith J, et al. (1982). Am J Clin Nutr 36(4):680-690.
Lee RC, Wang Z, Heo M, et al. (2000). Am J Clin Nutr 72(3):796-803.
Janssen I, Baumgartner RN, Ross R, et al. (2004). Am J Epidemiol 159(4):413-421.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

from . import engine as E
from . import khamis_roche as KR
from . import oms as OMS

isf = E.isf
LABELS = {"talla_madre": "talla de la madre", "talla_padre": "talla del padre", "edad": "edad", "sexo": "sexo"}


@dataclass(frozen=True)
class Indicador:
    id: str
    nombre: str
    grupo: str
    unidad: str
    dec: int
    needs: tuple
    fn: Callable                       # (V, sexo, edad) -> valor | None
    cita: str
    poblacion: str = ""
    sexo: str = "MF"
    needs_age: bool = False
    edad: tuple | None = None          # rango de validación (años)
    interpreta: Callable | None = None  # (valor, sexo, edad) -> (categoría, nivel: ok|alerta|riesgo|info)
    nota: str = ""


@dataclass(frozen=True)
class Perfil:
    id: str
    nombre: str
    edad: tuple                        # rango de edad del perfil (años) [lo, hi)
    descripcion: str
    indicadores: list = field(default_factory=list)


# ------------------------------------------------------------------ niños y jóvenes
def _ll(V):
    return V["talla"] - V["sentado"]


def mirwald(V, sexo, edad):
    """Maturity offset (años desde el pico de velocidad de crecimiento; negativo = antes del PHV)."""
    A, H, W, SH = edad, V["talla"], V["peso"], V["sentado"]
    LL = H - SH
    if sexo == "M":
        return (-9.236 + 0.0002708 * LL * SH - 0.001663 * A * LL + 0.007216 * A * SH + 0.02292 * (W / H * 100))
    return (-9.376 + 0.0001882 * LL * SH + 0.0022 * A * LL + 0.005841 * A * SH - 0.002658 * A * W
            + 0.07693 * (W / H * 100))


def moore(V, sexo, edad):
    """Maturity offset de Moore et al. (2015): niños con talla sentado, niñas con estatura."""
    if sexo == "M":
        return -8.128741 + 0.0070346 * (edad * V["sentado"])
    return -7.709133 + 0.0042232 * (edad * V["talla"])


def madurez(mo):
    if mo is None:
        return None
    if mo < -1:
        return ("antes del PHV (pre-PHV)", "info")
    if mo <= 1:
        return ("alrededor del PHV (circa-PHV)", "alerta")
    return ("después del PHV (post-PHV)", "info")


def _moore_needs(sexo):
    return ("sentado",) if sexo == "M" else ("talla",)


def _imc_oms(V, s, a):
    return OMS.bmi_for_age(V["peso"], V["talla"], s, a)["z"]


def _imc_oms_cat(z, s, a):
    cat, lvl = OMS.who_category(z)
    return (f"{cat} · percentil {OMS.percentile(z):.1f}".replace(".", ","), lvl)


def _kr(V, s, a):
    return KR.predict(V.get("talla"), V.get("peso"), V.get("talla_madre"), V.get("talla_padre"), s, a)


def _ict(v, sexo, edad):
    return ("≥ 0,5: riesgo cardiometabólico aumentado", "riesgo") if v >= 0.5 else ("< 0,5", "ok")


def _slaughter(V, sexo, edad):
    s = V["tri"] + V["pan_p"]
    return 0.735 * s + 1.0 if sexo == "M" else 0.610 * s + 5.1


NINOS = Perfil(
    "ninos", "Niños y jóvenes", (5, 18),
    "Maduración somática (offset de madurez y edad del PHV), adiposidad con ecuaciones pediátricas y "
    "riesgo cardiometabólico. Necesita fecha de nacimiento y talla sentado.",
    [
        Indicador("mo_moore", "Offset de madurez (Moore et al., 2015)", "Maduración", "años", 2,
                  (), lambda V, s, a: moore(V, s, a), "Moore et al., 2015",
                  "Niños y niñas canadienses; validación longitudinal.", needs_age=True, edad=(8, 16),
                  interpreta=lambda v, s, a: madurez(v),
                  nota="Años respecto del pico de velocidad de crecimiento (PHV). Error ≈ ±1 año; más precisa "
                       "cerca del PHV. Niños: edad × talla sentado; niñas: edad × estatura."),
        Indicador("aphv_moore", "Edad estimada del PHV (Moore)", "Maduración", "años", 1,
                  (), lambda V, s, a: a - moore(V, s, a), "Moore et al., 2015",
                  needs_age=True, edad=(8, 16), nota="Edad cronológica − offset de madurez."),
        Indicador("mo_mirwald", "Offset de madurez (Mirwald et al., 2002)", "Maduración", "años", 2,
                  ("peso", "talla", "sentado"), mirwald, "Mirwald et al., 2002",
                  "Estudio longitudinal de Saskatchewan y Leuven.", needs_age=True, edad=(8, 16),
                  interpreta=lambda v, s, a: madurez(v),
                  nota="Error estándar ≈ 0,6 años; sobrestima el offset en quienes maduran temprano y lo "
                       "subestima en quienes maduran tarde."),
        Indicador("aphv_mirwald", "Edad estimada del PHV (Mirwald)", "Maduración", "años", 1,
                  ("peso", "talla", "sentado"), lambda V, s, a: a - mirwald(V, s, a), "Mirwald et al., 2002",
                  needs_age=True, edad=(8, 16), nota="Edad cronológica − offset de madurez."),
        Indicador("imc", "Índice de masa corporal", "Crecimiento (OMS 2007)", "kg·m⁻²", 1, ("peso", "talla"),
                  lambda V, s, a: V["peso"] / (V["talla"] / 100) ** 2, "Índice clásico"),
        Indicador("imc_oms", "IMC para la edad (puntaje z, OMS 2007)", "Crecimiento (OMS 2007)", "z", 2,
                  ("peso", "talla"), _imc_oms, "OMS 2007 (de Onis et al., 2007)",
                  "Referencia internacional de 5 a 19 años (61–228 meses).", needs_age=True, interpreta=_imc_oms_cat,
                  nota="LMS de las tablas oficiales; más allá de ±3 DE, el método restringido de la OMS. Categoría OMS: "
                       "> +2 obesidad, > +1 sobrepeso, < −2 delgadez, < −3 delgadez severa. La categoría MINSAL "
                       "queda pendiente: en la adolescencia usa el estadio de Tanner, que Anthropos no registra."),
        Indicador("talla_adulta", "Talla adulta predicha (Khamis–Roche, tablas corregidas de 1995)", "Talla adulta",
                  "cm", 1, ("talla", "peso"), lambda V, s, a: _kr(V, s, a)["talla_adulta"], "Khamis y Roche, 1994; 1995",
                  "Niños sanos blancos de EE. UU. (Fels Longitudinal Study), 4 a 17,5 años.", needs_age=True,
                  edad=(4, 17.5),
                  nota="Usa la estatura y el peso actuales y la talla media de los padres biológicos. Desarrollado en "
                       "población estadounidense: su precisión puede variar en otras poblaciones."),
        Indicador("pct_talla_adulta", "Porcentaje de talla adulta predicha alcanzado", "Talla adulta", "%", 1,
                  ("talla", "peso"), lambda V, s, a: _kr(V, s, a)["pct"], "Khamis y Roche, 1994; 1995",
                  needs_age=True, edad=(4, 17.5), nota="100 × estatura actual / talla adulta predicha."),
        Indicador("cor", "Índice córmico", "Proporción", "%", 1, ("talla", "sentado"),
                  lambda V, s, a: V["sentado"] / V["talla"] * 100, "Índice clásico",
                  nota="Talla sentado / estatura × 100. Disminuye durante el estirón (las piernas crecen antes)."),
        Indicador("slau", "% grasa (Slaughter et al., 1988; tríceps + pantorrilla)", "Adiposidad", "%", 1,
                  ("tri", "pan_p"), _slaughter, "Slaughter et al., 1988", "Niños y adolescentes de 8 a 18 años.",
                  edad=(8, 18), nota="Niños: 0,735 · Σ + 1,0; niñas: 0,610 · Σ + 5,1."),
        Indicador("ict", "Índice cintura/estatura", "Riesgo cardiometabólico", "", 3, ("cin", "talla"),
                  lambda V, s, a: V["cin"] / V["talla"], "McCarthy y Ashwell, 2006", "Niños y adolescentes.",
                  interpreta=_ict, nota="Punto de corte 0,5 («mantén tu cintura en menos de la mitad de tu estatura»)."),
    ])


# ------------------------------------------------------------------ adulto mayor
def _imc(V, s, a):
    return V["peso"] / (V["talla"] / 100) ** 2


def _imc_am(v, s, a):
    if v < 23:
        return ("bajo peso (< 23)", "riesgo")
    if v < 28:
        return ("normal (23–27,9)", "ok")
    if v < 32:
        return ("sobrepeso (28–31,9)", "alerta")
    return ("obesidad (≥ 32)", "riesgo")


def _pant(v, s, a):
    if v < 31:
        return ("< 31 cm: riesgo nutricional (MNA) y posible sarcopenia", "riesgo")
    lim = 34 if s == "M" else 33
    if v < lim:
        return (f"< {lim} cm: posible sarcopenia (AWGS 2019)", "alerta")
    return (f"≥ {lim} cm", "ok")


def _cint(v, s, a):
    idf, who = (90, 102) if s == "M" else (80, 88)
    if v >= who:
        return (f"≥ {who} cm: riesgo sustancialmente aumentado (OMS)", "riesgo")
    if v >= idf:
        return (f"≥ {idf} cm: obesidad abdominal (FID, Sudamérica)", "alerta")
    return (f"< {idf} cm", "ok")


def _amb_c(V, s, a):
    area = (V["brel"] - math.pi * V["tri"] / 10) ** 2 / (4 * math.pi)
    return area - (10 if s == "M" else 6.5)


def _lee(V, s, a):
    L = E.lee_smm(V, s, a)
    return L["smm"] if L.get("ok") else None


def _smi(V, s, a):
    m = _lee(V, s, a)
    return m / (V["talla"] / 100) ** 2 if m is not None else None


def _smi_cat(v, s, a):
    sev, mod = (8.50, 10.75) if s == "M" else (5.75, 6.75)
    if v <= sev:
        return (f"≤ {E_fmt(sev)}: compatible con sarcopenia severa", "riesgo")
    if v <= mod:
        return (f"≤ {E_fmt(mod)}: compatible con sarcopenia moderada", "alerta")
    return (f"> {E_fmt(mod)}", "ok")


def E_fmt(v):
    return f"{v:.2f}".replace(".", ",")


LEE_NEEDS = ("peso", "talla", "brel", "tri", "mmed", "mus_p", "pan", "pan_p")

ADULTO_MAYOR = Perfil(
    "adulto_mayor", "Adulto mayor", (60, 200),
    "Estado nutricional, tamizaje de sarcopenia y riesgo cardiometabólico con medidas de terreno.",
    [
        Indicador("imc", "IMC del adulto mayor", "Estado nutricional", "kg·m⁻²", 1, ("peso", "talla"), _imc,
                  "MINSAL Chile; Lipschitz, 1994", "Personas de 60 años o más.", edad=(60, 200), interpreta=_imc_am,
                  nota="Cortes para el adulto mayor (no los del adulto). Lipschitz (1994) usa < 22, 22–27, > 27."),
        Indicador("pan", "Perímetro de pantorrilla", "Tamizaje de sarcopenia", "cm", 1, ("pan",),
                  lambda V, s, a: V["pan"], "AWGS 2019 (Chen et al., 2020); MNA (Guigoz et al., 1996)",
                  "Adultos mayores.", interpreta=_pant,
                  nota="Herramienta de búsqueda de casos: un valor bajo indica evaluar fuerza y masa muscular, "
                       "no diagnostica sarcopenia por sí solo."),
        Indicador("cin", "Perímetro de cintura", "Riesgo cardiometabólico", "cm", 1, ("cin",),
                  lambda V, s, a: V["cin"], "FID, 2006; OMS, 2008", "Adultos; cortes FID para Sudamérica y Centroamérica.",
                  interpreta=_cint),
        Indicador("ict", "Índice cintura/estatura", "Riesgo cardiometabólico", "", 3, ("cin", "talla"),
                  lambda V, s, a: V["cin"] / V["talla"], "Ashwell et al., 2012", interpreta=_ict),
        Indicador("amb_c", "Área muscular del brazo corregida", "Masa muscular", "cm²", 1, ("brel", "tri"), _amb_c,
                  "Heymsfield et al., 1982", "Adultos; resta el área ósea (hombres 10 cm², mujeres 6,5 cm²).",
                  nota="Interpretar con percentiles de referencia de la población o frente a la evaluación anterior."),
        Indicador("lee", "Masa muscular esquelética (Lee et al., 2000)", "Masa muscular", "kg", 1, LEE_NEEDS, _lee,
                  "Lee et al., 2000", "Adultos de 20 a 81 años, no obesos.", needs_age=True, edad=(20, 81),
                  nota="Antropométrica: perímetros de brazo, muslo y pantorrilla corregidos por sus pliegues."),
        Indicador("smi", "Índice de masa muscular esquelética (Lee / estatura²)", "Masa muscular", "kg·m⁻²", 2,
                  LEE_NEEDS, _smi, "Janssen et al., 2004 (cortes)", "Cortes derivados con bioimpedancia.",
                  needs_age=True, edad=(60, 81), interpreta=_smi_cat,
                  nota="Los cortes de Janssen se obtuvieron con masa muscular por bioimpedancia: aplicados a la "
                       "estimación antropométrica de Lee son orientativos."),
    ])

PERFILES = {p.id: p for p in (NINOS, ADULTO_MAYOR)}


def perfil_por_edad(edad) -> Perfil | None:
    if not isf(edad):
        return None
    return next((p for p in PERFILES.values() if p.edad[0] <= edad < p.edad[1]), None)


def evaluar(perfil: Perfil, V: dict, sexo: str, edad) -> list[dict]:
    """Resultados de un perfil. Cada fila trae valor, interpretación, cita y alertas de validez."""
    out = []
    for ind in perfil.indicadores:
        if sexo and sexo not in ind.sexo:
            continue
        needs = ind.needs + (_moore_needs(sexo) if ind.id.endswith("_moore") else ())
        miss = [k for k in dict.fromkeys(needs) if not isf(V.get(k))]
        if ind.needs_age and not isf(edad):
            miss.append("edad")
        if not sexo:
            miss.append("sexo")
        row = {"id": ind.id, "nombre": ind.nombre, "grupo": ind.grupo, "unidad": ind.unidad, "dec": ind.dec,
               "cita": ind.cita, "poblacion": ind.poblacion, "nota": ind.nota, "valor": None, "categoria": "",
               "nivel": "", "alertas": [], "faltan": miss, "motivo": ""}
        if not miss:
            try:
                v = ind.fn(V, sexo, edad)
            except (OMS.NoCalculable, KR.NoCalculable) as e:
                v, row["motivo"] = None, str(e)
            except (ZeroDivisionError, TypeError, ValueError):
                v = None
            if v is not None and isf(v):
                row["valor"] = v
                if ind.interpreta:
                    c = ind.interpreta(v, sexo, edad)
                    if c:
                        row["categoria"], row["nivel"] = c
                if ind.edad and isf(edad) and not (ind.edad[0] <= edad <= ind.edad[1]):
                    row["alertas"].append(f"Edad fuera del rango de validación ({ind.edad[0]}–{ind.edad[1]} años).")
                if ind.id == "imc_oms" and abs(v) > 5:
                    row["alertas"].append("|z| > 5: valor biológicamente improbable (OMS); revisa peso y estatura.")
                if ind.id == "talla_adulta":
                    for who, lab in (("madre", "Talla de la madre"), ("padre", "Talla del padre")):
                        if V.get(f"origen_{who}") == "informada":
                            row["alertas"].append(f"{lab} informada, no medida.")
                if ind.id in ("lee", "smi") and isf(V.get("peso")) and _imc(V, sexo, edad) >= 30:
                    row["alertas"].append("Lee et al. se validó en adultos no obesos (IMC < 30).")
        out.append(row)
    return out
