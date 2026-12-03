"""Pestaña «Protocolo · nueva evaluación»: armar un protocolo a medida, ver qué análisis habilita,
descargar la planilla de registro e ingresar una evaluación nueva."""
from __future__ import annotations

import datetime as dt

import pandas as pd
import streamlit as st

from pfk import protocols as PR
from pfk.model import Evaluation
from pfk.template import build_template
from pfk.variables import GROUPS, VAR
from ui_common import measure_editor

ICON = {"ok": "✅", "parcial": "◐", "no": "✖", "sexo": "⚥"}


def _load_into_state(p: PR.Protocol):
    ss = st.session_state
    ss.pv = list(p.vars)
    ss.p_name = p.name if not p.builtin else p.name
    ss.p_desc = p.description
    ss.p_reps = p.replicates
    ss.p_base = p.id
    ss.p_sec_ind = list(p.sections_ind)
    ss.p_sec_cmp = list(p.sections_cmp)
    ss.p_side = getattr(p, "side", "derecho") or "derecho"
    ss.p_perfil = getattr(p, "perfil", "") or ""
    ss.pv_ver = ss.get("pv_ver", 0) + 1


def render():
    ss = st.session_state
    protos = PR.all_protocols()
    if "pv" not in ss:
        _load_into_state(PR.get("restringido"))

    st.markdown("##### 1 · Elige un protocolo base o arma el tuyo")
    c1, c2 = st.columns([2, 1])
    ids = [p.id for p in protos]
    base = c1.selectbox("Protocolo base", ids, index=ids.index(ss.p_base) if ss.p_base in ids else 0,
                        format_func=lambda i: next(p.name + ("" if p.builtin else " · propio") for p in protos if p.id == i))
    if base != ss.p_base:
        _load_into_state(PR.get(base))
        st.rerun()
    sex = c2.segmented_control("Sexo del evaluado (para ecuaciones)", ["F", "M"], default=None,
                               format_func=lambda x: {"F": "Femenino", "M": "Masculino"}[x]) or ""
    bp = PR.get(ss.p_base)
    if bp and bp.description:
        st.caption(bp.description)

    # ------------------------------------------------- análisis → variables
    with st.container(border=True):
        st.markdown("**¿Qué quieres obtener?** Elige análisis y se agregan las variables que necesitan.")
        a1, a2 = st.columns([4, 1])
        want = a1.multiselect("Análisis", [a.id for a in PR.ANALYSES], label_visibility="collapsed",
                              format_func=lambda i: f"{PR.ANALYSIS[i].family} · {PR.ANALYSIS[i].name}",
                              placeholder="p. ej. Somatotipo, % grasa Yuhasz-Carter, índice cintura/estatura…")
        if a2.button("➕ Agregar variables", disabled=not want, width="stretch"):
            ss.pv = [k for k in VAR if k in set(ss.pv) | set(PR.vars_for(want))]
            ss.pv_ver += 1
            st.rerun()

    left, right = st.columns([1, 1], gap="large")
    # ------------------------------------------------- variables (selección directa)
    with left:
        st.markdown("##### 2 · Variables a medir")
        b1, b2, _ = st.columns([1, 1, 3])
        if b1.button("Todas", width="stretch"):
            ss.pv, ss.pv_ver = list(VAR), ss.pv_ver + 1
            st.rerun()
        if b2.button("Ninguna", width="stretch"):
            ss.pv, ss.pv_ver = [], ss.pv_ver + 1
            st.rerun()
        sel = []
        for g in GROUPS:
            keys = [k for k, *_ in g["vars"]]
            sel += st.pills(g["name"], keys, selection_mode="multi", default=[k for k in keys if k in ss.pv],
                            format_func=lambda k: VAR[k].name, key=f"pill_{g['id']}_{ss.pv_ver}",
                            width="stretch", wrap=True) or []
        ss.pv = [k for k in VAR if k in sel]

    # ------------------------------------------------- coincidencias
    vs = set(ss.pv)
    with right:
        st.markdown("##### 3 · Análisis que habilita")
        m1, m2, m3 = st.columns(3)
        m1.metric("Variables", len(vs))
        reps = m2.selectbox("Medidas por sitio", [2, 3], index=[2, 3].index(ss.p_reps))
        ss.p_reps = reps
        m3.metric("Tiempo estimado", f"~{PR.time_estimate(ss.pv, reps):.0f} min",
                  help="Orientativo: preparación 3 min + marcaje + lectura de cada réplica (masa una vez).")
        rows = []
        for a in PR.ANALYSES:
            stt, miss = PR.status(a, vs, sex)
            rows.append({"": ICON[stt], "Análisis": a.name, "Familia": a.family,
                         "Falta": ("solo " + ("hombres" if a.sex == "M" else "mujeres")) if stt == "sexo" else
                         ", ".join(VAR[k].name if k in VAR else k for k in miss) + (" · requiere edad" if a.needs_age else "")
                         if miss else ("requiere edad" if a.needs_age else ""),
                         "_o": {"ok": 0, "parcial": 1, "sexo": 2, "no": 3}[stt]})
        df = pd.DataFrame(rows).sort_values(["_o", "Familia"]).drop(columns=["_o", "Familia"])
        n_ok = (df[""] == ICON["ok"]).sum()
        st.caption(f"✅ {n_ok} disponibles · ◐ parciales (te falta poco) · ✖ no disponibles · ⚥ no aplican al sexo")
        st.dataframe(df, hide_index=True, width="stretch", height=560,
                     column_config={"": st.column_config.TextColumn(width=34),
                                    "Análisis": st.column_config.TextColumn(width="medium"),
                                    "Falta": st.column_config.TextColumn(width="medium")})
        partial = [a.id for a in PR.ANALYSES if PR.status(a, vs, sex)[0] == "parcial"]
        if partial:
            q1, q2 = st.columns([3, 1])
            comp = q1.selectbox("Completar un análisis parcial", partial,
                                format_func=lambda i: f"{PR.ANALYSIS[i].name} (faltan {len(PR.status(PR.ANALYSIS[i], vs, sex)[1])})")
            if q2.button("Completar", width="stretch"):
                ss.pv = [k for k in VAR if k in vs | set(PR.ANALYSIS[comp].needs)]
                ss.pv_ver += 1
                st.rerun()

    # ------------------------------------------------- plantilla de informe
    st.markdown("##### 4 · Informe tipo")
    av_i = PR.sections_for(ss.pv, sex, "ind")
    av_c = PR.sections_for(ss.pv, sex, "cmp")
    r1, r2 = st.columns(2)
    sec_i = r1.pills("Secciones del informe individual", av_i, selection_mode="multi",
                     default=[s for s in (ss.p_sec_ind or av_i) if s in av_i], format_func=lambda s: PR.SECTIONS_IND[s],
                     key=f"si_{ss.pv_ver}", wrap=True)
    sec_c = r2.pills("Secciones del informe comparativo", av_c, selection_mode="multi",
                     default=[s for s in (ss.p_sec_cmp or av_c) if s in av_c], format_func=lambda s: PR.SECTIONS_CMP[s],
                     key=f"sc_{ss.pv_ver}", wrap=True)
    st.caption("Solo se ofrecen las secciones que tus variables permiten calcular. "
               "Por ejemplo, quita Phantom para evaluados alejados de la referencia.")

    # ------------------------------------------------- guardar / planilla
    st.markdown("##### 5 · Guardar el protocolo y descargar la planilla de registro")
    g1, g2 = st.columns([2, 3])
    name = g1.text_input("Nombre del protocolo", ss.p_name if not (bp and bp.builtin and set(bp.vars) != vs) else
                         f"{ss.p_name} (modificado)")
    desc = g2.text_input("Descripción", ss.p_desc)
    side = st.radio("Lado de medición de los sitios bilaterales", ["derecho", "izquierdo"],
                    index=["derecho", "izquierdo"].index(ss.get("p_side", "derecho")), horizontal=True,
                    format_func=lambda x: "Derecho (ISAK)" if x == "derecho" else "Izquierdo",
                    key=f"side_{ss.pv_ver}", help="Define dónde se dibujan los sitios en el mapa corporal del informe.")
    perfil = st.radio("Perfil por edad del informe", ["", "ninos", "adulto_mayor"],
                      index=["", "ninos", "adulto_mayor"].index(ss.get("p_perfil", "")), horizontal=True,
                      format_func=lambda x: {"": "Automático según la edad", "ninos": "Niños y jóvenes",
                                             "adulto_mayor": "Adulto mayor"}[x], key=f"perfil_{ss.pv_ver}",
                      help="Automático: niños y jóvenes de 5 a 17 años, adulto mayor desde los 60.")
    unchanged = bp is not None and set(bp.vars) == vs and bp.replicates == reps and \
        (bp.sections_ind or av_i) == (sec_i or av_i) and (bp.sections_cmp or av_c) == (sec_c or av_c) and \
        getattr(bp, "side", "derecho") == side and getattr(bp, "perfil", "") == perfil
    current = PR.Protocol(id="" if (bp is None or bp.builtin) else bp.id, name=name, vars=list(ss.pv), description=desc,
                          replicates=reps, sections_ind=sec_i or [], sections_cmp=sec_c or [], side=side, perfil=perfil)
    h1, h2, h3 = st.columns(3)
    if h1.button("💾 Guardar como protocolo propio", disabled=not vs or (unchanged and bp.builtin is False),
                 width="stretch", help="Se guarda en datos/protocolos.json"):
        saved = PR.save_user(current)
        _load_into_state(saved)
        st.toast(f"Protocolo «{saved.name}» guardado")
        st.rerun()
    h2.download_button("📋 Planilla de registro (.xlsx)", build_template(current), width="stretch",
                       file_name=f"registro_{PR._slug(name)}.xlsx", disabled=not vs,
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       help="Para imprimir o llenar en terreno; luego cárgala en la barra lateral.")
    if bp and not bp.builtin and h3.button("🗑 Eliminar este protocolo propio", width="stretch"):
        PR.delete_user(bp.id)
        _load_into_state(PR.get("restringido"))
        st.rerun()

    # ------------------------------------------------- nueva evaluación
    st.divider()
    st.markdown("##### 6 · Nueva evaluación con este protocolo")
    if not unchanged:
        st.info("Guarda el protocolo (paso 5) para registrar evaluaciones con él; así el informe sabe qué secciones usar.")
        return
    nv = ss.setdefault("new_ver", 0)
    with st.container(border=True):
        f1, f2, f3, f4 = st.columns(4)
        nm = f1.text_input("Nombre o código", key=f"nm_{nv}")
        sx = f2.selectbox("Sexo", ["F", "M"], format_func=lambda x: {"F": "Femenino", "M": "Masculino"}[x], key=f"sx_{nv}")
        bd = f3.date_input("Fecha de nacimiento", None, format="DD/MM/YYYY", min_value=dt.date(1920, 1, 1),
                           key=f"bd_{nv}")
        ed = f4.date_input("Fecha de evaluación", dt.date.today(), format="DD/MM/YYYY", key=f"ed_{nv}")
        f1, f2 = st.columns(2)
        evl = f1.text_input("Antropometrista", st.session_state.cfg.get("evaluator", ""), key=f"evl_{nv}")
        lvl = f2.selectbox("Nivel ISAK", ["", "1", "2", "3", "4"], key=f"lvl_{nv}")
        st.caption("Clasificación del sujeto (texto libre; deja vacío lo que no corresponda: sin disciplina = población general)")
        import ui_clasificacion
        clas = ui_clasificacion.form({}, f"new{nv}")
        tm = tp = None
        om = op = ""
        if getattr(bp, "perfil", "") == "ninos":
            st.caption("Tallas de los padres biológicos (opcional; para la talla adulta predicha de Khamis–Roche).")
            g1, g2, g3, g4 = st.columns(4)
            tm = g1.number_input("Talla de la madre (cm)", 120.0, 210.0, None, 0.1, key=f"tm_{nv}")
            om = g2.selectbox("Talla de la madre", ["medida", "informada"], key=f"om_{nv}")
            tp = g3.number_input("Talla del padre (cm)", 120.0, 220.0, None, 0.1, key=f"tp_{nv}")
            op = g4.selectbox("Talla del padre", ["medida", "informada"], key=f"op_{nv}")
        st.caption("Escribe y presiona Enter: baja por la columna (todas las M1, luego M2, luego M3). "
                   "La columna Estado avisa cuándo tomar la 3.ª medida.")
        mkey = f"newM_{bp.id}_{nv}"
        M0 = ss.setdefault(mkey, {})
        tol_level = ss.get("tol_level", "n2")
        M = measure_editor(M0, bp.vars, key=f"grid_{bp.id}_{nv}", tol_level=tol_level)
        if M != M0:
            ss[mkey] = M
            st.rerun()
        ok = st.button("Crear evaluación", type="primary")
    if ok:
        if not nm:
            st.error("Falta el nombre o código del evaluado.")
            return
        ev = Evaluation(name=nm, sex=sx, birth=bd, date=ed, evaluator=evl, isak_level=lvl, M=dict(M),
                        talla_madre=tm, talla_padre=tp, origen_madre=om if tm else "", origen_padre=op if tp else "",
                        protocol=bp.id)
        ui_clasificacion.apply(ev, clas)
        ev.validate()
        ss.evals[ev.id] = ev
        ss.new_ver = nv + 1
        ss.pop(mkey, None)
        ss.flash = (f"Evaluación de {nm} ({ed:%d-%m-%Y}) creada con {len(M)} variables. "
                    "Revísala en «Evaluación individual» y guárdala con 💾 en la barra lateral.")
        st.rerun()
    if ss.get("flash"):
        st.success(ss.pop("flash"))
