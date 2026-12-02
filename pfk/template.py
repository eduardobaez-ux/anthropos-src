"""Planilla de registro (.xlsx) por protocolo: se imprime o se llena en terreno y se vuelve a cargar."""
from __future__ import annotations

import datetime as dt
import io

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from .model import Evaluation
from .protocols import Protocol, group_of
from .variables import VAR

MARK = "PFK-REGISTRO v1"
SHEET = "Registro"
HEAD = [("Nombre o código", "name"), ("Sexo (F/M)", "sex"), ("Fecha de nacimiento", "birth"),
        ("Fecha de evaluación", "date"), ("Deporte o actividad", "activity"), ("Antropometrista", "evaluator"),
        ("Nivel ISAK", "isak_level")]
FIRST_ROW = 13   # primera fila de variables


def build_template(p: Protocol, ev: Evaluation | None = None) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = SHEET
    thin = Side(style="thin", color="C9C7C0")
    box = Border(top=thin, bottom=thin, left=thin, right=thin)
    grey = PatternFill("solid", fgColor="F3F2EE")
    inp = PatternFill("solid", fgColor="FFFFFF")
    ws["A1"] = MARK
    ws["A1"].font = Font(size=8, color="A3A29C")
    ws["B1"] = p.id
    ws["B1"].font = Font(size=8, color="A3A29C")
    ws["B2"] = f"Registro antropométrico · {p.name}"
    ws["B2"].font = Font(size=15, bold=True)
    ws["B3"] = f"{len(p.vars)} variables · {p.replicates} medidas por sitio (3.ª si la diferencia supera la tolerancia) · ~{p.minutes():.0f} min"
    ws["B3"].font = Font(size=9, color="52514E")
    for i, (lab, attr) in enumerate(HEAD):
        r = 4 + i
        ws.cell(r, 2, lab).font = Font(size=10, color="52514E")
        c = ws.cell(r, 3, "")
        c.border, c.fill = box, inp
        ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5)
        if ev is not None:
            v = getattr(ev, attr)
            c.value = v.strftime("%d-%m-%Y") if isinstance(v, dt.date) else (v or "")
    hdr = ["", "Variable", "Unidad", "M1", "M2", "M3"]
    for j, h in enumerate(hdr, start=1):
        c = ws.cell(FIRST_ROW - 1, j, h)
        c.font = Font(bold=True, size=10, color="52514E")
        c.border = Border(bottom=Side(style="medium", color="0B0B0B"))
    dv = DataValidation(type="decimal", operator="greaterThan", formula1="0", allow_blank=True,
                        error="Ingresa un número mayor que 0", showErrorMessage=True)
    ws.add_data_validation(dv)
    r = FIRST_ROW
    last_group = None
    for k in p.vars:
        g = group_of(k)
        if g["id"] != last_group:
            c = ws.cell(r, 2, g["name"].upper())
            c.font = Font(bold=True, size=9, color="52514E")
            for j in range(2, 7):
                ws.cell(r, j).fill = grey
            last_group = g["id"]
            r += 1
        ws.cell(r, 1, k).font = Font(size=7, color="C9C7C0")
        ws.cell(r, 2, VAR[k].name)
        ws.cell(r, 3, VAR[k].unit).font = Font(color="52514E")
        m = (ev.M.get(k) if ev else None) or []
        for j in range(3):
            c = ws.cell(r, 4 + j, m[j] if j < len(m) else None)
            c.border, c.fill = box, inp
            c.number_format = "0.0"
            c.alignment = Alignment(horizontal="center")
            dv.add(c)
        r += 1
    ws.cell(r + 1, 2, "Observaciones").font = Font(size=10, color="52514E")
    ws.merge_cells(start_row=r + 2, start_column=2, end_row=r + 5, end_column=6)
    ws.cell(r + 2, 2).border = box
    for col, w in zip("ABCDEF", (4, 34, 8, 11, 11, 11)):
        ws.column_dimensions[col].width = w
    ws.column_dimensions["A"].hidden = False
    ws.print_area = f"B2:F{r + 5}"
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = f"{FIRST_ROW - 1}:{FIRST_ROW - 1}"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def is_template(wb) -> bool:
    return SHEET in wb.sheetnames and str(wb[SHEET]["A1"].value or "").startswith("PFK-REGISTRO")


def _date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = str(v or "").strip()
    for f in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%y", "%d/%m/%y"):
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def _num(v):
    if v is None or v == "":
        return None
    try:
        n = float(str(v).replace(",", "."))
    except ValueError:
        return None
    return n if n > 0 else None


def read_template(wb, source="") -> Evaluation:
    ws = wb[SHEET]
    ev = Evaluation(source=source)
    ev.protocol = str(ws["B1"].value or "")
    for i, (_, attr) in enumerate(HEAD):
        v = ws.cell(4 + i, 3).value
        if attr in ("birth", "date"):
            setattr(ev, attr, _date(v))
        elif attr == "sex":
            s = str(v or "").strip().upper()[:1]
            ev.sex = s if s in ("F", "M") else ""
        else:
            setattr(ev, attr, str(v or "").strip())
    for r in range(FIRST_ROW, ws.max_row + 1):
        k = ws.cell(r, 1).value
        if k in VAR:
            m = [_num(ws.cell(r, 4 + j).value) for j in range(3)]
            if any(x is not None for x in m):
                ev.M[k] = m
    if ev.date is None:
        ev.warnings.append("La planilla no tiene fecha de evaluación.")
    ev.validate()
    return ev
