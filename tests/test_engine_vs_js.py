"""Compara el motor Python con el motor JS original (tests/reference/antro.js) usando node.

Casos: las PFK del equipo (o evaluaciones ficticias si no están) + 400 evaluaciones sintéticas (perturbaciones aleatorias,
ambos sexos, edades 8-75, distintas opciones y datos faltantes).
"""
import json
import math
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from pfk import engine as E
from pfk.io_pfk import read_any
from pfk.variables import ALL_KEYS

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "tests" / "reference" / "run_antro.js"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")


def _real_evals():
    """PFK reales si están en el equipo (no se publican); si no, evaluaciones ficticias."""
    files = sorted((ROOT / "ATLETA SEGUIMIENTO").glob("*.xlsx")) + sorted(ROOT.glob("*.xlsx"))
    if files:
        return [read_any(f) for f in files]
    from tests._ficticio import evaluacion
    return [evaluacion(0, "M"), evaluacion(1, "F")]


def _cases():
    rnd = random.Random(2026)
    base = [e for e in _real_evals()]
    cases = []
    for e in base:
        cases.append(dict(V=e.V, M=e.M, sexo=e.sex, edad=e.age, pop="deportista", sup="cres", conv="siri",
                          ajustar=False, etnia=""))
    for i in range(400):
        e = rnd.choice(base)
        V = {}
        M = {}
        for k in ALL_KEYS:
            v = e.V.get(k)
            if v is None:
                v = rnd.uniform(20, 90)
            v = v * rnd.uniform(0.8, 1.25)
            if rnd.random() < 0.04:
                v = None
            V[k] = v
            if v is not None:
                M[k] = [v, v * rnd.uniform(0.95, 1.05), v * rnd.uniform(0.95, 1.05) if rnd.random() < .5 else None]
        cases.append(dict(V=V, M=M, sexo=rnd.choice(["M", "F", "F", "M", ""]),
                          edad=rnd.choice([None, rnd.uniform(8, 75)]),
                          pop=rnd.choice(["deportista", "general", "infantil"]), sup=rnd.choice(["cres", "supra"]),
                          conv=rnd.choice(["siri", "brozek"]), ajustar=rnd.random() < .3,
                          etnia=rnd.choice(["", "asiatica", "afro"])))
    for c in cases:
        c["T"] = [[[rnd.uniform(5, 15) for _ in range(rnd.choice([2, 3]))] for _ in range(6)]]
    return cases


def _close(a, b, tol=1e-9):
    if a is None or b is None:
        return a is None and b is None
    return math.isclose(a, b, rel_tol=tol, abs_tol=tol)


@pytest.fixture(scope="module")
def results():
    cases = _cases()
    out = subprocess.run(["node", str(REF)], input=json.dumps(cases), capture_output=True, text=True, check=True)
    return cases, json.loads(out.stdout)


def test_kerr_soma_phantom(results):
    cases, js = results
    for c, j in zip(cases, js):
        K = E.kerr(c["V"], c["sexo"], c["edad"], ajustar=c["ajustar"])
        assert K["ok"] == ("comp" in j["K"])
        if K["ok"]:
            for pc, jc in zip(K["comp"], j["K"]["comp"]):
                assert pc["k"] == jc["k"] and _close(pc["kg"], jc["kg"]) and _close(pc["z"], jc["z"])
            assert _close(K["est"], j["K"]["est"]) and _close(K["difPct"], j["K"]["difPct"])
        S = E.somatotype(c["V"])
        if S["ok"]:
            for k in ("endo", "meso", "ecto", "X", "Y"):
                assert _close(S[k], j["S"][k])
            assert S["cls"] == j["S"]["cls"]
        P = E.phantom(c["V"])
        assert [(r["key"], round(r["z"], 9)) for r in P.get("rows", [])] == \
               [(r["key"], round(r["z"], 9)) for r in j["P"]]


def test_indices_equations(results):
    cases, js = results
    for c, j in zip(cases, js):
        K = E.kerr(c["V"], c["sexo"], c["edad"], ajustar=c["ajustar"])
        I = E.indices(c["V"], K, None)
        # El JS convierte null en 0 y reporta índices sin datos (p. ej. envergadura relativa = 0 %).
        # Python los omite; todo índice que Python calcula debe coincidir con el JS.
        jI = {r["k"]: r["v"] for r in j["I"]}
        for a in I:
            assert a["k"] in jI and _close(a["v"], jI[a["k"]])
        for k in set(jI) - {a["k"] for a in I}:
            needed = {"env": ["env", "talla"], "man": ["talla", "sentado"], "cor": ["talla", "sentado"],
                      "braq": ["rad", "acr"], "aci": ["biil", "biac"], "amb": ["brel", "tri"],
                      "icc": ["cin", "cad"], "ict": ["cin", "talla"], "imc": ["peso", "talla"],
                      "hwr": ["peso", "talla"], "s6": ["tri", "sub", "supra", "abd", "mus_p", "pan_p"],
                      "s8": ["tri", "sub", "bic", "cres", "supra", "abd", "mus_p", "pan_p"]}.get(k, [])
            assert any(c["V"].get(x) is None for x in needed), k
        Q = E.two_comp(c["V"], c["sexo"], c["edad"], pop=c["pop"], sup=c["sup"], conv=c["conv"])
        for a, b in zip(Q, j["Q"]):
            assert a["id"] == b["id"] and a["status"] == b["status"], (a, b)
            assert _close(a.get("pct"), b["pct"])
            assert a["alerts"] == b["alerts"]
        L = E.lee_smm(c["V"], c["sexo"], c["edad"], c["etnia"])
        if L["ok"]:
            assert _close(L["smm"], j["L"]["smm"])
        F = E.four_comp(c["V"], c["sexo"], c["sup"])
        if F["ok"]:
            assert _close(F["musc"], j["F"]["musc"]) and _close(F["osea"], j["F"]["osea"])


def test_replicates_and_tem(results):
    cases, js = results
    for c, j in zip(cases, js):
        for k, m in c["M"].items():
            a, b = E.replicate(m, 5), j["R"][k]
            for f in ("final", "diffPct", "tem", "temPct"):
                assert _close(a[f], b[f])
            assert a["needThird"] == b["needThird"]
        a, b = E.tem_group(c["T"][0]), j["T"][0]
        for f in ("tem", "temPct", "mean", "R"):
            assert _close(a[f], b[f])
