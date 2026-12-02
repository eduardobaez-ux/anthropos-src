"""Perfiles por edad: ecuaciones de maduración y cortes del adulto mayor (valores calculados a mano)."""
import datetime as dt
import math

from pfk import perfiles as P
from pfk import protocols as PR
from pfk import report as RP
from pfk.model import Evaluation


def _row(rows, i):
    return next(r for r in rows if r["id"] == i)


def test_maturity_offsets_hand_checked():
    # niño de 13 años: 155 cm, 45 kg, talla sentado 78 cm (pierna 77 cm)
    V = dict(peso=45, talla=155, sentado=78)
    r = P.evaluar(P.NINOS, V, "M", 13.0)
    mirw = -9.236 + 0.0002708 * 77 * 78 - 0.001663 * 13 * 77 + 0.007216 * 13 * 78 + 0.02292 * (45 / 155 * 100)
    assert math.isclose(_row(r, "mo_mirwald")["valor"], mirw, rel_tol=1e-12)
    assert math.isclose(_row(r, "mo_moore")["valor"], -8.128741 + 0.0070346 * 13 * 78, rel_tol=1e-12)
    assert math.isclose(_row(r, "aphv_moore")["valor"], 13 - (-8.128741 + 0.0070346 * 13 * 78), rel_tol=1e-12)
    # niña de 12 años: Moore usa la estatura
    r = P.evaluar(P.NINOS, dict(peso=40, talla=150, sentado=78), "F", 12.0)
    assert math.isclose(_row(r, "mo_moore")["valor"], -7.709133 + 0.0042232 * 12 * 150, rel_tol=1e-12)


def test_maturity_categories_and_missing_inputs():
    assert P.madurez(-1.5)[0].startswith("antes") and P.madurez(0.2)[0].startswith("alrededor")
    assert P.madurez(1.4)[0].startswith("después")
    r = P.evaluar(P.NINOS, dict(peso=45, talla=155), "M", 13.0)
    assert _row(r, "mo_mirwald")["valor"] is None and "sentado" in _row(r, "mo_mirwald")["faltan"]
    r = P.evaluar(P.NINOS, dict(peso=45, talla=155, sentado=78), "M", None)
    assert "edad" in _row(r, "mo_moore")["faltan"]


def test_out_of_range_age_gives_alert_not_silence():
    r = P.evaluar(P.NINOS, dict(peso=60, talla=175, sentado=90), "M", 17.5)
    m = _row(r, "mo_moore")
    assert m["valor"] is not None and any("fuera del rango" in a for a in m["alertas"])


def test_older_adult_cutpoints():
    V = dict(peso=68, talla=160, brel=28, tri=14, mmed=48, mus_p=18, pan=32.5, pan_p=12, cin=95)
    r = P.evaluar(P.ADULTO_MAYOR, V, "F", 72)
    assert _row(r, "imc")["categoria"].startswith("normal")
    assert "AWGS" in _row(r, "pan")["categoria"] and _row(r, "pan")["nivel"] == "alerta"
    assert "OMS" in _row(r, "cin")["categoria"]
    assert math.isclose(_row(r, "amb_c")["valor"], (28 - math.pi * 1.4) ** 2 / (4 * math.pi) - 6.5, rel_tol=1e-12)
    assert P._pant(30.5, "M", 70)[1] == "riesgo" and P._pant(33.5, "M", 70)[1] == "alerta"
    assert P._pant(33.5, "F", 70)[1] == "ok"
    assert P._imc_am(22.9, "M", 70)[0].startswith("bajo") and P._imc_am(32, "M", 70)[0].startswith("obesidad")
    assert P._smi_cat(8.5, "M", 70)[1] == "riesgo" and P._smi_cat(9.0, "M", 70)[1] == "alerta"


def test_profile_by_age_and_protocols():
    assert P.perfil_por_edad(12).id == "ninos" and P.perfil_por_edad(70).id == "adulto_mayor"
    assert P.perfil_por_edad(35) is None and P.perfil_por_edad(None) is None
    assert PR.get("ninos").perfil == "ninos" and "perfil" in PR.get("adulto_mayor").sections_ind
    ev = Evaluation(name="x", sex="F", date=dt.date(2026, 3, 1), birth=dt.date(1954, 1, 1),
                    M={k: [v] for k, v in dict(peso=68, talla=160, pan=32.5, cin=95).items()}, protocol="adulto_mayor")
    html = RP.individual_report(ev)
    assert "Perfil por edad: Adulto mayor" in html and "posible sarcopenia" in html


def test_web_profiles_match_python():
    import json
    import shutil
    import subprocess
    from pathlib import Path
    import pytest
    if shutil.which("node") is None:
        pytest.skip("node no disponible")
    root = Path(__file__).resolve().parents[1]
    cases = [("ninos", dict(peso=45, talla=155, sentado=78, tri=10, pan_p=11, cin=64), "M", 13.0),
             ("ninos", dict(peso=40, talla=150, sentado=78, tri=12, pan_p=12, cin=80), "F", 17.2),
             ("ninos", dict(peso=40, talla=150), "F", 12.0),
             ("adulto_mayor", dict(peso=68, talla=160, brel=28, tri=14, mmed=48, mus_p=18, pan=32.5, pan_p=12, cin=95), "F", 72),
             ("adulto_mayor", dict(peso=58, talla=170, brel=24, tri=6, mmed=44, mus_p=8, pan=30.5, pan_p=6, cin=84), "M", 85),
             ("adulto_mayor", dict(peso=95, talla=165, pan=38, cin=110), "M", 66)]
    js = ("const A=require(process.argv[1]);const fs=require('fs');A.REF.oms=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));"
          "let b='';process.stdin.on('data',d=>b+=d).on('end',()=>{"
          "process.stdout.write(JSON.stringify(JSON.parse(b).map(c=>A.evaluarPerfil(A.PERFILES[c[0]],c[1],c[2],c[3]))));});")
    out = json.loads(subprocess.run(["node", "-e", js, str(root / "web_src" / "engine.js"),
                                     str(root / "pfk" / "assets" / "oms2007_imc.json")], input=json.dumps(cases),
                                    capture_output=True, text=True, check=True).stdout)
    for (pid, V, sx, age), w in zip(cases, out):
        p = P.evaluar(P.PERFILES[pid], V, sx, age)
        assert [r["id"] for r in p] == [r["id"] for r in w]
        for a, b in zip(p, w):
            for k in ("categoria", "nivel", "alertas", "faltan", "nota", "cita", "motivo"):
                assert a[k] == b[k], (pid, a["id"], k)
            assert (a["valor"] is None) == (b["valor"] is None), (pid, a["id"])
            if a["valor"] is not None:
                assert math.isclose(a["valor"], b["valor"], rel_tol=1e-12), (pid, a["id"])
