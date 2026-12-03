"""Anthropos — aplicación local (Streamlit).

Ejecutar:  .venv/bin/streamlit run app.py   (o ./iniciar.sh)
"""
from __future__ import annotations

import datetime as dt
import io
import json
import zipfile

import pandas as pd
import streamlit as st

from pfk import charts as C
from pfk import engine as E
from pfk import report as RP
from pfk import protocols as PR
from pfk import store
from pfk.io_pfk import PFKError, read_any
from pfk.model import Evaluation, Options
from pfk.tracking import DEFAULT_PANEL, METRIC, METRICS, build_tracking
from pfk.variables import GROUPS, TOL, VAR, tol_of
from ui_common import measure_editor
import ui_clasificacion

from pathlib import Path as _P

from pfk import __version__

_MARCA = _P(__file__).resolve().parent / "marca"
st.set_page_config(page_title="Anthropos",
                   page_icon=str(_MARCA / "icono_64.png") if (_MARCA / "icono_64.png").exists() else "📐", layout="wide")
try:
    _dark = st.context.theme.type == "dark"
except Exception:  # noqa: BLE001
    _dark = False
_logo = _MARCA / ("logo_horizontal_blanco.png" if _dark else "logo_horizontal.png")
if _logo.exists():
    st.logo(str(_logo), icon_image=str(_MARCA / "icono_256.png"), size="large")
st.markdown("""<style>
.block-container{padding-top:1.6rem;max-width:1400px}
h1,h2,h3{font-family:'Source Serif 4',Georgia,serif}
div[data-testid="stMetricValue"]{font-family:'IBM Plex Mono',Consolas,monospace;font-size:1.55rem}
.small{color:#52514e;font-size:.86rem}
.chip{display:inline-block;border-radius:999px;padding:1px 9px;font-size:.8rem;font-weight:600}
.chip.real{background:#e3f1e3;color:#0a7f0a}.chip.err{background:#f0efec;color:#52514e}.chip.warn{background:#fbeadf;color:#b4541f}
</style>""", unsafe_allow_html=True)

PLOT = dict(theme=None, config=C.EXPORT_CONFIG)
try:
    C.set_theme(st.context.theme.type or "light")
except Exception:  # noqa: BLE001
    C.set_theme("light")
ss = st.session_state


# ===================================================================== estado
def _init():
    if "evals" not in ss:
        ss.evals = {e.id: e for e in store.load_all()}
        ss.saved = set(ss.evals)
    ss.setdefault("user_tem", {})
    ss.setdefault("cfg", store.load_config())
    ss.setdefault("tem_study", {})
    ss.setdefault("evaluators", store.load_evaluators())
    ss.setdefault("refs", store.load_refs())


_init()


def evals_by_athlete():
    groups = {}
    for e in ss.evals.values():
        groups.setdefault(store.athlete_key(e.name), []).append(e)
    for g in groups.values():
        g.sort(key=lambda e: e.date or dt.date.min)
    return dict(sorted(groups.items()))


def add_files(files):
    import tempfile
    from pathlib import Path
    msgs = []
    for f in files:
        try:
            if f.name.lower().endswith(".json"):
                data = json.loads(f.getvalue())
                # respaldo de esta app (lista), respaldo de Anthropos web ({kind: base, records}) o evaluación suelta
                items = data if isinstance(data, list) else data.get("records", [data]) if isinstance(data, dict) else [data]
                if isinstance(data, dict) and isinstance(data.get("evaluadores"), list):   # respaldo web: evaluadores y estudios
                    n_new = 0
                    for ev_ in data["evaluadores"]:
                        if not isinstance(ev_, dict) or not ev_.get("id"):
                            continue
                        cur = next((x for x in ss.evaluators if x["id"] == ev_["id"]), None) or \
                            store.find_evaluator(ss.evaluators, ev_.get("nombre", ""))
                        if not cur:
                            ss.evaluators.append(ev_)
                            n_new += 1
                            continue
                        ids = {s_["id"] for s_ in cur.get("estudios") or []}
                        cur.setdefault("estudios", []).extend(s_ for s_ in ev_.get("estudios") or [] if s_.get("id") not in ids)
                        cur["activo"] = cur.get("activo") or ev_.get("activo")
                    store.save_evaluators(ss.evaluators)
                    msgs.append(("ok", f"{f.name}: evaluadores y estudios test-retest importados ({n_new} nuevo(s))"))
                if isinstance(data, dict) and (isinstance(data.get("grupos"), list) or isinstance(data.get("clasCampos"), list)):
                    from pfk import clasificacion as CL_
                    from pfk import normas as N_
                    if data.get("clasCampos"):          # campos de clasificación propios del respaldo web
                        ss.clas_campos = CL_._union(ss.get("clas_campos") or CL_.load_campos(), data["clasCampos"])
                        CL_.save_campos(ss.clas_campos)
                    if data.get("kind") == "normas":    # archivo de normas agregadas
                        ss.norm_groups, k = N_.import_aggregates(data, ss.get("norm_groups") or N_.load())
                        N_.save(ss.norm_groups)
                        msgs.append(("ok", f"{f.name}: {k} grupos de referencia importados"))
                        continue
                    if data.get("grupos"):              # grupos del respaldo web (definiciones y normas)
                        cur = ss.get("norm_groups") or N_.load()
                        ids = {g["id"] for g in cur}
                        new = [g for g in data["grupos"] if isinstance(g, dict) and g.get("id") and g["id"] not in ids]
                        ss.norm_groups = cur + new
                        N_.save(ss.norm_groups)
                        if new:
                            msgs.append(("ok", f"{f.name}: {len(new)} grupos de referencia importados"))
                if isinstance(data, dict) and data.get("kind") == "base" and not data.get("records"):
                    continue
                for o in items:
                    ev = Evaluation.from_dict(o)
                    ss.evals[ev.id] = ev
                msgs.append(("ok", f"{f.name}: {len(items)} evaluación(es)"))
                continue
            with tempfile.TemporaryDirectory() as td:
                p = Path(td) / f.name
                p.write_bytes(f.getvalue())
                ev = read_any(p)
            ss.evals[ev.id] = ev
            msgs.append(("ok", f"{f.name}: {ev.name} · {ev.label}"))
        except (PFKError, ValueError, KeyError) as e:
            msgs.append(("err", f"{f.name}: {e}"))
    return msgs


