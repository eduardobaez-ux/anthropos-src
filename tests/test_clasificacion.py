import json
import shutil
import subprocess
from pathlib import Path

import pytest

from pfk import clasificacion as CL
from pfk.model import Evaluation

ROOT = Path(__file__).resolve().parents[1]


def ev(name, act="", **clas):
    return Evaluation(name=name, activity=act, clas={k.replace("_", " "): v for k, v in clas.items()})


def test_norm():
    assert CL.norm("Jiu-Jitsu") == CL.norm("jiu  jitsu") == CL.norm("JIU_JITSU")
    assert CL.norm("Fútbol") == CL.norm("futbol")
    assert CL.norm("-76 kg") != CL.norm("76 kg")
    assert CL.norm("−76 kg") == CL.norm("-76 kg")
    assert CL.norm("+100 kg") == "+100 kg"
    assert CL.norm("Sub-17") == CL.norm("sub 17")


def test_valores_agrupa_y_cuenta_sujetos():
    evs = [ev("Ana", "BJJ"), ev("Ana", "bjj"), ev("Bea", "BJJ"), ev("Caro", "Fútbol"), ev("Dani", "")]
    v = CL.valores(evs, CL.DISCIPLINA)
    assert [(r["etiqueta"], r["sujetos"], r["evaluaciones"]) for r in v] == [("BJJ", 2, 3), ("Fútbol", 1, 1)]
    assert v[0]["variantes"] == ["BJJ", "bjj"]
    assert CL.canonico(evs, CL.DISCIPLINA, "futbol") == "Fútbol"
    assert CL.canonico(evs, CL.DISCIPLINA, "Judo") == "Judo"


def test_renombrar_y_campos_propios():
    evs = [ev("Ana", "Jiu-jitsu brasileño"), ev("Bea", "BJJ"), ev("Caro", "Fútbol", Posición_o_modalidad="defensa")]
    ch = CL.renombrar(evs, CL.DISCIPLINA, ["jiu jitsu brasileno"], "BJJ")
    assert [e.name for e in ch] == ["Ana"] and evs[0].activity == "BJJ"
    CL.renombrar(evs, "Posición o modalidad", ["DEFENSA"], "Defensa")
    assert CL.get(evs[2], "posicion o modalidad") == "Defensa"
    CL.put(evs[0], "Categoría de peso", "-76 kg")
    assert "Categoría de peso" in CL.campos(evs, CL.BASE)
    CL.renombrar_campo(evs, "Categoría de peso", "Peso")
    assert evs[0].clas == {"Peso": "-76 kg"}
    CL.renombrar(evs, "Peso", ["-76 kg"], "")
    assert evs[0].clas == {}
    assert CL.resumen(evs[2], CL.BASE) == "Fútbol · Defensa"


def test_campos_guardados(tmp_path):
    p = tmp_path / "c.json"
    assert CL.load_campos(p) == CL.BASE
    CL.save_campos(["Nivel competitivo", "Club"], p)
    assert CL.load_campos(p) == ["Nivel competitivo", "Club"]


def test_round_trip_y_formato_web():
    e = ev("Ana", "BJJ", Nivel_competitivo="Nacional")
    o = json.loads(json.dumps(e.to_dict()))
    assert o["clasificacion"] == {"Nivel competitivo": "Nacional"}
    e2 = Evaluation.from_dict(o)
    assert e2.clas == e.clas and e2.activity == "BJJ"
    w = Evaluation.from_dict({"info": {"iNombre": "X", "iAct": "Fútbol", "clas": {"Posición o modalidad": "Arquero",
                                                                                  "Club": " "}}, "M": {}})
    assert w.activity == "Fútbol" and w.clas == {"Posición o modalidad": "Arquero"}


@pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")
def test_norm_igual_en_js():
    textos = ["Jiu-Jitsu", "Fútbol", "-76 kg", "−76 kg", "+100 kg", "Sub-17", "  Nivel   Nacional ", "Ñuñoa F.C."]
    js = ("const A=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>"
          "console.log(JSON.stringify(JSON.parse(s).map(A.clasNorm))))")
    out = subprocess.run(["node", "-e", js, str(ROOT / "web_src" / "engine.js")], input=json.dumps(textos),
                         capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [CL.norm(t) for t in textos]
