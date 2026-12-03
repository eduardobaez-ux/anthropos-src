"""Funciones portadas del HTML: referencias de somatotipo, opciones de informe, tema."""
from pathlib import Path

from pfk import charts as C
from pfk import engine as E
from pfk import report as RP
from tests._ficticio import evaluacion

ROOT = Path(__file__).resolve().parents[1]


def test_soma_refs_distances():
    cur = E.soma_from(2.0, 4.0, 3.0)
    r = E.soma_refs([{"name": "igual", "endo": 2.0, "meso": 4.0, "ecto": 3.0},
                     {"name": "otro", "endo": 3.0, "meso": 5.0, "ecto": 2.0},
                     {"name": "incompleto", "endo": None, "meso": 4, "ecto": 2}], cur)
    assert [x["name"] for x in r] == ["igual", "otro"]
    assert r[0]["SDD"] == 0 and r[0]["SAD"] == 0
    assert abs(r[1]["SAD"] - 3 ** 0.5) < 1e-9


def test_report_options_and_light_theme():
    evs = [evaluacion(0)]
    refs = [{"name": "Referencia BJJ", "endo": 3.1, "meso": 4.6, "ecto": 1.9}]
    with C.use_theme("dark"):
        h = RP.individual_report(evs[0], refs=refs, note_lines=True, eq_all=True)
        assert C.THEME == "dark"
    assert C.THEME == "light"
    assert "Referencia BJJ" in h and "SAD vs evaluado" in h and 'class="ruled"' in h and "no aplicable" in h
    assert "#14181f" not in h   # los informes siempre en tema claro
    h2 = RP.individual_report(evs[0])
    assert 'class="ruled"' not in h2 and "no aplicable" not in h2


def test_replicate_status_needs_third():
    r = E.replicate([2.8, 3.4, None], 5)
    assert r["needThird"] and abs(r["diffPct"] - 19.35) < 0.01


def test_kerr_donut_and_bars_show_the_same_numbers():
    """La torta y las barras de Kerr muestran los mismos kg (antes la torta daba % de la masa estructurada)."""
    import re
    from pfk import charts as C
    from pfk import engine as E
    from tests._ficticio import evaluacion
    ev = evaluacion(0)
    K = E.kerr(ev.V, ev.sex, ev.age)
    bars, donut = C.kerr_bars(K), C.kerr_donut(K)
    bar_kg = [re.match(r"([\d,]+) kg", t).group(1) for t in bars.data[0].text]
    pie = donut.data[0]
    shown = [t.replace(" kg", "") for t in pie.text if t]
    assert shown and all(v in bar_kg for v in shown)                     # mismos números, mismo redondeo
    assert pie.textinfo == "text" and "%{percent" not in (pie.hovertemplate or "")
    for c, cd in zip(K["comp"], pie.customdata):          # el % del peso del detalle es el de las barras
        assert cd[1] == C.fmt(c["pctPeso"], 1)