# ===================================================================== barra lateral
with st.sidebar:
    st.caption(f"Fraccionamiento de Kerr, somatotipo, Phantom, ETM y seguimiento longitudinal · v{__version__}")
    up = st.file_uploader("Cargar PFK o planilla de registro (.xlsx) o evaluaciones (.json)", type=["xlsx", "xlsm", "json"],
                          accept_multiple_files=True, key=f"up_{ss.get('upn', 0)}")
    if up:
        for kind, m in add_files(up):
            (st.success if kind == "ok" else st.error)(m)
        ss.upn = ss.get("upn", 0) + 1
        st.rerun()

    unsaved = [i for i in ss.evals if i not in ss.saved]
    c1, c2 = st.columns(2)
    if c1.button(f"💾 Guardar ({len(unsaved)})", disabled=not unsaved, width="stretch",
                 help="Guarda en datos/evaluaciones/ las evaluaciones cargadas o editadas"):
        for i in unsaved:
            store.save(ss.evals[i])
        ss.saved |= set(unsaved)
        st.toast("Evaluaciones guardadas en la base local")
    c2.download_button("⬇ Respaldo", width="stretch", file_name=f"pfk_respaldo_{dt.date.today()}.json",
                       data=json.dumps([e.to_dict() for e in ss.evals.values()], ensure_ascii=False, indent=1),
                       mime="application/json", disabled=not ss.evals)

    st.divider()
    st.markdown("**Opciones de cálculo**")
    opt = Options(
        tol_level=st.selectbox("Tolerancia ISAK", ["n2", "n1"],
                               format_func=lambda x: "Niveles 2–4 · pliegues 5 %, otras 1 %" if x == "n2"
                               else "Nivel 1 · pliegues 7,5 %, otras 1,5 %"),
        adjust=st.toggle("Ajustar las 5 masas al peso bruto", False),
        conv=st.selectbox("Densidad → % grasa", ["siri", "brozek"], format_func=lambda x: x.capitalize()),
        sup=st.selectbox("«Suprailíaco» de Yuhasz/Faulkner", ["cres", "supra"],
                         format_func=lambda x: "cresta ilíaca (como la PFK)" if x == "cres" else "supraespinal"),
        pop=st.selectbox("Población de referencia", ["deportista", "general", "infantil"],
                         format_func=lambda x: {"deportista": "Deportista", "general": "Población general",
                                                "infantil": "Niño o adolescente"}[x]),
        ethnicity=st.selectbox("Etnia (solo Lee)", ["", "asiatica", "afro"],
                               format_func=lambda x: {"": "No especificada", "asiatica": "Asiática",
                                                      "afro": "Afrodescendiente"}[x]),
    )
    with st.expander("Institución (aparece en los informes)"):
        cfg = ss.cfg
        cfg["lab"] = st.text_input("Laboratorio o unidad", cfg.get("lab", ""))
        cfg["inst"] = st.text_input("Institución", cfg.get("inst", ""))
        cfg["evaluator"] = st.text_input("Antropometrista por defecto", cfg.get("evaluator", ""))
        if st.button("Guardar datos institucionales"):
            store.save_config(cfg)
            st.toast("Guardado")
        lp = store.logo_path()
        if lp:
            st.image(str(lp), width=160)
            if st.button("Quitar logotipo"):
                store.delete_logo()
                st.rerun()
        lg = st.file_uploader("Logotipo (PNG, JPG o SVG)", type=["png", "jpg", "jpeg", "svg", "webp"],
                              key=f"logo_{ss.get('logo_n', 0)}")
        if lg:
            store.save_logo(lg.getvalue(), lg.name)
            ss.logo_n = ss.get("logo_n", 0) + 1
            st.rerun()
    brand = {"lab": ss.cfg.get("lab", ""), "inst": ss.cfg.get("inst", ""), "logo": store.logo_data_uri()}
    ss.tol_level = opt.tol_level

# ===================================================================== pestañas
st.title("Anthropos")
tab_seg, tab_ind, tab_prot, tab_etm, tab_db, tab_norm = st.tabs(["📈 Seguimiento (comparativo)", "🧍 Evaluación individual",
                                                       "🧩 Protocolo · nueva evaluación", "🎯 Evaluadores · fiabilidad",
                                                       "🗂 Base de evaluaciones", "📊 Grupos de referencia"])
