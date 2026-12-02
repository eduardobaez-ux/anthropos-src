"""Protocolos a medida: coincidencia variables ↔ análisis, planilla de registro e informes parciales."""
import copy
import io
from pathlib import Path

import openpyxl

from pfk import engine as E
from pfk import protocols as PR
from pfk import report as RP
from pfk.template import build_template, is_template, read_template
from pfk.tracking import build_tracking
from tests._ficticio import evaluacion, serie

ROOT = Path(__file__).resolve().parents[1]


def test_requirements_match_engine():
    assert set(PR.ANALYSIS["kerr"].needs) == set(E.KERR_NEEDS)
    assert set(PR.ANALYSIS["soma"].needs) == set(E.SOMA_NEEDS)
    assert set(PR.vars_for(["soma"])) == set(E.SOMA_NEEDS)


def test_somatotype_protocol_enables_somatotype_not_kerr():
    av = PR.available(E.SOMA_NEEDS)
    assert "soma" in av and "kerr" not in av and "phantom" not in av
    st, miss = PR.status(PR.ANALYSIS["kerr"], set(E.SOMA_NEEDS))
    assert st == "parcial" and "sentado" in miss


def test_sex_specific_equations():
    vs = set(PR.get("completo").vars)
    assert PR.status(PR.ANALYSIS["eq_withM"], vs, "F")[0] == "sexo"
    assert PR.status(PR.ANALYSIS["eq_withF"], vs, "F")[0] == "ok"


def test_screening_sections_exclude_phantom_and_kerr():
    p = PR.get("tamizaje")
    assert "phantom" not in p.report_sections("F") and "kerr" not in p.report_sections("F")
    assert "soma" in p.report_sections("F", "cmp")


def test_time_estimate_grows_with_variables():
    assert PR.get("somatotipo").minutes() < PR.get("restringido").minutes() < PR.get("completo").minutes()


def test_template_roundtrip():
    ev = evaluacion(0)
    p = PR.get("tamizaje")
    wb = openpyxl.load_workbook(io.BytesIO(build_template(p, ev)))
    assert is_template(wb)
    back = read_template(wb, "x.xlsx")
    assert back.protocol == "tamizaje" and back.name == ev.name and back.sex == ev.sex and back.date == ev.date
    assert set(back.M) == {k for k in p.vars if k in ev.M}
    assert back.M["sub"] == ev.M["sub"]
    # sin avisos de Kerr: el protocolo no lo promete
    assert not any("Kerr" in w for w in back.warnings)


def test_partial_reports_render():
    evs = serie(3)
    p = PR.get("somatotipo")
    sub = []
    for e in evs:
        e2 = copy.deepcopy(e)
        e2.M = {k: v for k, v in e.M.items() if k in p.vars}
        e2.protocol = p.id
        sub.append(e2)
    T = build_tracking(sub, n_mc=100)
    h = RP.comparative_report(T, sections=p.report_sections(sub[-1].sex, "cmp"))
    assert "Somatotipo de Heath-Carter" in h and "Kerr, 1988)</h2>" not in h and "Phantom</h2>" not in h
    hi = RP.individual_report(sub[0])
    assert "Somatotipo" in hi and "Fraccionamiento en 5" not in hi
