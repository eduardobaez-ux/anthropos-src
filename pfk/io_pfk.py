"""Lectura de la Planilla de Fraccionamiento Kineantropométrico (PFK, .xlsx) y de JSON.

Las filas se identifican por la etiqueta de la columna A (no por número de fila),
porque las versiones de la PFK cambian el orden (p. ej. «Puño» en la fila 51).
Los ceros y los errores de Excel (#DIV/0!) se tratan como datos faltantes.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata
from pathlib import Path

import openpyxl

from .model import Evaluation


def _norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


# Etiquetas de la PFK (normalizadas) por sección → clave interna.
SECTION_LABELS = {
    "pliegues": {"triceps": "tri", "subescapular": "sub", "biceps": "bic", "cresta iliaca": "cres",
                 "supraespinal": "supra", "abdominal": "abd", "muslo frontal": "mus_p", "pantorrilla": "pan_p",
                 "pantorrilla medial": "pan_p"},
    "perimetros": {"cabeza": "cab", "cuello": "cue", "brazo relajado": "brel", "brazo flex tension": "bflex",
                   "antebrazo max": "ant", "muneca": "mun", "torax mesoesternal": "tor", "cintura minimo": "cin",
                   "cadera maximo": "cad", "muslo medio": "mmed", "pantorrilla": "pan", "tobillo": "tob",
                   "muslo": "mmax"},
    "diametros": {"biacromial": "biac", "torax transverso": "tort", "torax anteropost": "torap",
                  "biiliocrestideo": "biil", "humeral biepicond": "hum", "femoral biepicond": "fem",
                  "muneca biestiloidea": "bie", "tobillo bimaleolar": "bim", "tobillo": "bim"},
    "longitudes": {"acromial radial": "acr", "radial estiloidea": "rad", "med estil dactilar": "dac",
                   "ilioespinal": "ilio", "trocanterea": "troc", "trocant tibial lat": "trtib",
                   "tibial lateral": "tibl", "tibial med maleolar med": "tibm", "pie": "pie"},
}
BASIC_LABELS = {"peso kg": "peso", "talla cm": "talla", "talla sentado cm": "sentado", "envergadura cm": "env"}
IGNORED = {"puno"}  # perímetro/diámetro de puño: no lo usa el motor


class PFKError(ValueError):
    pass


def _num(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if v == v and abs(v) != float("inf") else None
    s = str(v).strip().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _pos(v):
    n = _num(v)
    return n if n is not None and n > 0 else None


def _date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    return None


_FNAME_DATE = re.compile(r"(\d{1,2})[-_.](\d{1,2})[-_.](\d{2,4})")


def date_from_filename(name: str):
    m = None
    for m in _FNAME_DATE.finditer(name):
        pass
    if not m:
        return None
    d, mo, y = (int(x) for x in m.groups())
    if y < 100:
        y += 2000
    try:
        return dt.date(y, mo, d)
    except ValueError:
        return None


def read_pfk(path) -> Evaluation:
    path = Path(path)
    try:
        wb = openpyxl.load_workbook(path, data_only=True, read_only=False)
    except Exception as e:  # archivo dañado o no xlsx
        raise PFKError(f"No se pudo abrir {path.name}: {e}") from e
    from .template import is_template, read_template
    if is_template(wb):
        return read_template(wb, source=path.name)
    ws = wb["Hoja1"] if "Hoja1" in wb.sheetnames else wb[wb.sheetnames[0]]
    cell = lambda a: ws[a].value  # noqa: E731
    title = _norm(cell("A4")) + " " + _norm(cell("A77"))
    if "fraccionamiento" not in title:
        raise PFKError(f"{path.name} no parece una PFK (no encuentro el título en la Hoja1)")

    ev = Evaluation(source=path.name)
    warnings = ev.warnings

    # ---------- datos generales (por etiqueta en columna A, filas 1-16)
    for r in range(1, 17):
        lab = _norm(ws.cell(r, 1).value)
        b = ws.cell(r, 2).value
        if lab == "cliente":
            ev.name = str(b or "").strip()
        elif lab.startswith("fecha de evaluacion"):
            ev.date = _date(b)
        elif lab == "actividad":
            ev.activity = str(b or "").strip()
        elif lab == "sexo":
            s = _norm(b)
            ev.sex = "M" if s.startswith("m") else "F" if s.startswith("f") else ""
        elif lab == "edad":
            if _date(b):
                ev.birth = _date(b)
            else:
                ev.age_cell = _num(b)
                e = _date(ws.cell(r, 5).value)
                if e:
                    ev.birth = e
        elif lab in BASIC_LABELS:
            v = _pos(b)
            ev.M[BASIC_LABELS[lab]] = [v, None, None]

    # ---------- medidas en réplica (por sección)
    section = None
    for r in range(17, 76):
        lab = _norm(ws.cell(r, 1).value)
        if not lab:
            continue
        if lab in SECTION_LABELS:
            section = lab
            continue
        if lab.startswith("metodos"):
            break
        if section is None or lab in IGNORED:
            continue
        key = SECTION_LABELS[section].get(lab)
        if key is None:
            warnings.append(f"Fila {r}: etiqueta «{ws.cell(r, 1).value}» no reconocida; se ignora.")
            continue
        if key in ev.M and any(x is not None for x in ev.M[key]):
            continue  # primera aparición manda
        ev.M[key] = [_pos(ws.cell(r, c).value) for c in (2, 3, 4)]

    # ---------- método y antropometrista
    for r in range(64, 76):
        lab = _norm(ws.cell(r, 1).value)
        b = ws.cell(r, 2).value
        if lab in ("balanza", "calibres y segmometros", "plicometro", "cinta") and b:
            ev.equipment.append(str(b).strip())
        elif lab == "antropometrista":
            ev.evaluator = str(b or "").strip()
        elif lab == "nivel isak":
            ev.isak_level = re.sub(r"\D", "", str(b or ""))[:1]

    # ---------- coherencia de la fecha
    fdate = date_from_filename(path.stem)
    if ev.date is None and fdate:
        ev.date = fdate
        warnings.append(f"Sin fecha de evaluación en la planilla; se usa la del nombre del archivo ({fdate:%d-%m-%Y}).")
    elif ev.date and fdate and ev.date != fdate:
        warnings.append(f"La fecha de la planilla ({ev.date:%d-%m-%Y}) no coincide con la del nombre del archivo "
                        f"({fdate:%d-%m-%Y}). Se usa la del nombre del archivo; revísala.")
        ev.date_cell = ev.date
        ev.date = fdate
    ev.validate()
    return ev


def read_json(path) -> Evaluation:
    with open(path, encoding="utf-8") as fh:
        o = json.load(fh)
    return Evaluation.from_dict(o)


def read_any(path) -> Evaluation:
    p = Path(path)
    if p.suffix.lower() == ".json":
        return read_json(p)
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        return read_pfk(p)
    raise PFKError(f"Formato no soportado: {p.name}")


def read_folder(folder) -> tuple[list[Evaluation], list[str]]:
    evs, errs = [], []
    for p in sorted(Path(folder).iterdir()):
        if p.name.startswith(("~$", ".")) or p.suffix.lower() not in (".xlsx", ".xlsm", ".json"):
            continue
        try:
            evs.append(read_any(p))
        except Exception as e:  # noqa: BLE001
            errs.append(f"{p.name}: {e}")
    return evs, errs