with tab_prot:
    import ui_protocol
    ui_protocol.render()
import ui_reliability  # noqa: E402
with tab_etm:
    ui_reliability.render(opt, brand)
import ui_normas  # noqa: E402
with tab_norm:
    ui_normas.render(opt)

if not ss.evals:
    for t in (tab_seg, tab_ind, tab_db):
        t.info("Carga una o varias PFK (.xlsx), planillas de registro o evaluaciones (.json) desde la barra lateral, "
               "o crea una evaluación en «Protocolo · nueva evaluación».")
    st.stop()

groups = evals_by_athlete()
names = {k: g[-1].name or k for k, g in groups.items()}


@st.cache_data(show_spinner="Calculando el error de medida…", max_entries=20)
def _tracking_cached(payload: str, opt_json: str, user_tem_json: str, rel_json: str, cmd_on: bool):
    evs = [Evaluation.from_dict(o) for o in json.loads(payload)]
    return build_tracking(evs, Options(**json.loads(opt_json)), json.loads(user_tem_json),
                          reliability=json.loads(rel_json) if rel_json else None, cmd_on=cmd_on)


def tracking_for(evs, rel=None, cmd_on=True):
    return _tracking_cached(json.dumps([e.to_dict() for e in evs], ensure_ascii=False, default=str),
                            json.dumps(opt.__dict__), json.dumps(ss.user_tem),
                            json.dumps(rel, ensure_ascii=False, default=str) if rel else "", cmd_on)


def error_source_picker(evs, key):
    """Elige el evaluador cuyo estudio test-retest define el CMD, y si el CMD se usa."""
    names_e = sorted({e.evaluator.strip() for e in evs if e.evaluator and e.evaluator.strip()})
    opts_e = {e["id"]: e for e in ss.evaluators}
    guess = store.find_evaluator(ss.evaluators, names_e[-1] if names_e else ss.cfg.get("evaluator", ""))
    ids = list(opts_e) + [""]
    c1, c2 = st.columns([3, 1])
    eid = c1.selectbox("Error de medida según el evaluador", ids, index=ids.index(guess["id"]) if guess else len(ids) - 1,
                       key=f"evsel_{key}",
                       format_func=lambda i: (f"{opts_e[i]['nombre']} · " + (
                           f"estudio test-retest n = {len(store.active_study(opts_e[i])['sujetos'])} ({store.active_study(opts_e[i])['fecha']})"
                           if store.active_study(opts_e[i]) else "sin estudio test-retest")) if i else
                       "Sin estudio propio (réplicas M1–M3 / tolerancia ISAK)")
    ev_ = opts_e.get(eid)
    cmd_on = c2.toggle("Usar CMD", ev_.get("cmd", True) if ev_ else True, key=f"cmdon_{key}_{eid}",
                       help="Desactivado: se muestran las diferencias sin juzgar si superan el error de medida.")
    if len(names_e) > 1:
        st.caption("⚠️ Estas evaluaciones las hicieron distintos antropometristas (" + ", ".join(names_e)
                   + "): el error entre evaluadores es mayor que el de un solo evaluador.")
    rel = None
    if ev_ and cmd_on:
        _, _, rel = ui_reliability.reliability_for(ev_id=eid, tol_level=opt.tol_level)
    return rel, cmd_on


def fig_zip(figs: dict) -> bytes:
    import tempfile
    buf = io.BytesIO()
    with tempfile.TemporaryDirectory() as td:
        paths = C.export_many(figs, td)
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for p in paths:
                z.write(p, p.name)
    return buf.getvalue()


