"""Mapa corporal: posiciones válidas por vista y lado, y estados frente al CMD95 (mismo cálculo en mapa y tabla)."""
import copy
import math

import pytest

from pfk import bodymap as B
from pfk.tracking import Z95, build_tracking, site_changes
from tests._ficticio import serie


@pytest.mark.parametrize("sex", ["M", "F"])
@pytest.mark.parametrize("side", ["derecho", "izquierdo"])
def test_default_positions_are_valid(sex, side):
    assert B.validate(sex, side) == []


def test_head_not_mapped_and_all_sites_have_marks():
    assert "cab" not in B.SITES
    pos = B.load_positions()
    for set_ in ("hombre", "mujer"):
        for side in ("derecho", "izquierdo"):
            for tipo, style in B.STYLE.items():          # pliegues en la piel, perímetros en el músculo
                have = {k for v in B.VIEWS for k in pos[style][set_][v][side]}
                assert have == {k for k, t in B.SITES.items() if t[0] == tipo}


def test_validation_detects_wrong_side_and_outside_marks():
    pos = copy.deepcopy(B.load_positions())
    m = pos["piel"]["hombre"]["anterior"]["derecho"]
    m["bic"]["x"] = 1 - m["bic"]["x"]                        # bíceps del lado izquierdo
    m["abd"] = {"x": 0.02, "y": 0.02}                         # fuera de la silueta
    probs = B.validate("M", "derecho", positions=pos)
    assert any("Bíceps" in p and "lateralidad" in p for p in probs)
    assert any("Abdominal" in p and "fuera de la silueta" in p for p in probs)


def _tracking(tri=(8.0, 5.7)):
    evs = serie(2)
    evs[0].M["tri"] = [tri[0], tri[0], None]
    evs[1].M["tri"] = [tri[1], tri[1], None]
    return build_tracking(evs, n_mc=30)


def test_example_triceps_exceeds_cmd():
    T = _tracking()
    pct = 1.5 / (Z95 * math.sqrt(2) * (8.0 + 5.7) / 2) * 100     # error que da un CMD95 de 1,5 mm
    T.tem_raw.loc["tri", "etm_pct"] = pct
    T.tem_raw.loc["tri", "aplicable"] = True
    r = next(x for x in site_changes(T, ["tri"]) if x["key"] == "tri")
    assert math.isclose(r["delta"], -2.3, abs_tol=1e-9) and math.isclose(r["cmd95"], 1.5, rel_tol=1e-9)
    assert r["estado"] == "disminucion" and r["texto"] == "Disminución que supera el CMD95"
    html = B.svg_map([r], "M", "pliegue")
    assert "−2,3 mm · supera el CMD95" in html and "8,0 → 5,7 mm" in html
    assert html.count("data:image/png") == 2                      # vistas anterior y posterior
    assert "Disminución que supera el CMD95" in B.table_html([r], True)


def test_states_not_exceeding_unavailable_and_disabled():
    T = _tracking((8.0, 7.9))
    T.tem_raw.loc["tri", "etm_pct"] = 3.0                         # CMD95 ≈ 0,66 mm
    T.tem_raw.loc["tri", "aplicable"] = True
    assert site_changes(T, ["tri"])[0]["estado"] == "no_supera"
    T.tem_raw.loc["tri", "aplicable"] = False                    # solo tolerancia ISAK: sin umbral propio
    r = site_changes(T, ["tri"])[0]
    assert r["estado"] == "no_disponible" and r["cmd95"] is None and r["texto"] == "CMD95 no disponible"
    Toff = build_tracking(serie(2), n_mc=30, cmd_on=False)
    r = site_changes(Toff, ["tri"])[0]
    assert r["estado"] is None and r["cmd95"] is None
    html = B.svg_map([r], "M", "pliegue", cmd_on=False) + B.table_html([r], False)
    assert "CMD95" not in html


def test_reference_previous_or_first():
    T = build_tracking(serie(3), n_mc=30)
    prev = site_changes(T, ["tri"], ref="prev")[0]
    first = site_changes(T, ["tri"], ref="first")[0]
    assert prev["fecha_anterior"] == T.raw.index[1] and first["fecha_anterior"] == T.raw.index[0]


def test_web_site_changes_match_python():
    import json
    import shutil
    import subprocess
    from pathlib import Path
    if shutil.which("node") is None:
        pytest.skip("node no disponible")
    root = Path(__file__).resolve().parents[1]
    evs = serie(3)
    T = build_tracking(evs, n_mc=30)
    py = site_changes(T, ref="prev")
    tem = {k: {"pct": float(r["etm_pct"]), "aplicable": bool(r["aplicable"]), "src": r["fuente"]} for k, r in T.tem_raw.iterrows()}
    data = {"evals": [{"V": {k: v for k, v in e.V.items() if v is not None}, "date": str(e.date)} for e in T.evals], "tem": tem}
    js = ("const A=require(process.argv[1]);let b='';process.stdin.on('data',d=>b+=d).on('end',()=>{const o=JSON.parse(b);"
          "process.stdout.write(JSON.stringify(A.siteChanges(o.evals,o.tem,true,null,'prev','derecho')));});")
    out = json.loads(subprocess.run(["node", "-e", js, str(root / "web_src" / "engine.js")], input=json.dumps(data),
                                    capture_output=True, text=True, check=True).stdout)
    assert [r["key"] for r in out] == [r["key"] for r in py]
    for p, w in zip(py, out):
        assert p["estado"] == w["estado"] and p["vista"] == w["vista"], p["key"]
        assert math.isclose(p["delta"], w["delta"], abs_tol=1e-9)
        assert (p["cmd95"] is None) == (w["cmd95"] is None)
        if p["cmd95"] is not None:
            assert math.isclose(p["cmd95"], w["cmd95"], rel_tol=1e-9)


def test_girths_use_muscle_figures_and_skinfolds_skin():
    T = build_tracking(serie(2), n_mc=30)
    rows = site_changes(T)
    pl = [r for r in rows if r["tipo"] == "pliegue"]
    pe = [r for r in rows if r["tipo"] == "perimetro"]
    assert B.svg_map(pl, "F", "pliegue").count(B.figure_data_uri("piel", "mujer", "anterior")) == 1
    assert B.svg_map(pe, "F", "perimetro").count(B.figure_data_uri("musculo", "mujer", "posterior")) == 1


def test_map_labels_only_real_changes():
    T = _tracking()
    pct = 1.5 / (Z95 * math.sqrt(2) * (8.0 + 5.7) / 2) * 100
    T.tem_raw.loc["tri", "etm_pct"] = pct
    T.tem_raw.loc[["tri", "sub"], "aplicable"] = True
    T.tem_raw.loc["sub", "etm_pct"] = 50.0                          # error enorme: el cambio no lo supera
    T.tem_raw.loc["bic", "aplicable"] = False                        # sin umbral propio
    rows = site_changes(T, ["tri", "sub", "bic"])
    st = {r["key"]: r["estado"] for r in rows}
    assert st["tri"] == "disminucion" and st["sub"] == "no_supera" and st["bic"] == "no_disponible"
    html = B.svg_map(rows, "M", "pliegue")
    assert "Tríceps" in html and "Subescapular" not in html and "Bíceps" not in html
    assert "Subescapular" in B.table_html(rows, True)                # el detalle sigue en la tabla
    html_off = B.svg_map(rows, "M", "pliegue", cmd_on=False)          # sin CMD95: todos con valor
    assert "Subescapular" in html_off and "Bíceps" in html_off
