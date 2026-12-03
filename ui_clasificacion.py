"""Clasificación de los sujetos en la app de escritorio: campos editables con autocompletado y
pantalla para ordenar las etiquetas (fusionar, renombrar, agregar campos)."""
from __future__ import annotations

import streamlit as st

from pfk import clasificacion as CL
from pfk import store

ss = st.session_state


def _campos():
    if "clas_campos" not in ss:
        ss.clas_campos = CL.load_campos()
    return CL.campos(ss.evals.values(), ss.clas_campos)


def _box(col, campo, actual, key):
    evs = list(ss.evals.values())
    opts = CL.sugerencias(evs, campo)
    if actual and actual not in opts:
        opts = [actual] + opts
    v = col.selectbox(campo, opts, index=opts.index(actual) if actual else None, key=key,
                      accept_new_options=True, placeholder="Escribe o elige…",
                      help="Texto libre. Si el valor ya existe con otra escritura (mayúsculas, tildes), "
                           "se usa la forma registrada.")
    return CL.canonico(evs, campo, v) if v else ""


def form(values: dict, key: str) -> dict:
    """values = {campo: valor}; devuelve los valores editados (incluye la disciplina)."""
    camp = [CL.DISCIPLINA] + _campos()
    out = {}
    for i in range(0, len(camp), 4):
        cols = st.columns(4)
        for col, c in zip(cols, camp[i:i + 4]):
            out[c] = _box(col, c, values.get(c, ""), f"cl_{key}_{CL.norm(c)}")
    return out


def form_for(ev, key: str) -> bool:
    """Edita la clasificación de una evaluación. Devuelve True si cambió."""
    camp = [CL.DISCIPLINA] + _campos()
    antes = {c: CL.get(ev, c) for c in camp}
    nuevo = form(antes, key)
    if nuevo == antes:
        return False
    for c, v in nuevo.items():
        CL.put(ev, c, v)
    return True


def apply(ev, values: dict):
    for c, v in values.items():
        CL.put(ev, c, v)


# ------------------------------------------------------------------ pantalla de etiquetas
def _persist(changed):
    for e in changed:
        if e.id in ss.saved:
            store.save(e)


def render_admin():
    st.markdown("##### 🏷 Clasificación de los sujetos")
    st.caption("Los valores se escriben libremente al registrar cada evaluación. Aquí ves cómo quedaron agrupados "
               "y puedes fusionar escrituras distintas de lo mismo, corregir un nombre o agregar campos propios "
               "(p. ej., «Categoría de peso», «Club»). Los cambios se aplican a todas las evaluaciones.")
    evs = list(ss.evals.values())
    camp = [CL.DISCIPLINA] + _campos()
    c1, c2 = st.columns([1, 2])
    campo = c1.selectbox("Campo", camp, key="cla_campo")
    rows = CL.valores(evs, campo)
    sin = sum(1 for e in evs if not CL.get(e, campo))
    if rows:
        c2.dataframe([{"Valor": r["etiqueta"], "Sujetos": r["sujetos"], "Evaluaciones": r["evaluaciones"],
                       "Escrituras": " | ".join(r["variantes"]) if len(r["variantes"]) > 1 else ""} for r in rows],
                     hide_index=True, width="stretch")
    else:
        c2.info("Ninguna evaluación tiene un valor en este campo.")
    c2.caption(f"{sin} evaluaciones sin valor en «{campo}».")

    if rows:
        with st.form(f"fus_{CL.norm(campo)}", border=True):
            st.markdown("**Fusionar o renombrar valores**")
            f1, f2 = st.columns(2)
            desde = f1.multiselect("Valores a cambiar", [r["clave"] for r in rows],
                                   format_func=lambda k: next(r["etiqueta"] for r in rows if r["clave"] == k))
            hacia = f2.selectbox("Nuevo valor", [r["etiqueta"] for r in rows], index=None, accept_new_options=True,
                                 placeholder="Elige uno existente o escribe uno nuevo")
            borrar = st.checkbox("Dejar vacíos los valores seleccionados (en vez de renombrarlos)")
            if st.form_submit_button("Aplicar a todas las evaluaciones", type="primary"):
                if not desde or not (hacia or borrar):
                    st.warning("Elige los valores a cambiar y el nuevo valor.")
                else:
                    ch = CL.renombrar(evs, campo, desde, "" if borrar else hacia)
                    _persist(ch)
                    st.toast(f"{len(ch)} evaluaciones actualizadas")
                    st.rerun()

    with st.expander("Campos de clasificación"):
        st.caption(f"«{CL.DISCIPLINA}» es fijo (corresponde a «Deporte o actividad» de la PFK). "
                   "Los demás se pueden renombrar, quitar o agregar.")
        definidos = list(ss.clas_campos)
        g1, g2 = st.columns([2, 1])
        nuevo = g1.text_input("Nuevo campo", placeholder="p. ej., Categoría de peso", key="cla_nuevo")
        if g2.button("➕ Agregar campo", disabled=not CL.clean(nuevo), width="stretch"):
            if CL.norm(nuevo) in {CL.norm(c) for c in camp}:
                st.warning("Ese campo ya existe.")
            else:
                ss.clas_campos = definidos + [CL.clean(nuevo)]
                CL.save_campos(ss.clas_campos)
                st.rerun()
        otros = _campos()
        if otros:
            h1, h2, h3 = st.columns([1, 1, 1])
            cual = h1.selectbox("Campo", otros, key="cla_cual")
            nombre = h2.text_input("Nuevo nombre", key="cla_nombre")
            usados = sum(1 for e in evs if CL.get(e, cual))
            if h3.button("✏ Renombrar", disabled=not CL.clean(nombre), width="stretch"):
                ch = CL.renombrar_campo(evs, cual, nombre)
                _persist(ch)
                ss.clas_campos = [CL.clean(nombre) if CL.norm(c) == CL.norm(cual) else c for c in otros]
                CL.save_campos(ss.clas_campos)
                st.rerun()
            arm = h3.checkbox(f"Confirmar: quitar «{cual}»" + (f" y borrar su valor en {usados} evaluaciones"
                                                               if usados else ""), key=f"cla_arm_{CL.norm(cual)}")
            if h3.button("🗑 Quitar campo", disabled=not arm, width="stretch"):
                _persist(CL.renombrar_campo(evs, cual, ""))
                ss.clas_campos = [c for c in otros if CL.norm(c) != CL.norm(cual)]
                CL.save_campos(ss.clas_campos)
                st.rerun()
