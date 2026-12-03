"""Pestaña «Grupos de referencia»: normas propias (filtros sobre la base), de la literatura e importadas."""
from __future__ import annotations

import datetime as dt
import json

import pandas as pd
import streamlit as st

from pfk import clasificacion as CL
from pfk import normas as N

ss = st.session_state
NUEVO = "__nuevo__"
ORIGEN = {"propia": "propia (tu base)", "literatura": "literatura", "importada": "importada (agregados)"}
ESTADO = {"ok": "✔ n ≥ 20", "preliminar": "⚠ preliminar (n < 20)", "insuficiente": "✖ n < 10: sin percentiles"}


def _groups():
    if "norm_groups" not in ss:
        ss.norm_groups = N.load()
    return ss.norm_groups


def _save():
    N.save(ss.norm_groups)


def stats_frame(st_, n_total=None) -> pd.DataFrame:
    rows = []
    for k, name, unit, dec in N.NORM_VARS:
        s = st_.get(k)
        if not s:
            continue
        r = {"Variable": name, "Unidad": unit, "n": s.get("n"), "Media": s.get("media"), "DE": s.get("de"),
             "Mín": s.get("min"), "Máx": s.get("max")}
        for p in N.PCTS:
            r[f"P{p}"] = (s.get("p") or {}).get(str(p))
        r["Asimetría"] = s.get("asim")
        rows.append(r)
    df = pd.DataFrame(rows)
    return df.dropna(axis=1, how="all") if not df.empty else df


def _editor(g, evals, campos):
    f = g.setdefault("filtro", {"sexo": "", "edad_min": None, "edad_max": None, "campos": {}, "sujeto": "ultima"})
    k = g["id"]
    g["nombre"] = st.text_input("Nombre del grupo", g.get("nombre", ""), key=f"ng_{k}",
                                placeholder="p. ej., BJJ · hombres adultos · nivel nacional")
    c1, c2, c3, c4 = st.columns(4)
    f["sexo"] = c1.selectbox("Sexo", ["", "F", "M"], index=["", "F", "M"].index(f.get("sexo") or ""), key=f"gs_{k}",
                             format_func=lambda x: {"": "Ambos", "F": "Mujeres", "M": "Hombres"}[x])
    lo = c2.number_input("Edad mínima (años cumplidos)", 0, 110, f.get("edad_min"), key=f"glo_{k}")
    hi = c3.number_input("Edad máxima (años cumplidos)", 0, 110, f.get("edad_max"), key=f"ghi_{k}")
    f["edad_min"], f["edad_max"] = (int(lo) if lo is not None else None), (int(hi) if hi is not None else None)
    f["sujeto"] = c4.radio("Dato de cada sujeto", ["ultima", "primera"], index=0 if f.get("sujeto", "ultima") == "ultima" else 1,
                           key=f"gsu_{k}", format_func=lambda x: {"ultima": "Evaluación más reciente",
                                                                   "primera": "Primera evaluación"}[x],
                           help="Cada sujeto aporta un solo dato, para que los controles repetidos no inflen n.")
    st.caption("Clasificación: elige uno o más valores por campo (vacío = cualquiera). «(sin valor)» incluye a "
               "quienes no tienen nada en ese campo; en la disciplina equivale a población general.")
    camp = [CL.DISCIPLINA, *campos]
    sel = dict(f.get("campos") or {})
    for i in range(0, len(camp), 3):
        cols = st.columns(3)
        for col, c in zip(cols, camp[i:i + 3]):
            opts = [""] + [r["etiqueta"] for r in CL.valores(evals, c)]
            cur = [v for v in sel.get(c, []) if v in opts] + \
                  [v for v in sel.get(c, []) if v not in opts]          # valores guardados que ya no están en la base
            opts += [v for v in cur if v not in opts]
            sel[c] = col.multiselect(c, opts, default=cur, key=f"gc_{k}_{CL.norm(c)}",
                                     format_func=lambda v: v or "(sin valor)")
    f["campos"] = {c: v for c, v in sel.items() if v}


