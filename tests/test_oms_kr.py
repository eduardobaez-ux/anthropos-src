"""OMS 2007 (IMC para la edad) y Khamis–Roche: contra las tablas oficiales, reglas de edad, unidades y paridad web."""
import json
import math
import shutil
import subprocess
from pathlib import Path
from statistics import NormalDist

import pytest

from pfk import khamis_roche as KR
from pfk import oms as O
from pfk.model import Evaluation

ROOT = Path(__file__).resolve().parents[1]


def test_reproduces_official_sd_lines_including_restricted_tails():
    """Las líneas −4…+4 DE de las planillas OMS dan su puntaje z (±4 solo con el método restringido)."""
    for sx, t in O.table()["sexo"].items():
        for i, m in enumerate(t["mes"]):
            for k, v in t["sd"].items():
                assert abs(O.zscore(v[i], sx, m) - int(k)) < 1e-3, (sx, m, k)


def test_reproduces_official_percentiles_within_3sd():
    for sx, t in O.table()["sexo"].items():
        for i, m in enumerate(t["mes"]):
            for p, v in t["pct"].items():
                if p in ("0.1", "99.9"):      # más allá de ±3 DE la OMS publica el LMS sin restringir
                    continue
                assert abs(O.zscore(v[i], sx, m) - NormalDist().inv_cdf(float(p) / 100)) < 2e-3, (sx, m, p)


def test_age_rules_and_interpolation():
    with pytest.raises(O.NoCalculable, match="OMS 2006"):
        O.bmi_for_age(18, 110, "M", 60 / 12)
    assert O.bmi_for_age(18, 110, "M", 61 / 12)["z"] is not None
    assert O.bmi_for_age(20, 170, "F", 228 / 12)["z"] is not None
    with pytest.raises(O.NoCalculable, match="fuera de la referencia"):
        O.bmi_for_age(20, 170, "F", 228.5 / 12)
    t = O.table()["sexo"]["M"]
    L, M, S = O.lms("M", 100.5)
    i = 100 - 61
    assert math.isclose(M, (t["M"][i] + t["M"][i + 1]) / 2) and math.isclose(L, (t["L"][i] + t["L"][i + 1]) / 2)
    with pytest.raises(O.NoCalculable, match="falta el sexo"):
        O.bmi_for_age(18, 110, "", 8)


def test_restricted_method_and_flags():
    t = O.table()["sexo"]["F"]
    i, m = 120 - 61, 120
    sd3, sd2 = t["sd"]["3"][i], t["sd"]["2"][i]
    z = O.zscore(sd3 + 2 * (sd3 - sd2), "F", m)            # dos «escalones» más allá de +3 DE
    assert abs(z - 5) < 2e-3
    r = O.bmi_for_age(95, 140, "F", 10)                     # IMC 48,5 a los 10 años
    assert r["z"] > 5 and r["improbable"] and r["categoria"].startswith("obesidad")
    assert O.who_category(1.5)[0].startswith("sobrepeso") and O.who_category(-2.5)[0].startswith("delgadez")


def _synthetic_table():
    """Tabla de prueba (NO son los coeficientes de Khamis–Roche): b0 = edad, b1 = 1, b2 = 0, b3 = 0."""
    return {sx: [(a, a, 1.0, 0.0, 0.0) for a in KR.AGES] for sx in ("M", "F")}


def test_khamis_roche_interpolation_units_and_blocking():
    tab = _synthetic_table()
    assert KR.coefficients(tab, "M", 10.25) == pytest.approx((10.25, 1, 0, 0))
    r = KR.predict(150, 40, 160, 175, "M", 10.25, tab)
    assert r["talla_adulta"] == pytest.approx(150 + 10.25 * 2.54)       # b0 en pulgadas → cm
    assert r["pct"] == pytest.approx(100 * 150 / r["talla_adulta"])
    only_mid = {sx: [(a, 0.0, 0.0, 0.0, 1.0) for a in KR.AGES] for sx in "MF"}
    assert KR.predict(150, 40, 160, 176, "F", 9, only_mid)["talla_adulta"] == pytest.approx(168)
    only_w = {sx: [(a, 0.0, 0.0, 1.0, 0.0) for a in KR.AGES] for sx in "MF"}
    assert KR.predict(150, 45, 160, 176, "F", 9, only_w)["talla_adulta"] == pytest.approx(45 / 0.45359237 * 2.54)
    for age in (3.9, 17.6):
        with pytest.raises(KR.NoCalculable, match="fuera del rango"):
            KR.predict(150, 40, 160, 175, "M", age, tab)
    assert KR.predict(100, 18, 160, 175, "M", 4.0, tab)["talla_adulta"] == pytest.approx(100 + 4 * 2.54)
    with pytest.raises(KR.NoCalculable, match="talla del padre"):
        KR.predict(150, 40, 160, None, "M", 10, tab)


