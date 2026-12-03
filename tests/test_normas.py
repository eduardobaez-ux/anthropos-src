import datetime as dt
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from pfk import normas as N
from pfk.model import Evaluation, Options

ROOT = Path(__file__).resolve().parents[1]


def test_stats_y_percentiles_tipo7():
    s = N.stats([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    assert s["n"] == 10 and s["media"] == 5.5
    assert s["de"] == pytest.approx(3.0276503540974917)
    assert s["p"]["25"] == pytest.approx(3.25) and s["p"]["50"] == 5.5 and s["p"]["95"] == pytest.approx(9.55)
    assert s["asim"] == pytest.approx(0.0)
    assert N.stats([4, 5])["p"] == {}                 # n < 10: sin percentiles
    assert N.stats([None]) is None
    assert N.stats([1, 1, 1, 10])["asim"] > 1.5       # asimetría positiva
    assert N.estado(9) == "insuficiente" and N.estado(15) == "preliminar" and N.estado(20) == "ok"


ITEMS = [
    {"id": "a1", "sujeto": "Ana", "fecha": "2025-01-01", "sexo": "F", "edad": 20.5, "campos": {"Disciplina o actividad": "BJJ", "Nivel": "Nacional"}},
    {"id": "a2", "sujeto": "ana", "fecha": "2026-01-01", "sexo": "F", "edad": 21.5, "campos": {"Disciplina o actividad": "bjj", "Nivel": "Nacional"}},
    {"id": "b1", "sujeto": "Bea", "fecha": "2026-02-01", "sexo": "F", "edad": 35.9, "campos": {"Disciplina o actividad": "BJJ", "Nivel": "amateur"}},
    {"id": "c1", "sujeto": "Caro", "fecha": "2026-03-01", "sexo": "F", "edad": 36.0, "campos": {"Disciplina o actividad": "Fútbol"}},
    {"id": "d1", "sujeto": "Dani", "fecha": "", "sexo": "M", "edad": None, "campos": {"Disciplina o actividad": ""}},
]


def ids(f):
    return [it["id"] for it in N.select(ITEMS, f)]


def test_seleccion_un_dato_por_sujeto_y_filtros():
    assert ids({"campos": {"Disciplina o actividad": ["BJJ"]}}) == ["a2", "b1"]
    assert ids({"campos": {"Disciplina o actividad": ["BJJ"]}, "sujeto": "primera"}) == ["a1", "b1"]
    assert ids({"edad_min": 18, "edad_max": 35}) == ["a2", "b1"]          # 35,9 años cumplidos = 35
    assert ids({"sexo": "M"}) == ["d1"]
    assert ids({"campos": {"Disciplina o actividad": [""]}}) == ["d1"]    # población general
    assert ids({"campos": {"Nivel": ["NACIONAL"]}, "sujeto": "primera"}) == ["a1"]
    assert ids({"campos": {"Disciplina o actividad": ["futbol", "BJJ"]}, "edad_min": 36}) == ["c1"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")
def test_paridad_js():
    filtros = [{"campos": {"Disciplina o actividad": ["BJJ"]}}, {"campos": {"Disciplina o actividad": ["BJJ"]}, "sujeto": "primera"},
               {"edad_min": 18, "edad_max": 35}, {"campos": {"Disciplina o actividad": [""]}}, {"sexo": "F", "edad_min": 36}]
    vals = [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [3.2, 7.7, 1.1, 9.4, 5.5, 2.2, 8.8, 6.1, 4.0, 7.3, 2.9, 15.0], [4, 5], [1, 1, 1, 10]]
    js = ("const A=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const o=JSON.parse(s);"
          "console.log(JSON.stringify({sel:o.f.map(f=>A.normSelect(o.items,f).map(x=>x.id)),st:o.v.map(A.normStats)}))})")
    out = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "web_src" / "engine.js")],
                                    input=json.dumps({"items": ITEMS, "f": filtros, "v": vals}),
                                    capture_output=True, text=True, check=True).stdout)
    assert out["sel"] == [ids(f) for f in filtros]
    for a, b in zip(out["st"], [N.stats(v) for v in vals]):
        assert a.keys() == b.keys()
        for k in b:
            if isinstance(b[k], dict):
                assert a[k] == pytest.approx(b[k])
            elif b[k] is None:
                assert a[k] is None
            else:
                assert a[k] == pytest.approx(b[k])


