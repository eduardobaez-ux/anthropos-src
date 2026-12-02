"""Componentes de interfaz compartidos."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from pfk import engine as E
from pfk.variables import GROUPS, VAR, tol_of

GROUP_NAME = {g["id"]: g["name"] for g in GROUPS}


def _status(r, tol):
    if r["final"] is None:
        return ""
    if r["needThird"]:
        return "⚠ tomar 3.ª medida"
    if r["temPct"] is not None and r["temPct"] > tol:
        return "⚠ ETM alto"
    return "✔ ok" if r["n"] >= 2 else "· 1 medida"


def measure_editor(M: dict, keys, key: str, tol_level="n2", height=None) -> dict:
    """Tabla M1–M3 en vivo: muestra valor final, diferencia M1–M2, ETM y si falta la 3.ª medida.

    Enter baja por la columna (M1 de todas las variables, luego M2, luego M3), como en la planilla.
    Devuelve el diccionario de medidas editado.
    """
    rows = []
    for k in keys:
        m = (list(M.get(k) or []) + [None] * 3)[:3]
        tol = tol_of(k, tol_level)
        r = E.replicate(m, tol)
        rows.append({"key": k, "Grupo": GROUP_NAME[VAR[k].group], "Variable": VAR[k].name, "Unidad": VAR[k].unit,
                     "M1": m[0], "M2": m[1], "M3": m[2], "Final": r["final"], "Dif. 1–2 %": r["diffPct"],
                     "ETM %": r["temPct"], "Estado": _status(r, tol)})
    df = pd.DataFrame(rows)
    for c in ("M1", "M2", "M3", "Final", "Dif. 1–2 %", "ETM %"):
        df[c] = df[c].astype(float)
    ed = st.data_editor(
        df, hide_index=True, key=key, width="stretch", height=height or min(35 * len(keys) + 40, 680),
        disabled=["key", "Grupo", "Variable", "Unidad", "Final", "Dif. 1–2 %", "ETM %", "Estado"],
        column_config={"key": None,
                       **{c: st.column_config.NumberColumn(c, format="%.1f", min_value=0) for c in ("M1", "M2", "M3")},
                       "Final": st.column_config.NumberColumn("Final", format="%.2f"),
                       "Dif. 1–2 %": st.column_config.NumberColumn("Dif. 1–2 %", format="%.2f",
                                                                   help="Diferencia M1–M2 como % de su media"),
                       "ETM %": st.column_config.NumberColumn("ETM %", format="%.2f"),
                       "Estado": st.column_config.TextColumn("Estado", width="medium")})
    out = {}
    for r in ed.itertuples():
        vals = [None if pd.isna(x) or x <= 0 else float(x) for x in (r.M1, r.M2, r.M3)]
        if any(v is not None for v in vals):
            out[r.key] = vals
    n3 = sum(1 for x in rows if x["Estado"].startswith("⚠ tomar"))
    if n3:
        st.caption(f"⚠ {n3} variable(s) superan la tolerancia entre M1 y M2: toma la 3.ª medida.")
    return out
