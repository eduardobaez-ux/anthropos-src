"""Convierte las tablas oficiales OMS 2007 de IMC para la edad (5–19 años) en pfk/assets/oms2007_imc.json.

Fuente: «CURVAS IMC/bmi-{boys,girls}-z-who-2007-exp.xlsx» y «…-perc-who2007-exp.xlsx», descargadas de
https://www.who.int/toolkits/growth-reference-data-for-5to19-years/indicators/bmi-for-age
(Month, L, M, S y las líneas SD −4…+4 y percentiles 0,1…99,9; 61 a 228 meses).

Se copian los valores tal cual (sin redondear). Antes de escribir se comprueba que las dos planillas
de cada sexo tengan los mismos L, M, S en cada mes y que estén los 168 meses.

Uso:  .venv/bin/python tools/oms_tablas.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "CURVAS IMC"
OUT = ROOT / "pfk" / "assets" / "oms2007_imc.json"
SEXES = {"M": "boys", "F": "girls"}


def read(path):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:] if r and r[0] is not None]


def main():
    out = {"fuente": "OMS (2007). Growth reference data for 5-19 years, BMI-for-age (expanded tables).",
           "cita": "de Onis M, Onyango AW, Borghi E, et al. Bull World Health Organ. 2007;85(9):660-667.",
           "url": "https://www.who.int/toolkits/growth-reference-data-for-5to19-years/indicators/bmi-for-age",
           "indicador": "IMC para la edad", "unidad": "kg/m²", "meses": [61, 228], "archivos": {}, "sexo": {}}
    for sx, name in SEXES.items():
        fz, fp = SRC / f"bmi-{name}-z-who-2007-exp.xlsx", SRC / f"bmi-{name}-perc-who2007-exp.xlsx"
        z, p = read(fz), read(fp)
        months = [int(r["Month"]) for r in z]
        if months != list(range(61, 229)) or [int(r["Month"]) for r in p] != months:
            sys.exit(f"{name}: faltan meses (se esperan 61 a 228).")
        for a, b in zip(z, p):
            if any(abs(float(a[k]) - float(b[k])) > 1e-12 for k in ("L", "M", "S")):
                sys.exit(f"{name}: L, M, S distintos entre planillas en el mes {a['Month']}.")
        sd = {"SD4neg": -4, "SD3neg": -3, "SD2neg": -2, "SD1neg": -1, "SD0": 0, "SD1": 1, "SD2": 2, "SD3": 3, "SD4": 4}
        pc = [c for c in p[0] if c.startswith("P")]
        out["sexo"][sx] = {
            "mes": months, "L": [float(r["L"]) for r in z], "M": [float(r["M"]) for r in z],
            "S": [float(r["S"]) for r in z],
            "sd": {str(v): [float(r[k]) for r in z] for k, v in sd.items()},
            "pct": {c[1:].replace("01", "0.1").replace("999", "99.9"): [float(r[c]) for r in p] for c in pc}}
        for f in (fz, fp):
            out["archivos"][f.name] = hashlib.md5(f.read_bytes()).hexdigest()
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  {OUT.relative_to(ROOT)}  {OUT.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