def _ev(name, act, peso, d="2026-01-01"):
    e = Evaluation(name=name, sex="M", date=dt.date.fromisoformat(d), birth=dt.date(2000, 1, 1), activity=act)
    e.M = {"peso": [peso, None, None], "talla": [175.0, None, None], "tri": [8.0, 8.0, None]}
    return e


def test_grupo_propio_y_exportacion_sin_datos_individuales():
    evs = [_ev(f"S{i}", "Fútbol", 60 + i) for i in range(12)] + [_ev("S0", "Fútbol", 99, "2026-06-01"), _ev("X", "BJJ", 80)]
    g = N.new_group("Fútbol hombres", filtro={"sexo": "M", "campos": {"Disciplina o actividad": ["futbol"]}, "sujeto": "ultima"})
    st, n = N.group_stats(g, evs, Options())
    assert n == 12 and st["peso"]["n"] == 12 and st["peso"]["max"] == 99      # S0 cuenta con su evaluación más reciente
    assert st["imc"]["n"] == 12 and "tri" in st and "s6" not in st
    small = N.new_group("BJJ", filtro={"campos": {"Disciplina o actividad": ["BJJ"]}})
    ex = N.export_aggregates([g, small], evs, Options())
    assert ex["omitidos"] == ["BJJ"] and len(ex["grupos"]) == 1
    eg = ex["grupos"][0]
    assert eg["origen"] == "importada" and "filtro" not in eg and eg["stats"]["peso"]["min"] is None
    assert "Fútbol" in eg["descripcion"] or "futbol" in eg["descripcion"]
    groups, k = N.import_aggregates(json.loads(json.dumps(ex)), [])
    assert k == 1 and N.group_stats(groups[0], [], Options())[1] == 12
    assert N.import_aggregates(ex, groups)[1] == 0                            # no duplica


def test_plantilla_literatura_ida_y_vuelta():
    import io

    from openpyxl import load_workbook
    data = N.build_template("BJJ élite")
    wb = load_workbook(io.BytesIO(data))
    ws = wb["Normas"]
    rows = list(ws.iter_rows(values_only=True))
    hr = next(i for i, r in enumerate(rows) if r[0] == "Código")
    ws.cell(3, 2, "Autor A, et al. Revista. 2020;1:1-10.")
    ws.cell(4, 2, "m")
    ws.cell(5, 2, 18)
    ws.cell(6, 2, 35)
    code_row = {r[0]: i + 1 for i, r in enumerate(rows) if i > hr}
    for k, vals in {"peso": [30, 77.5, 9.1], "s6": [30, "52,3", 14.2, None, None, 40, 50, 60],
                    "tri": [30, 8, 0], "imc": [30, 24, 2, 1, 2, 3, 2, 5, 6, 7]}.items():
        for j, v in enumerate(vals):
            ws.cell(code_row[k], 4 + j, v)
    buf = io.BytesIO()
    wb.save(buf)
    g, warn = N.parse_template(buf.getvalue())
    assert g["nombre"] == "BJJ élite" and g["sexo"] == "M" and (g["edad_min"], g["edad_max"]) == (18, 35)
    assert g["stats"]["peso"] == {"n": 30, "media": 77.5, "de": 9.1, "min": None, "max": None, "asim": None, "p": {}}
    assert g["stats"]["s6"]["media"] == 52.3 and g["stats"]["s6"]["p"] == {"25": 40, "50": 50, "75": 60}
    assert "tri" not in g["stats"] and any("DE" in w for w in warn)
    assert g["stats"]["imc"]["p"] == {} and any("orden creciente" in w for w in warn)
    with pytest.raises(ValueError):
        N.parse_rows([["otra cosa"]])


CASES = [
    (0, list(range(1, 21)), None), (3, list(range(1, 21)), None), (10.5, list(range(1, 21)), None),
    (25, list(range(1, 21)), None), (7, [6, 6, 6, 6, 6, 7, 7, 8, 9, 12], None),
    (6, [6, 6, 6, 6, 6, 7, 7, 8, 9, 12], None), (5, [4, 5], None),
    (50.5, None, list(range(1, 101))), (12, None, [10] * 15 + [12] * 10 + [15] * 15),
]


def _case(x, sample, raw):
    s = N.stats(sample if sample is not None else raw)
    return x, s, raw