def test_khamis_roche_requires_complete_csv(tmp_path):
    p = tmp_path / "kr.csv"
    p.write_text("sexo,edad,b0,b1,b2,b3\nM,4.0,1,1,1,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="faltan edades"):
        KR.load(p)
    assert KR.load(tmp_path / "no_existe.csv") is None
    rows = ["sexo,edad,b0,b1,b2,b3"] + [f"{sx},{a},1,0.5,0.1,0.4" for sx in "MF" for a in KR.AGES]
    p.write_text("\n".join(rows), encoding="utf-8")
    assert len(KR.load(p)["F"]) == 28


def test_old_evaluations_still_load_and_new_fields_roundtrip():
    old = {"app": "pfk-python", "version": 1, "name": "x", "sex": "M", "date": "2026-01-01", "M": {"peso": [40]}}
    ev = Evaluation.from_dict(old)
    assert ev.talla_madre is None and ev.origen_padre == ""
    ev.talla_madre, ev.origen_madre = 161.5, "medida"
    ev2 = Evaluation.from_dict(ev.to_dict())
    assert ev2.talla_madre == 161.5 and ev2.origen_madre == "medida"
    web = {"info": {"iNombre": "y", "iSexo": "F", "iFecha": "2026-01-01", "iTMadre": "158,2", "iTPadreO": "informada"},
           "M": {"peso": [30]}}
    ev3 = Evaluation.from_dict(web)
    assert ev3.talla_madre == 158.2 and ev3.origen_padre == "informada"


@pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")
def test_web_matches_python():
    cases = [(15 + i * 0.37, 100 + i * 1.3, "MF"[i % 2], 5.1 + i * 0.29) for i in range(48)]
    cases += [(45, 140, "F", 10.0), (12, 135, "M", 11.0), (30, 120, "M", 7.5)]          # colas restringidas
    tab = {sx: [list(r) for r in rows] for sx, rows in _synthetic_table().items()}
    js = ("const A=require(process.argv[1]);const fs=require('fs');let b='';process.stdin.on('data',d=>b+=d).on('end',()=>{"
          "const o=JSON.parse(b);A.REF.oms=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));A.REF.kr=o.kr;"
          "process.stdout.write(JSON.stringify({z:o.c.map(c=>{const r=A.bmiForAge(c[0]/Math.pow(c[1]/100,2)*Math.pow(c[1]/100,2),c[1],c[2],c[3]);return [r.z,r.percentil,r.categoria];}),"
          "kr:o.c.map(c=>A.khamisRoche(c[1],c[0],160,175,c[2],Math.min(17.5,c[3])).talla_adulta)}));});")
    out = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "web_src" / "engine.js"), str(O.ASSET)],
                                    input=json.dumps({"c": cases, "kr": tab}), capture_output=True, text=True,
                                    check=True).stdout)
    for c, (z, p, cat), kr in zip(cases, out["z"], out["kr"]):
        r = O.bmi_for_age(c[0], c[1], c[2], c[3])
        assert math.isclose(r["z"], z, rel_tol=1e-12, abs_tol=1e-12) and cat == r["categoria"]
        assert abs(r["percentil"] - p) < 1e-4
        assert math.isclose(KR.predict(c[1], c[0], 160, 175, c[2], min(17.5, c[3]), _synthetic_table())["talla_adulta"], kr,
                            rel_tol=1e-12)
