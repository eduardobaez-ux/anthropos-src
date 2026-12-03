"""Error típico de Hopkins: valores de referencia, coherencia con el ETM y paridad Python ↔ web."""
import json
import math
import random
import shutil
import subprocess
import statistics as stx
from pathlib import Path

import pytest

from pfk import reliability as RL
from pfk.model import Evaluation, Options
from pfk.tracking import build_tracking
from tests._ficticio import serie as ficticio_series

ROOT = Path(__file__).resolve().parents[1]


def test_quantiles_exact():
    # tablas: χ²(0,95; 4) = 9,4877; χ²(0,05; 4) = 0,7107; χ²(0,95; 9) = 16,919; t(0,975; 9) = 2,2622
    assert math.isclose(RL.chi2_q(0.95, 4), 9.4877, abs_tol=1e-3)
    assert math.isclose(RL.chi2_q(0.05, 4), 0.7107, abs_tol=1e-3)
    assert math.isclose(RL.chi2_q(0.95, 9), 16.919, abs_tol=1e-3)
    assert math.isclose(RL.t_q975(9), 2.2622, abs_tol=2e-3)


def test_two_days_equals_sd_of_differences():
    Y = [[10.2, 10.8], [8.1, 7.9], [15.3, 16.0], [12.0, 12.4], [9.5, 9.1], [20.1, 21.0], [7.7, 8.0]]
    r = RL.typical_error(Y)
    d = [b - a for a, b in Y]
    assert math.isclose(r["te"], stx.stdev(d) / math.sqrt(2), rel_tol=1e-12)
    assert math.isclose(r["sesgo"], stx.mean(d), rel_tol=1e-12)
    assert math.isclose(r["cmd"], 1.959964 * math.sqrt(2) * r["te"], rel_tol=1e-12)


def test_bias_inflates_isak_tem_but_not_typical_error():
    random.seed(3)
    base = [random.uniform(8, 25) for _ in range(15)]
    Y = [[x, x + 1.0 + random.gauss(0, 0.2)] for x in base]          # +1 mm sistemático el día 2
    Y0 = [[a, b - 1.0] for a, b in Y]                                  # mismo ruido, sin sesgo
    r, r0 = RL.typical_error(Y), RL.typical_error(Y0)
    assert math.isclose(r["te"], r0["te"], rel_tol=1e-9)              # TE no cambia con el sesgo
    assert r["tem_isak"] > 2 * r0["tem_isak"]                          # el ETM ISAK sí
    assert r["sesgo_relevante"] and not r0["sesgo_relevante"]


def test_three_days_anova():
    Y = [[10, 11, 10.5], [20, 19.5, 20.4], [15, 15.2, 14.6], [12, 12.9, 12.2], [18, 17.6, 18.3]]
    r = RL.typical_error(Y)
    assert r["k"] == 3 and r["te"] > 0 and r["te_lo"] < r["te"] < r["te_hi"]


def _study():
    evs = ficticio_series()
    random.seed(5)
    subs = []
    for i, e in enumerate(evs * 4):
        V = {k: v * random.uniform(0.9, 1.1) for k, v in e.V.items() if v is not None}
        V2 = {k: v * (1 + random.gauss(0, 0.03 if k in ("tri", "sub", "supra", "abd", "mus_p", "pan_p", "bic", "cres") else 0.005))
              for k, v in V.items()}
        subs.append({"id": f"S{i}", "sexo": e.sex, "edad": e.age, "dias": [V, V2]})
    return {"id": "t", "fecha": "2026-11-01", "sujetos": subs}


def test_tracking_uses_study_and_can_disable_cmd():
    st = _study()
    res = RL.analyze(st)
    assert res["n"] >= 10 and "tri" in res["raw"] and "s6" in res["derived"]
    rel = dict(res, label="estudio de prueba")
    evs = ficticio_series()
    T = build_tracking(evs, Options(), reliability=rel, n_mc=200)
    assert T.tem_raw.loc["tri", "fuente"].startswith("estudio de prueba")
    assert T.mdc_src["s6"].startswith("error típico directo")
    Toff = build_tracking(evs, Options(), reliability=rel, n_mc=50, cmd_on=False)
    assert Toff.mdc.isna().all() and not Toff.cmd_on
    assert Toff.changes()["real"].isna().all()


@pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")
def test_web_matches_python():
    st = _study()
    js = ("const A=require(process.argv[1]);let b='';process.stdin.on('data',d=>b+=d).on('end',()=>{"
          "process.stdout.write(JSON.stringify(A.analyzeStudy(JSON.parse(b),'n2',false)));});")
    out = subprocess.run(["node", "-e", js, str(ROOT / "web_src" / "engine.js")], input=json.dumps(st),
                         capture_output=True, text=True, check=True)
    w = json.loads(out.stdout)
    p = RL.analyze(st)
    assert set(w["raw"]) == set(p["raw"]) and set(w["derived"]) == set(p["derived"])
    for part in ("raw", "derived"):
        for k, r in p[part].items():
            q = w[part][k]
            for a, b in (("te", "te"), ("pct", "pct"), ("sesgo", "sesgo"), ("icc", "icc"), ("te_hi", "teHi"), ("te_lo", "teLo")):
                if r[a] is None:
                    assert q[b] is None
                else:
                    assert math.isclose(r[a], q[b], rel_tol=1e-6, abs_tol=1e-9), (part, k, a)


def test_pairs_from_database():
    import datetime as dt
    from tests._ficticio import evaluacion
    evs = []
    for i in range(6):
        a, b = evaluacion(i), evaluacion(i)
        a.name = b.name = f"Sujeto {i}"
        a.evaluator = b.evaluator = "Ana Pérez"
        b.date = a.date + dt.timedelta(days=5)
        b.uid = a.uid + "b"
        evs += [a, b]
    subs = RL.from_evaluations(evs, max_days=14, evaluator="ana perez")
    assert len(subs) == 6 and all(len(s["dias"]) == 2 for s in subs)
    assert RL.from_evaluations(evs, max_days=3) == []
    assert RL.from_evaluations(evs, evaluator="Otro") == []


def test_master_template_roundtrip():
    """Planilla maestra: se genera con las variables elegidas, se completa y se lee (valor final ISAK por día)."""
    import io
    import openpyxl
    data = RL.build_template(["peso", "tri", "brel"], days=2, reps=3, n=6, evaluator="Prueba")
    wb = openpyxl.load_workbook(io.BytesIO(data))
    ws = wb.active
    cols = [c.value for c in ws[2]]
    assert cols[:6] == ["sujeto", "sexo", "nacimiento", "edad", "fecha_d1", "fecha_d2"]
    assert "tri_d2_m3" in cols and "cab_d1_m1" not in cols and wb["Instrucciones"]["A1"].value
    for i in range(6):
        r = 4 + i
        vals = {"sujeto": f"P{i}", "sexo": "M", "nacimiento": "2004-05-01", "fecha_d1": "2026-11-02",
                "fecha_d2": "2026-11-09"}
        for k, b in (("peso", 70), ("tri", 9), ("brel", 31)):
            for d in (1, 2):
                for m, dv in zip((1, 2, 3), (0.0, 0.4, 0.1)):
                    vals[f"{k}_d{d}_m{m}"] = b + i + dv + (0.2 if d == 2 else 0)
        for j, c in enumerate(cols, start=1):
            if c in vals:
                ws.cell(r, j, vals[c])
    buf = io.BytesIO()
    wb.save(buf)
    subs, warns = RL.parse_template(buf.getvalue())
    assert not warns and len(subs) == 6
    s0 = subs[0]
    assert s0["dias"][0]["tri"] == pytest.approx(9.1)                   # mediana de 9,0 · 9,4 · 9,1
    assert s0["dias"][1]["tri"] == pytest.approx(9.3)
    assert s0["sexo"] == "M" and 22 < s0["edad"] < 23 and s0["fechas"] == ["2026-11-02", "2026-11-09"]
    assert RL.analyze({"sujetos": subs})["n"] == 6
    # formato antiguo «tri_d1» (una medida por día) también se acepta
    old = [["sujeto", "sexo", "edad", "tri_d1", "tri_d2"]] + [[f"S{i}", "F", 20, 10 + i, 10.2 + i] for i in range(5)]
    subs2, _ = RL.parse_rows(old)
    assert len(subs2) == 5 and subs2[0]["dias"][1]["tri"] == pytest.approx(10.2)