def test_comparacion_lecturas():
    s = N.stats(list(range(1, 21)))
    r = N.compare_value(3, s)
    assert r["metodo"] == "tabla" and r["pct_txt"] == "P11" and r["flecha"] == "▼" and r["z"] == pytest.approx(-7.5 / 5.916079783099616, abs=1e-9)
    r = N.compare_value(25, s)
    assert r["pct"] is None and r["pct_txt"] == "> P95" and r["banda"] == "muy_alto"
    r = N.compare_value(5, {"media": 4, "de": 1, "n": 40, "asim": 1.6, "p": {}})
    assert r["metodo"] == "normal" and r["pct"] == pytest.approx(84.134, abs=1e-3) and r["alertas"]
    r = N.compare_value(12, N.stats([10] * 15 + [12] * 10 + [15] * 15), [10] * 15 + [12] * 10 + [15] * 15)
    assert r["metodo"] == "empirico" and r["pct"] == pytest.approx(100 * (15 + 5) / 40)
    assert "preliminar" in N.compare_value(5, N.stats([4, 5, 6]))["alertas"][0]
    assert N.compare_value(6, N.stats([6] * 10))["pct"] == 50                 # empate en toda la tabla


def test_compare_excluye_al_evaluado():
    evs = [_ev(f"S{i}", "Fútbol", 60 + i) for i in range(12)]
    g = N.new_group("F", filtro={"campos": {"Disciplina o actividad": ["Fútbol"]}, "sujeto": "ultima"})
    c = N.compare(evs[0], g, evs, Options())
    assert c["n"] == 11 and c["excluido"] and not c["no_corresponde"]
    peso = next(r for r in c["rows"] if r["key"] == "peso")
    assert peso["media"] == pytest.approx(66) and peso["pct_txt"] == "< P5"
    otro = _ev("Z", "BJJ", 70)
    c2 = N.compare(otro, g, evs, Options(), keys=["peso", "imc"])
    assert c2["n"] == 12 and not c2["excluido"] and c2["no_corresponde"] == ["disciplina o actividad distinta"]
    assert [r["key"] for r in c2["rows"]] == ["peso", "imc"]
    lit = N.new_group("L", "literatura", sexo="F", edad_min=30, edad_max=40, stats={"peso": {"n": 30, "media": 70, "de": 5, "p": {}}})
    assert N.matches(otro, lit) == ["sexo distinto", "edad fuera del rango"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")
def test_comparacion_paridad_js():
    cases = [_case(*c) for c in CASES] + [(5, {"media": 4, "de": 1, "n": 40, "asim": 1.6, "p": {}}, None)]
    js = ("const A=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{"
          "console.log(JSON.stringify(JSON.parse(s).map(c=>A.normCompareValue(c[0],c[1],c[2]))))})")
    out = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "web_src" / "engine.js")], input=json.dumps(cases),
                                    capture_output=True, text=True, check=True).stdout)
    for a, (x, s, raw) in zip(out, cases):
        b = N.compare_value(x, s, raw)
        for k in ("metodo", "pct_txt", "banda", "flecha", "lectura", "alertas"):
            assert a[k] == b[k], (x, k, a[k], b[k])
        for k in ("z", "pct"):
            assert (a[k] is None) == (b[k] is None) and (b[k] is None or a[k] == pytest.approx(b[k], abs=1e-4))


def test_radar_points():
    rows = [{"key": "peso", "nombre": "Masa", "unidad": "kg", "dec": 1, "valor": 63.0, "z": -0.74, "pct": 25.0, "pct_txt": "P25"},
            {"key": "s6", "nombre": "Σ6", "unidad": "mm", "dec": 1, "valor": 90.0, "z": 3.6, "pct": None, "pct_txt": "> P95"},
            {"key": "talla", "nombre": "Talla", "unidad": "cm", "dec": 1, "valor": 175.0, "z": None, "pct": 50.0, "pct_txt": "P50"}]
    pts, om = N.radar_points(rows, "z", ["s6"])
    assert om == ["Talla"] and pts[1]["r"] == -3 and pts[1]["recortado"] and pts[1]["texto"] == "90,0 mm · z +3,60"
    pts, om = N.radar_points(rows, "pct", ["peso"])
    assert om == [] and pts[0]["r"] == 75 and pts[1]["r"] == 95 and pts[1]["recortado"]
    if shutil.which("node"):
        js = ("const A=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const r=JSON.parse(s);"
              "console.log(JSON.stringify([A.radarPoints(r,'z',['s6']),A.radarPoints(r,'pct',['peso'])]))})")
        out = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "web_src" / "engine.js")], input=json.dumps(rows),
                                        capture_output=True, text=True, check=True).stdout)
        assert out == [list(N.radar_points(rows, "z", ["s6"])), list(N.radar_points(rows, "pct", ["peso"]))]
