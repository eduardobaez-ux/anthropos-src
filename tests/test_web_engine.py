"""El motor de Anthropos web (web_src/engine.js) coincide con el de Python, sin excepciones."""
import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest

from pfk import engine as E
from pfk.model import Options
from pfk.tracking import outcomes
from tests.test_engine_vs_js import _cases

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")


def test_web_engine_matches_python():
    cases = _cases()
    out = subprocess.run(["node", str(ROOT / "tests" / "reference" / "run_web.js")], input=json.dumps(cases),
                         capture_output=True, text=True, check=True)
    for c, j in zip(cases, json.loads(out.stdout)):
        K = E.kerr(c["V"], c["sexo"], c["edad"], ajustar=c["ajustar"])
        py = {r["k"]: r["v"] for r in E.indices(c["V"], K, None)}
        js = {r["k"]: r["v"] for r in j["I"]}
        assert py.keys() == js.keys()
        for k in py:
            assert math.isclose(py[k], js[k], rel_tol=1e-9, abs_tol=1e-9)
        po = outcomes(c["V"], c["sexo"], c["edad"], Options(adjust=c["ajustar"]))
        for k, v in po.items():
            w = j["O"].get(k)
            assert (v is None) == (w is None), k
            if v is not None:
                assert math.isclose(v, w, rel_tol=1e-9, abs_tol=1e-9), k