# --------------------------------------------------------------------- SEGUIMIENTO
with tab_seg:
    multi = {k: g for k, g in groups.items() if len(g) >= 2}
    if not multi:
        st.info("Para el informe comparativo carga al menos 2 evaluaciones del mismo evaluado.")
    else:
        c1, c2 = st.columns([1, 2])
        ak = c1.selectbox("Evaluado", list(multi), format_func=lambda k: f"{names[k]} · {len(multi[k])} evaluaciones")
        g = multi[ak]
        sel = c2.multiselect("Evaluaciones incluidas", [e.id for e in g], default=[e.id for e in g],
                             format_func=lambda i: ss.evals[i].label)
        evs = [ss.evals[i] for i in sel if ss.evals[i].date]
        if len(evs) < 2:
            st.warning("Selecciona al menos 2 evaluaciones con fecha.")
        else:
            rel, cmd_on = error_source_picker(evs, ak)
            T = tracking_for(evs, rel, cmd_on)
            prot = T.evals[-1].protocol_obj()
            av_c = PR.sections_for(sorted({k for e in T.evals for k in e.measured}), T.evals[-1].sex, "cmp")
            with st.expander(f"Informe tipo · protocolo: {prot.name}"):
                sec_cmp = st.pills("Secciones del informe comparativo", av_c, selection_mode="multi",
                                   default=[x for x in prot.report_sections(T.evals[-1].sex, "cmp") if x in av_c],
                                   format_func=lambda x: PR.SECTIONS_CMP[x], key=f"seccmp_{ak}")
            warns = [(e.label, w) for e in T.evals for w in e.warnings]
            if warns:
                with st.expander(f"⚠️ Control de calidad de los datos ({len(warns)})", expanded=True):
                    for lab, w in warns:
                        st.markdown(f"- **{lab}**: {w}")

            # KPIs
            st.markdown(f"#### {names[ak]} · {T.evals[0].label} → {T.evals[-1].label} "
                        f"<span class='small'>({(T.evals[-1].date - T.evals[0].date).days} días)</span>",
                        unsafe_allow_html=True)
            kcols = st.columns(6)
            for col, k in zip(kcols, ["peso", "s6", "adip_kg", "adip_pct", "musc_kg", "imo"]):
                v = T.values[k].dropna()
                if len(v) < 2:
                    continue
                M = METRIC[k]
                d = v.iloc[-1] - v.iloc[0]
                mdc = T.mdc.get(k)
                if not T.cmd_on:
                    col.metric(f"{M.label}{' (' + M.unit + ')' if M.unit else ''}", C.fmt(v.iloc[-1], M.dec),
                               C.fmt(d, M.dec, True), delta_color="off")
                    continue
                real = mdc is not None and abs(d) > mdc
                col.metric(f"{M.label}{' (' + M.unit + ')' if M.unit else ''}", C.fmt(v.iloc[-1], M.dec),
                           f"{C.fmt(d, M.dec, True)} · {'real' if real else 'en el error'}",
                           delta_color="normal" if real else "off",
                           help=f"CMD95 = ±{C.fmt(mdc, M.dec)} ({(T.mdc_src or {}).get(k, '')}). Cambio mayor que el CMD95 → real.")

            st.markdown("##### Resumen de cambios")
            st.markdown(RP.change_table(T), unsafe_allow_html=True)
            if T.cmd_on:
                st.caption("CMD95: cambio mínimo detectable al 95 % = 1,96·√2·error de medida. "
                           + (f"Fuente: {T.rel_label}." if T.rel_label else
                              "Sin estudio test-retest: error de las réplicas o tolerancia ISAK, propagado por Monte Carlo."))
            else:
                st.caption("CMD desactivado: las diferencias se muestran sin interpretar frente al error de medida.")

            figs = {}
            gr_html = RP.growth_section(T.evals, fig=False) if "crecimiento" in av_c else ""
            if gr_html:
                st.markdown("##### Crecimiento: IMC para la edad (OMS 2007)")
                figs["imc_edad_oms"] = RP.growth_chart(T.evals)
                st.plotly_chart(figs["imc_edad_oms"], **PLOT)
                st.markdown(gr_html.replace("<section>", "<div>").replace("</section>", "</div>"), unsafe_allow_html=True)
            if "mapa" in av_c:
                st.markdown("##### Mapa corporal de pliegues y perímetros")
                map_ref = st.segmented_control("Comparar la última evaluación con", ["prev", "first"], default="prev",
                                               format_func=lambda x: "la evaluación anterior" if x == "prev" else "la primera",
                                               key=f"mapref_{ak}") or "prev"
                st.markdown(RP.body_map_section(T, None, map_ref).replace("<h3>", "<h5>").replace("</h3>", "</h5>"),
                            unsafe_allow_html=True)
            else:
                map_ref = "prev"

            st.markdown("##### Seguimiento por variable — cada panel con su propia escala")
            chosen = st.multiselect("Variables", [m.key for m in METRICS], default=DEFAULT_PANEL,
                                    format_func=lambda k: METRIC[k].label + (f" ({METRIC[k].unit})" if METRIC[k].unit else ""))
            ncol = st.radio("Columnas", [2, 3, 4], index=1, horizontal=True)
            if chosen:
                figs["seguimiento"] = C.tracking_panels(T, chosen, cols=ncol)
                st.plotly_chart(figs["seguimiento"], **PLOT)

            st.markdown("##### Composición corporal en 5 componentes")
            c1, c2 = st.columns(2)
            figs["composicion_kg"] = C.composition_stack(T, title="kg")
            figs["composicion_pct"] = C.composition_stack(T, pct=True, title="% del peso")
            c1.plotly_chart(figs["composicion_kg"], **PLOT)
            c2.plotly_chart(figs["composicion_pct"], **PLOT)

            st.markdown("##### Pliegues cutáneos, sitio por sitio")
            figs["pliegues"] = C.skinfold_dumbbell(T)
            st.plotly_chart(figs["pliegues"], **PLOT)

            cols_r = C.date_ramp(len(T.evals))
            pts = []
            for vis, (e, col) in enumerate(zip(T.evals, cols_r), start=1):
                S = E.somatotype(e.V)
                if S["ok"]:
                    pts.append(dict(S, label=e.label, color=col, num=vis))
            if pts:
                st.markdown("##### Somatotipo")
                c1, c2 = st.columns(2)
                figs["somatocarta"] = C.somatochart(pts, title="Somatocarta",
                                                    refs=E.soma_refs(ss.refs, pts[-1]) if ss.get("ref_on", True) else [],
                                                    ref_lines=ss.get("ref_lines", True))
                figs["somatocarta_detalle"] = C.somatochart(pts, title="Detalle de la trayectoria", zoom=True)
                c1.plotly_chart(figs["somatocarta"], **PLOT)
                c2.plotly_chart(figs["somatocarta_detalle"], **PLOT)
                st.markdown(RP.soma_table(T), unsafe_allow_html=True)

            st.markdown("##### Proporcionalidad Phantom")
            gsel = st.multiselect("Grupos", [g_["id"] for g_ in GROUPS], default=["pl", "pe", "di"],
                                  format_func=lambda i: next(g_["name"] for g_ in GROUPS if g_["id"] == i))
            figs["phantom"] = C.phantom_profile([(e.label, col, E.phantom(e.V)["rows"]) for e, col in
                                                 zip(T.evals, cols_r) if E.phantom(e.V)["ok"]], groups=gsel)
            st.plotly_chart(figs["phantom"], **PLOT)

            if T.cmd_on:
                with st.expander("Error de medida usado (y fuente)"):
                    st.markdown(RP.tem_source_table(T) + RP.mdc_source_table(T), unsafe_allow_html=True)
                    st.caption("El estudio test-retest de cada antropometrista se registra en «Evaluadores · fiabilidad».")

            st.markdown("##### Exportar")
            notes = st.text_area("Comentarios del evaluador para el informe", key=f"notes_cmp_{ak}")
            lines_c = st.checkbox("Dejar líneas para escribir a mano", True, key=f"lines_cmp_{ak}")
            html = RP.comparative_report(T, opt, notes=notes, brand=brand, sections=sec_cmp or None,
                                         protocol_name=prot.name if T.evals[-1].protocol else "",
                                         refs=ss.refs if ss.get("ref_on", True) else [], note_lines=lines_c,
                                         map_ref=map_ref)
            base = f"seguimiento_{store.athlete_key(names[ak]).replace(' ', '_')}_{T.evals[-1].date}"
            e1, e2, e3, e4 = st.columns(4)
            e1.download_button("📄 Informe HTML (interactivo)", html, f"{base}.html", "text/html", width="stretch")
            if e2.button("📑 Generar PDF", width="stretch"):
                try:
                    import tempfile
                    from pathlib import Path
                    with tempfile.TemporaryDirectory() as td:
                        pdf = RP.html_to_pdf(html, Path(td) / "i.pdf").read_bytes()
                    ss[f"pdf_{base}"] = pdf
                except Exception as ex:  # noqa: BLE001
                    st.error(f"No se pudo generar el PDF: {ex}")
            if ss.get(f"pdf_{base}"):
                e2.download_button("⬇ Descargar PDF", ss[f"pdf_{base}"], f"{base}.pdf", "application/pdf", width="stretch")
            if e3.button("🖼 Gráficos (SVG/PNG/PDF)", width="stretch"):
                with st.spinner("Exportando gráficos…"):
                    ss[f"zip_{base}"] = fig_zip(figs)
            if ss.get(f"zip_{base}"):
                e3.download_button("⬇ Descargar ZIP", ss[f"zip_{base}"], f"{base}_graficos.zip", "application/zip",
                                   width="stretch")
            xbuf = io.BytesIO()
            with pd.ExcelWriter(xbuf, engine="openpyxl") as xw:
                vt = T.values.copy()
                vt.columns = [METRIC[c].label + (f" ({METRIC[c].unit})" if METRIC[c].unit else "") for c in vt.columns]
                vt.to_excel(xw, sheet_name="Resultados")
                T.changes("first").drop(columns=["dec"]).to_excel(xw, sheet_name="Cambios vs 1.a", index=False)
                T.changes("prev").drop(columns=["dec"]).to_excel(xw, sheet_name="Cambios vs anterior", index=False)
                rw = T.raw.copy()
                rw.columns = [VAR[c].name for c in rw.columns]
                rw.to_excel(xw, sheet_name="Medidas finales")
                T.tem_raw.to_excel(xw, sheet_name="ETM")
                pd.DataFrame({"CMD95": T.mdc}).to_excel(xw, sheet_name="CMD95")
            e4.download_button("📊 Datos (Excel)", xbuf.getvalue(), f"{base}.xlsx", width="stretch",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# --------------------------------------------------------------------- INDIVIDUAL
with tab_ind:
    c1, c2 = st.columns([1, 1])
    ak = c1.selectbox("Evaluado ", list(groups), format_func=lambda k: names[k], key="ind_ath")
    g = groups[ak]
    eid = c2.selectbox("Evaluación", [e.id for e in g][::-1], format_func=lambda i: ss.evals[i].label)
    ev = ss.evals[eid]
    prev_list = [e for e in g if e.date and ev.date and e.date < ev.date]
    prev = prev_list[-1] if prev_list else None

    with st.expander("Datos del evaluado", expanded=False):
        f1, f2, f3, f4 = st.columns(4)
        ev.name = f1.text_input("Nombre", ev.name)
        ev.sex = f2.selectbox("Sexo", ["F", "M", ""], index=["F", "M", ""].index(ev.sex or ""),
                              format_func=lambda x: {"F": "Femenino", "M": "Masculino", "": "—"}[x])
        ev.date = f3.date_input("Fecha de evaluación", ev.date or dt.date.today(), format="DD/MM/YYYY")
        ev.birth = f4.date_input("Fecha de nacimiento", ev.birth, format="DD/MM/YYYY",
                                 min_value=dt.date(1920, 1, 1), max_value=dt.date.today())
        f1, f2 = st.columns(2)
        ev.evaluator = f1.text_input("Antropometrista", ev.evaluator)
        ev.isak_level = f2.text_input("Nivel ISAK", ev.isak_level)
        st.caption("Clasificación del sujeto (para los grupos de referencia; texto libre, se ordena en «Base de evaluaciones»)")
        if ui_clasificacion.form_for(ev, eid):
            ss.saved.discard(ev.id)
        if ev.age:
            st.caption(f"Edad: {ev.age:.1f} años")
        if ev.age is not None and ev.age < 18 or ev.talla_madre or ev.talla_padre:
            g1, g2, g3, g4 = st.columns(4)
            ev.talla_madre = g1.number_input("Talla de la madre (cm)", 120.0, 210.0, ev.talla_madre, 0.1, key=f"tm_{eid}")
            ev.origen_madre = g2.selectbox("Talla de la madre", ["", "medida", "informada"],
                                           index=["", "medida", "informada"].index(ev.origen_madre or ""),
                                           format_func=lambda x: x or "—", key=f"om_{eid}")
            ev.talla_padre = g3.number_input("Talla del padre (cm)", 120.0, 220.0, ev.talla_padre, 0.1, key=f"tp_{eid}")
            ev.origen_padre = g4.selectbox("Talla del padre", ["", "medida", "informada"],
                                           index=["", "medida", "informada"].index(ev.origen_padre or ""),
                                           format_func=lambda x: x or "—", key=f"op_{eid}")
            st.caption("Tallas de los padres biológicos: solo para la talla adulta predicha (Khamis–Roche).")

    with st.expander("Medidas M1–M3 (editables)", expanded=False):
        prot_keys = set(ev.protocol_obj().vars) | set(ev.measured)
        show_all = st.toggle("Mostrar todas las variables", False, key=f"all_{eid}",
                             help="Por defecto se muestran las del protocolo y las medidas")
        keys = [k for k in VAR if show_all or k in prot_keys]
        newM = measure_editor(ev.M, keys, key=f"ed_{eid}_{int(show_all)}", tol_level=opt.tol_level)
        if not show_all:  # conservar variables fuera de la vista
            newM = {**{k: v for k, v in ev.M.items() if k not in keys}, **newM}
        if newM != {k: v for k, v in ev.M.items() if any(x is not None for x in v)}:
            ev.M = newM
            ev.warnings = [w for w in ev.warnings if "fecha" in w]
            ev.validate()
            ss.saved.discard(ev.id)
            st.rerun()

    R = ev.compute(opt)
    K, S, Q = R["K"], R["S"], R["Q"]
    for w in ev.warnings:
        st.warning(w)
    I = {x["k"]: x for x in R["I"]}
    kc = st.columns(6)
    kc[0].metric("Masa corporal", f"{C.fmt(R['V'].get('peso'), 1)} kg")
    if "s6" in I:
        kc[1].metric("Σ 6 pliegues", f"{C.fmt(I['s6']['v'], 1)} mm")
    if K["ok"]:
        kc[2].metric("Masa adiposa", f"{C.fmt(K['by']['adip']['kg'], 1)} kg", f"{C.fmt(K['by']['adip']['pctPeso'], 1)} %",
                     delta_color="off")
        kc[3].metric("Masa muscular", f"{C.fmt(K['by']['musc']['kg'], 1)} kg", f"{C.fmt(K['by']['musc']['pctPeso'], 1)} %",
                     delta_color="off")
        kc[4].metric("Índice músculo/óseo", C.fmt(I["imo"]["v"], 2) if "imo" in I else "–")
    if S["ok"]:
        kc[5].metric("Somatotipo", f"{C.fmt(S['endo'], 1)}-{C.fmt(S['meso'], 1)}-{C.fmt(S['ecto'], 1)}", S["cls"],
                     delta_color="off")

    figs_i = {}
    pf_html = RP.profile_section(ev, ev.protocol_obj(), fig=False)
    if pf_html and RP.growth_chart([ev], height=360):
        figs_i["imc_edad_oms"] = RP.growth_chart([ev], height=360)
    if pf_html:
        st.markdown(pf_html.replace("<h3>", "<h5>").replace("</h3>", "</h5>")
                    .replace("<section>", "<div>").replace("</section>", "</div>"), unsafe_allow_html=True)
        if "imc_edad_oms" in figs_i:
            st.markdown("##### IMC para la edad · OMS 2007 (5–19 años)")
            st.plotly_chart(figs_i["imc_edad_oms"], **PLOT)
    elif ev.age is None:
        st.caption("Registra la fecha de nacimiento para ver el perfil por edad (niños y jóvenes o adulto mayor).")
    import ui_normas
    norma_i = ui_normas.individual_block(ev, opt, eid, prev)
    if K["ok"]:
        st.markdown("##### Fraccionamiento en 5 componentes (Kerr, 1988)")
        c1, c2 = st.columns([3, 2])
        figs_i["kerr"] = C.kerr_bars(K)
        figs_i["kerr_donut"] = C.kerr_donut(K)
        c1.plotly_chart(figs_i["kerr"], **PLOT)
        c2.plotly_chart(figs_i["kerr_donut"], **PLOT)
        msg = (f"Masa estructurada {C.fmt(K['est'], 2)} kg · diferencia con el peso bruto "
               f"{C.fmt(K['dif'], 2, True)} kg ({C.fmt(K['difPct'], 2, True)} %)")
        (st.success if K["valid"] else st.warning)(msg + (" · medición válida (±5 %)" if K["valid"] else " · revisar (> 5 %)"))
    elif "kerr" in ev.protocol_obj().analyses():
        st.warning("Kerr no disponible; faltan: " + ", ".join(VAR[k].name if k in VAR else k for k in K["missing"]))

    c1, c2 = st.columns([2, 3])
    with c1:
        st.markdown("##### Índices")
        st.dataframe(pd.DataFrame([{"Índice": x["name"], "Valor": round(x["v"], 2), "Unidad": x["unit"]} for x in R["I"]]),
                     hide_index=True, width="stretch", height=430)
    with c2:
        st.markdown("##### Ecuaciones de % de grasa (análisis secundario)")
        figs_i["ecuaciones"] = C.equations_dots(Q)
        st.plotly_chart(figs_i["ecuaciones"], **PLOT)
        with st.expander("Detalle y alertas de cada ecuación"):
            st.dataframe(pd.DataFrame([{"Ecuación": q["name"], "% grasa": round(q["pct"], 1) if q.get("pct") else None,
                                        "Estado": {"ok": "aplicable", "warn": "con alerta", "na": "no aplicable"}[q["status"]],
                                        "Alertas": " ".join(q["alerts"])} for q in Q]), hide_index=True, width="stretch")

    c1, c2 = st.columns(2)
    if S["ok"]:
        pts = ([dict(E.somatotype(prev.V), label=prev.label, color=C.RAMP[0])] if prev and E.somatotype(prev.V)["ok"] else [])
        pts.append(dict(S, label=ev.label, color=C.BLUE_DARK))
        refs_now = E.soma_refs(ss.refs, S) if ss.get("ref_on", True) else []
        figs_i["somatocarta"] = C.somatochart(pts, title="Somatocarta" + (" (con la evaluación anterior)" if prev else ""),
                                              refs=refs_now, ref_lines=ss.get("ref_lines", True))
        c1.plotly_chart(figs_i["somatocarta"], **PLOT)
    if R["P"]["ok"] and "phantom" in PR.sections_for(ev.measured, ev.sex):
        series = ([(prev.label, C.RAMP[0], E.phantom(prev.V)["rows"])] if prev else []) + \
                 [(ev.label, C.BLUE_DARK, R["P"]["rows"])]
        figs_i["phantom"] = C.phantom_profile(series, title="Proporcionalidad Phantom", groups=["pl", "pe", "di"])
        c2.plotly_chart(figs_i["phantom"], **PLOT)

    if S["ok"]:
        with st.expander(f"Comparar el somatotipo con referencias ({len(ss.refs)})", expanded=bool(ss.refs)):
            st.caption("Escribe somatotipos de referencia (una evaluación anterior, la media de un equipo o de un "
                       "deporte). Se ubican en la somatocarta y se calcula su distancia al evaluado: SDD (en la "
                       "somatocarta; ≥ 2 = diferentes) y SAD (actitudinal; ≥ 1 = diferentes). Se guardan para todas "
                       "las evaluaciones.")
            rdf = pd.DataFrame([{"Nombre": r.get("name", ""), "Endo": r.get("endo"), "Meso": r.get("meso"),
                                 "Ecto": r.get("ecto")} for r in ss.refs] or [{"Nombre": "", "Endo": None, "Meso": None,
                                                                                "Ecto": None}])
            for c_ in ("Endo", "Meso", "Ecto"):
                rdf[c_] = rdf[c_].astype(float)
            red = st.data_editor(rdf, num_rows="dynamic", hide_index=True, width="stretch", key=f"refs_{ss.get('refs_v', 0)}",
                                 column_config={c_: st.column_config.NumberColumn(c_, format="%.1f", min_value=0.1,
                                                                                  max_value=14) for c_ in ("Endo", "Meso", "Ecto")})
            new_refs = [{"name": str(r.Nombre or "").strip() or f"Referencia {i + 1}", "endo": float(r.Endo),
                         "meso": float(r.Meso), "ecto": float(r.Ecto)}
                        for i, r in enumerate(red.itertuples()) if not any(pd.isna(x) for x in (r.Endo, r.Meso, r.Ecto))]
            if new_refs != ss.refs:
                ss.refs = new_refs
                store.save_refs(new_refs)
                st.rerun()
            rr = E.soma_refs(ss.refs, S)
            if rr:
                st.dataframe(pd.DataFrame([{"Referencia": r["name"], "Categoría": r["cls"], "SDD": round(r["SDD"], 2),
                                            "SAD": round(r["SAD"], 2),
                                            "": "diferente" if r["SAD"] >= 1 or r["SDD"] >= 2 else "similar"} for r in rr]),
                             hide_index=True, width="stretch")
            b1, b2, b3 = st.columns(3)
            if b1.button("➕ Copiar el somatotipo actual como referencia", width="stretch"):
                ss.refs = ss.refs + [{"name": f"{ev.name} {ev.label}", "endo": round(S["endo"], 2),
                                      "meso": round(S["meso"], 2), "ecto": round(S["ecto"], 2)}]
                store.save_refs(ss.refs)
                ss.refs_v = ss.get("refs_v", 0) + 1
                st.rerun()
            ss.ref_lines = b2.toggle("Unir con líneas al evaluado", ss.get("ref_lines", True))
            ss.ref_on = b3.toggle("Mostrar referencias", ss.get("ref_on", True))

    st.markdown("##### Error técnico de medición de esta evaluación")
    ft = C.tem_bars(R["R"], opt.tol_level)
    if ft is not None:
        figs_i["etm"] = ft
        st.plotly_chart(ft, **PLOT)
        need3 = [VAR[k].name for k, r in R["R"].items() if r["needThird"]]
        if need3:
            st.warning("Diferencia M1–M2 sobre la tolerancia sin 3.ª medida en: " + ", ".join(need3))
    else:
        st.caption("Esta evaluación no tiene réplicas.")

    st.markdown("##### Exportar")
    notes_i = st.text_area("Comentarios del evaluador", key=f"notes_{eid}")
    prot_i = ev.protocol_obj()
    av_i = PR.sections_for(ev.measured, ev.sex, "ind")
    sec_ind = st.pills(f"Secciones del informe (protocolo: {prot_i.name})", av_i, selection_mode="multi",
                       default=[x for x in prot_i.report_sections(ev.sex) if x in av_i],
                       format_func=lambda x: PR.SECTIONS_IND[x], key=f"secind_{eid}")
    o1, o2 = st.columns(2)
    lines_i = o1.checkbox("Dejar líneas para escribir a mano", True, key=f"lines_{eid}")
    eq_all = o2.checkbox("Incluir también las ecuaciones no aplicables", False, key=f"eqall_{eid}")
    html_i = RP.individual_report(ev, opt, notes=notes_i, brand=brand, prev=prev, sections=sec_ind or [],
                                  refs=ss.refs if ss.get("ref_on", True) else [], note_lines=lines_i, eq_all=eq_all,
                                  norma=norma_i)
    base_i = f"evaluacion_{store.athlete_key(ev.name).replace(' ', '_')}_{ev.date}"
    e1, e2, e3, e4 = st.columns(4)
    e1.download_button("📄 Informe HTML", html_i, f"{base_i}.html", "text/html", width="stretch")
    if e2.button("📑 Generar PDF ", width="stretch"):
        try:
            import tempfile
            from pathlib import Path
            with tempfile.TemporaryDirectory() as td:
                ss[f"pdf_{base_i}"] = RP.html_to_pdf(html_i, Path(td) / "i.pdf").read_bytes()
        except Exception as ex:  # noqa: BLE001
            st.error(f"No se pudo generar el PDF: {ex}")
    if ss.get(f"pdf_{base_i}"):
        e2.download_button("⬇ Descargar PDF ", ss[f"pdf_{base_i}"], f"{base_i}.pdf", "application/pdf", width="stretch")
    if e3.button("🖼 Gráficos (SVG/PNG/PDF) ", width="stretch"):
        with st.spinner("Exportando gráficos…"):
            ss[f"zip_{base_i}"] = fig_zip(figs_i)
    if ss.get(f"zip_{base_i}"):
        e3.download_button("⬇ Descargar ZIP ", ss[f"zip_{base_i}"], f"{base_i}_graficos.zip", "application/zip",
                           width="stretch")
    e4.download_button("💾 Evaluación (.json)", json.dumps(ev.to_dict(), ensure_ascii=False, indent=1),
                       f"{base_i}.json", "application/json", width="stretch")

# --------------------------------------------------------------------- BASE
with tab_db:
    from pfk import clasificacion as CL
    clas_cols = [c for c in ui_clasificacion._campos() if any(CL.get(e, c) for e in ss.evals.values())]
    rows = []
    for e in sorted(ss.evals.values(), key=lambda e: (store.athlete_key(e.name), e.date or dt.date.min)):
        o = {}
        try:
            from pfk.tracking import outcomes
            o = outcomes(e.V, e.sex, e.age, opt)
        except Exception:  # noqa: BLE001
            pass
        rows.append({"id": e.id, "Evaluado": e.name, "Fecha": e.date, "Sexo": e.sex, "Edad": round(e.age, 1) if e.age else None,
                     "Disciplina": e.activity, **{c: CL.get(e, c) for c in clas_cols}, "Masa kg": o.get("peso"), "Σ6 mm": o.get("s6"),
                     "Adiposa %": o.get("adip_pct"), "Muscular kg": o.get("musc_kg"),
                     "Alertas": len(e.warnings), "Guardada": "✔" if e.id in ss.saved else "—", "Archivo": e.source})
    df = pd.DataFrame(rows)
    st.dataframe(df.drop(columns=["id"]).round(2), hide_index=True, width="stretch")
    c1, c2 = st.columns([3, 1])
    dsel = c1.multiselect("Quitar evaluaciones", df["id"].tolist(),
                          format_func=lambda i: f"{ss.evals[i].name} · {ss.evals[i].label}")
    if c2.button("🗑 Quitar seleccionadas", disabled=not dsel,
                 help="Las quita de la sesión y borra su archivo de datos/evaluaciones/ (el Excel original no se toca)"):
        for i in dsel:
            store.delete(i)
            ss.evals.pop(i, None)
            ss.saved.discard(i)
        st.rerun()
    st.divider()
    ui_clasificacion.render_admin()