def render(opt):
    groups = _groups()
    evals = list(ss.get("evals", {}).values())
    campos = CL.campos(evals)
    st.markdown("##### Grupos de referencia (normas)")
    st.caption("Un grupo reúne a los sujetos que cumplen un filtro (sexo, edad y clasificación) y calcula, por variable, "
               "n, media, DE, mínimo, máximo y percentiles P5–P95. Se recalcula solo a medida que agregas evaluaciones. "
               "También puedes cargar normas publicadas (media ± DE, percentiles) o grupos exportados desde otro equipo.")

    ids = [g["id"] for g in groups] + [NUEVO]
    lab = {g["id"]: f"{g.get('nombre') or '(sin nombre)'} · {ORIGEN.get(g.get('origen'), '')}" for g in groups}
    lab[NUEVO] = "➕ Nuevo grupo con mi base"
    if "norm_next" in ss:
        ss.norm_sel = ss.pop("norm_next")
    if ss.get("norm_sel") not in ids:
        ss.norm_sel = ids[0]
    gid = st.selectbox("Grupo", ids, key="norm_sel", format_func=lambda i: lab[i])

    if gid == NUEVO:
        if st.button("Crear grupo", type="primary"):
            g = N.new_group("Nuevo grupo")
            groups.append(g)
            _save()
            ss.norm_next = g["id"]
            st.rerun()
        g = None
    else:
        g = next(x for x in groups if x["id"] == gid)

    if g is not None:
        if g.get("origen") == "propia":
            with st.container(border=True):
                antes = json.dumps([g.get("nombre"), g.get("filtro")], sort_keys=True, default=str)
                _editor(g, evals, campos)
                if json.dumps([g.get("nombre"), g.get("filtro")], sort_keys=True, default=str) != antes:
                    g["actualizado"] = dt.datetime.now().isoformat(timespec="seconds")
                    _save()                                   # los cambios del filtro se guardan solos
                b2, b3 = st.columns([1, 3])
                arm = b3.checkbox("Confirmar: eliminar este grupo", key=f"gdel_{gid}")
                if b2.button("🗑 Eliminar", disabled=not arm, width="stretch"):
                    ss.norm_groups = [x for x in groups if x["id"] != gid]
                    _save()
                    st.rerun()
            evs = N.evaluations_in(evals, g, campos)
            st_, n = N.describe(evs, opt), len(evs)
            st.markdown(f"**{n} sujetos** · {ESTADO[N.estado(n)]} · {N.resumen_filtro(g['filtro'])}")
            if evs:
                with st.expander(f"Sujetos incluidos ({n})"):
                    st.dataframe(pd.DataFrame([{"Evaluado": e.name, "Fecha": e.date, "Sexo": e.sex,
                                                "Edad": round(e.age, 1) if e.age else None,
                                                "Clasificación": CL.resumen(e)} for e in evs]),
                                 hide_index=True, width="stretch")
        else:
            st_ = g.get("stats") or {}
            n = max((s.get("n") or 0 for s in st_.values()), default=0)
            sx = {"F": "mujeres", "M": "hombres"}.get(g.get("sexo") or "", "ambos sexos")
            ed = ""
            if g.get("edad_min") is not None or g.get("edad_max") is not None:
                ed = f" · {g.get('edad_min', '') if g.get('edad_min') is not None else ''}–{g.get('edad_max') if g.get('edad_max') is not None else ''} años"
            with st.container(border=True):
                st.markdown(f"**{g.get('nombre')}** · {ORIGEN[g['origen']]} · {sx}{ed} · n máx. {n or '—'}")
                if g.get("descripcion"):
                    st.caption(g["descripcion"])
                if g.get("cita"):
                    st.caption("Fuente: " + g["cita"])
                if g.get("congelado"):
                    st.caption(f"Estadísticos congelados el {g['congelado']} (no se recalculan).")
                b1, b2 = st.columns([1, 3])
                arm = b2.checkbox("Confirmar: eliminar este grupo", key=f"gdel_{gid}")
                if b1.button("🗑 Eliminar", disabled=not arm, width="stretch"):
                    ss.norm_groups = [x for x in groups if x["id"] != gid]
                    _save()
                    st.rerun()
        df = stats_frame(st_)
        if df.empty:
            st.info("Ningún sujeto cumple el filtro todavía." if g.get("origen") == "propia" else "El grupo no tiene estadísticos.")
        else:
            dec = {name: d for _, name, _, d in N.NORM_VARS}
            show = df.copy()
            for c in show.columns:
                if c not in ("Variable", "Unidad", "n"):
                    show[c] = [None if v is None or pd.isna(v) else round(v, dec.get(var, 1) + (1 if c in ("DE", "Asimetría") else 0))
                               for v, var in zip(show[c], show["Variable"])]
            st.dataframe(show, hide_index=True, width="stretch", height=min(38 * (len(show) + 1), 640))
            st.caption("DE muestral (n − 1). Percentiles por interpolación lineal (tipo 7, como PERCENTIL.INC de Excel); "
                       "solo con n ≥ 10. Asimetría |G1| > 1: distribución sesgada (frecuente en pliegues); para esas "
                       "variables conviene preferir percentiles a puntajes z.")
            st.download_button("⬇ Estadísticos (.csv)", df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                               f"normas_{CL.norm(g.get('nombre')).replace(' ', '_') or 'grupo'}.csv", "text/csv")

    st.divider()
    c1, c2 = st.columns(2)
    with c1.container(border=True):
        st.markdown("**Normas de la literatura**")
        st.caption("Descarga la planilla, transcribe media ± DE (y percentiles si el estudio los informa) con la cita, "
                   "y cárgala aquí.")
        st.download_button("📋 Planilla de normas (.xlsx)", N.build_template(), "planilla_normas_anthropos.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
        up = st.file_uploader("Cargar planilla completada", type=["xlsx"], key=f"lit_{ss.get('litn', 0)}")
        if up:
            try:
                g, warn = N.parse_template(up.getvalue())
                groups.append(g)
                _save()
                ss.norm_next = g["id"]
                ss.norm_flash = (f"Grupo «{g['nombre']}» importado con {len(g['stats'])} variables.", warn)
            except ValueError as e:
                ss.norm_flash = (None, [f"No se pudo importar: {e}"])
            ss.litn = ss.get("litn", 0) + 1
            st.rerun()
    with c2.container(border=True):
        st.markdown("**Llevar las normas a otro equipo**")
        st.caption("Exporta solo estadísticos agregados, sin datos individuales ni mínimos ni máximos; los grupos "
                   "propios con menos de 10 sujetos no se exportan. En el otro equipo quedan como grupos importados.")
        ex = N.export_aggregates(groups, evals, opt)
        st.download_button(f"⬇ Exportar normas ({len(ex['grupos'])} grupos)", json.dumps(ex, ensure_ascii=False, indent=1),
                           f"normas_anthropos_{dt.date.today()}.json", "application/json", width="stretch",
                           disabled=not ex["grupos"])
        if ex["omitidos"]:
            st.caption("No se exportan (n < 10): " + ", ".join(ex["omitidos"]))
        upj = st.file_uploader("Importar normas (.json)", type=["json"], key=f"agj_{ss.get('agn', 0)}")
        if upj:
            try:
                ss.norm_groups, k = N.import_aggregates(json.loads(upj.getvalue()), groups)
                _save()
                ss.norm_flash = (f"{k} grupos importados.", [])
            except ValueError as e:
                ss.norm_flash = (None, [f"No se pudo importar: {e}"])
            ss.agn = ss.get("agn", 0) + 1
            st.rerun()
    if ss.get("norm_flash"):
        ok, warn = ss.pop("norm_flash")
        if ok:
            st.success(ok)
        for w in warn:
            st.warning(w)


# ------------------------------------------------------------------ evaluación individual frente a un grupo
def _cmp_frame(cmp) -> pd.DataFrame:
    rows = []
    for r in cmp["rows"]:
        d = r["dec"]
        rows.append({"Variable": r["nombre"], "Unidad": r["unidad"], "Evaluado": round(r["valor"], d),
                     "Media grupo": round(r["media"], d), "DE": round(r["de"], d + 1) if r["de"] else None,
                     "n": r["n"], "z": round(r["z"], 2) if r["z"] is not None else None,
                     "Percentil": r["pct_txt"] or "–", "Lectura": f'{r["flecha"]} {r["lectura"]}'.strip(),
                     "Avisos": "; ".join(a for a in r["alertas"] if "preliminar" not in a)})
    return pd.DataFrame(rows)


def radar_series(cmp, prev_cmp=None, label="", prev_label=""):
    from pfk import charts as C
    rd = cmp.get("radar") or {}
    esc_, inv = rd.get("escala", "z"), rd.get("invertir", [])
    pts, omit = N.radar_points(cmp["rows"], esc_, inv)
    series = [(label or "evaluación actual", pts, C.BLUE_DARK, True)]
    if prev_cmp:
        pp, _ = N.radar_points(prev_cmp["rows"], esc_, inv)
        series.insert(0, (prev_label or "evaluación anterior", pp, C.RAMP[1], False))
    return series, omit


def individual_block(ev, opt, key, prev=None):
    """Comparación de la evaluación con un grupo; devuelve el resultado si va al informe."""
    groups = _groups()
    st.markdown("##### Comparación con grupo de referencia")
    if not groups:
        st.caption("Crea un grupo con tu base o carga normas de la literatura en la pestaña «📊 Grupos de referencia».")
        return None
    evals = list(ss.evals.values())
    campos = CL.campos(evals)
    fit = {g["id"]: N.matches(ev, g, campos) for g in groups}
    order = sorted(groups, key=lambda g: (bool(fit[g["id"]]), g.get("nombre", "").lower()))
    lab = {g["id"]: ("✓ " if not fit[g["id"]] else "⚠ ") + (g.get("nombre") or "(sin nombre)") +
           (f" — {', '.join(fit[g['id']])}" if fit[g["id"]] else "") for g in groups}
    c1, c2 = st.columns([3, 1])
    gid = c1.selectbox("Grupo", [g["id"] for g in order], format_func=lambda i: lab[i], key=f"cmpg_{key}",
                       help="✓ el evaluado cumple el filtro del grupo; ⚠ no corresponde (se puede comparar igual).")
    incl = c2.toggle("Incluir en el informe", True, key=f"cmpinc_{key}")
    g = next(x for x in groups if x["id"] == gid)
    allv = [k for k, *_ in N.NORM_VARS]
    cur = [k for k in (g.get("vars") or N.DEFAULT_VARS) if k in allv]
    vs = st.multiselect("Variables", allv, default=cur, key=f"cmpv_{key}_{gid}",
                        format_func=lambda k: f"{N.NV[k][0]} ({N.NV[k][1]})" if N.NV[k][1] else N.NV[k][0],
                        help="La selección se guarda en el grupo y servirá también para el deportograma.")
    if vs != cur:
        g["vars"] = vs
        _save()
    cmp = N.compare(ev, g, evals, opt, keys=vs)
    st.caption(f"{N.describe_group(g)} · n = {cmp['n']} · {ESTADO[cmp['estado']]}"
               + (" · el evaluado se excluye del grupo" if cmp["excluido"] else ""))
    if cmp["no_corresponde"]:
        st.warning("El evaluado no corresponde a este grupo: " + ", ".join(cmp["no_corresponde"]) + ".")
    if not cmp["rows"]:
        st.info("No hay variables en común entre el evaluado y el grupo.")
        return None
    st.dataframe(_cmp_frame(cmp).dropna(axis=1, how="all"), hide_index=True, width="stretch")
    met = sorted({r["metodo"] for r in cmp["rows"] if r["metodo"]})
    st.caption("Percentil: " + "; ".join(N.METODO[m] for m in met) + ". La lectura sitúa al evaluado respecto del "
               "grupo; si un valor alto o bajo es favorable depende de la variable y del deporte.")
    if any("asimétrica" in a for r in cmp["rows"] for a in r["alertas"]):
        st.caption("⚠ En variables con distribución asimétrica y sin percentiles del grupo, el percentil se estima con "
                   "la curva normal y puede no ser exacto.")
    _radar_ui(ev, g, cmp, evals, opt, vs, key, prev)
    return cmp if incl else None


def _radar_ui(ev, g, cmp, evals, opt, vs, key, prev):
    from pfk import charts as C
    st.markdown("###### Deportograma")
    rd = dict(g.get("radar") or {"escala": "z", "invertir": []})
    c1, c2, c3 = st.columns([1, 2, 1])
    escala = c1.radio("Escala", ["z", "pct"], index=0 if rd.get("escala", "z") == "z" else 1, key=f"rde_{key}_{g['id']}",
                      format_func=lambda x: {"z": "Puntaje z (−3 a +3)", "pct": "Percentil (0–100)"}[x], horizontal=False)
    inv_opts = [k for k in vs if any(r["key"] == k for r in cmp["rows"])]
    inv = c2.multiselect("Invertir el eje de…", inv_opts, default=[k for k in rd.get("invertir", []) if k in inv_opts],
                         key=f"rdi_{key}_{g['id']}", format_func=lambda k: N.NV[k][0],
                         help="Opcional. Da vuelta el eje para que hacia afuera sea lo favorable en este deporte "
                              "(p. ej., pliegues o masa adiposa). Se marca con ⇄ en el gráfico.")
    show_prev = c3.toggle("Mostrar evaluación anterior", prev is not None, key=f"rdp_{key}", disabled=prev is None)
    new = {"escala": escala, "invertir": inv}
    if new != {"escala": rd.get("escala", "z"), "invertir": rd.get("invertir", [])}:
        g["radar"] = new
        _save()
    cmp["radar"] = new
    prev_cmp = N.compare(prev, g, evals, opt, keys=vs) if (prev is not None and show_prev) else None
    series, omit = radar_series(cmp, prev_cmp, ev.label, prev.label if prev is not None else "")
    cmp["radar_prev"] = prev_cmp
    cmp["radar_labels"] = (ev.label, prev.label if prev is not None else "")
    fig = C.deportograma(series, escala)
    if fig is None:
        st.info("El deportograma necesita al menos 3 variables con valor en la escala elegida.")
        return
    st.plotly_chart(fig, theme=None, config=C.EXPORT_CONFIG)
    notes = []
    if omit:
        notes.append("Sin dato en esta escala: " + ", ".join(omit) + ".")
    if any(p["recortado"] for p in series[-1][1]):
        notes.append("▲ valor fuera de la escala, dibujado en el borde" + (" (±3)." if escala == "z" else " del percentil tabulado."))
    st.caption("Banda gris: " + ("±1 DE del grupo; línea discontinua: media." if escala == "z" else "P25–P75 del grupo; línea discontinua: P50.")
               + " " + " ".join(notes))
