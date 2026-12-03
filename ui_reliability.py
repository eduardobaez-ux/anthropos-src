"""Pestaña «Evaluadores · fiabilidad»: evaluadores, estudios test-retest (error típico de Hopkins)
y ETM intrasesión de las réplicas."""
from __future__ import annotations

import datetime as dt
import json

import pandas as pd
import streamlit as st

from pfk import charts as C
from pfk import engine as E
from pfk import reliability as RL
from pfk import report as RP
from pfk import store
from pfk.tracking import METRIC
from pfk.variables import GROUPS, VAR, tol_of

ss = st.session_state
PLOT = dict(theme=None, config=C.EXPORT_CONFIG)
LEVELS = ["", "1", "2", "3", "4"]


def _save():
    store.save_evaluators(ss.evaluators)


def evaluator_options():
    return {e["id"]: e for e in ss.evaluators}


def reliability_for(ev_name: str | None = None, ev_id: str | None = None, tol_level="n2"):
    """(evaluador, estudio, resultados con «label») del evaluador indicado, o (ev, None, None)."""
    ev = next((e for e in ss.evaluators if e["id"] == ev_id), None) if ev_id else store.find_evaluator(ss.evaluators, ev_name)
    st_ = store.active_study(ev)
    if not st_:
        return ev, None, None
    res = _analyze_cached(json.dumps(st_, ensure_ascii=False, default=str), tol_level)
    return ev, st_, dict(res, label=RL.summary_label(ev, st_, res))


@st.cache_data(show_spinner=False, max_entries=30)
def _analyze_cached(study_json: str, tol_level: str):
    return RL.analyze(json.loads(study_json), tol_level=tol_level)


# ------------------------------------------------------------------ tabla de resultados
def results_frame(res: dict, derived=False) -> pd.DataFrame:
    rows = []
    items = res["derived"].items() if derived else ((k, res["raw"][k]) for g in GROUPS for k, *_ in g["vars"] if k in res["raw"])
    for k, r in items:
        lab = (METRIC[k].label + (f" ({METRIC[k].unit})" if METRIC[k].unit else "")) if derived else f"{VAR[k].name} ({VAR[k].unit})"
        flags = []
        if not derived and r.get("supera_tol"):
            flags.append("supera tolerancia")
        if r["sesgo_relevante"]:
            flags.append("sesgo entre días")
        rows.append({"Variable": lab, "n": r["n"], "Media": r["media"], "TE": r["te"],
                     "TE %": r["pct"], "IC 90 % TE %": (f"{C.fmt(r['cv_lo'], 2)}–{C.fmt(r['cv_hi'], 2)}" if r["log"] else
                                                       f"{C.fmt(r['te_lo'] / r['media'] * 100, 2)}–{C.fmt(r['te_hi'] / r['media'] * 100, 2)}"
                                                       if r["media"] else "–"),
                     "Tipo": "CV log" if r["log"] else "TE/media",
                     **({} if derived else {"Tolerancia %": r["tol"]}),
                     "Sesgo": r["sesgo"], "CCI": r["icc"], "CMD95": r["cmd"],
                     "ETM ISAK": r["tem_isak"], "Aviso": ", ".join(flags)})
    return pd.DataFrame(rows)


def show_results(res: dict, key: str):
    n = res["n"]
    if n < RL.MIN_N:
        st.warning(f"Hay {n} sujetos con datos en 2 días o más; se necesitan al menos {RL.MIN_N}.")
        return
    if n < RL.GOOD_N:
        st.info(f"Estimación preliminar: con {n} sujetos el IC del error típico es amplio. Amplía a 10–20 sujetos.")
    over = [VAR[k].name for k, r in res["raw"].items() if r.get("supera_tol")]
    bias = [VAR[k].name for k, r in res["raw"].items() if r["sesgo_relevante"]]
    c1, c2, c3 = st.columns(3)
    c1.metric("Sujetos", n)
    c2.metric("Variables medidas", len(res["raw"]))
    c3.metric("Sobre la tolerancia ISAK", len(over))
    if over:
        st.markdown("<span class='chip warn'>supera la tolerancia</span> " + ", ".join(over), unsafe_allow_html=True)
    if bias:
        st.markdown("<span class='chip warn'>sesgo sistemático entre días</span> " + ", ".join(bias)
                    + " <span class='small'>(revisa la técnica o el momento de medición; no entra en el error típico)</span>",
                    unsafe_allow_html=True)
    fmt = {c: st.column_config.NumberColumn(format="%.3f") for c in ("Media", "TE", "TE %", "Sesgo", "CCI", "CMD95", "ETM ISAK")}
    st.dataframe(results_frame(res), hide_index=True, width="stretch", column_config=fmt)
    f = C.te_forest(res["raw"], title="Error típico (%) con IC 90 % frente a la tolerancia ISAK")
    if f:
        st.plotly_chart(f, key=f"forest_{key}", **PLOT)
    if res["derived"]:
        st.markdown("**Variables derivadas** — error típico directo (se usa en el seguimiento en vez de la propagación)")
        st.dataframe(results_frame(res, derived=True), hide_index=True, width="stretch", column_config=fmt)


# ------------------------------------------------------------------ borrador del estudio
def _blank(keys, n, days):
    subj = pd.DataFrame({"Sujeto": [f"S{i + 1}" for i in range(n)], "Sexo": [None] * n, "Edad": [None] * n})
    subj["Edad"] = subj["Edad"].astype(float)
    D = [pd.DataFrame([[None] * len(keys) for _ in range(n)], columns=keys, dtype=float) for _ in range(days)]
    return {"subj": subj, "days": D, "keys": keys}


def _resize(draft, keys, n, days):
    new = _blank(keys, n, days)
    m = min(n, len(draft["subj"]))
    new["subj"].iloc[:m] = draft["subj"].iloc[:m].values
    for j in range(min(days, len(draft["days"]))):
        for k in keys:
            if k in draft["days"][j]:
                new["days"][j].loc[:m - 1, k] = draft["days"][j][k].iloc[:m].values
    return new


def _draft_to_study(draft, meta):
    subs = []
    for i, row in draft["subj"].iterrows():
        dias = []
        for D in draft["days"]:
            dias.append({k: float(D[k].iloc[i]) for k in draft["keys"] if k in D and pd.notna(D[k].iloc[i])})
        if sum(1 for d in dias if d) >= 2:
            sx = str(row["Sexo"] if isinstance(row["Sexo"], str) else "").strip().upper()[:1]
            subs.append({"id": str(row["Sujeto"] or f"S{i + 1}"), "sexo": sx if sx in ("M", "F") else "",
                         "edad": float(row["Edad"]) if pd.notna(row["Edad"]) else None, "dias": dias})
    return dict(meta, sujetos=subs)


def _draft_from_subjects(subs, keys, days):
    d = _blank(keys, len(subs), days)
    for i, s in enumerate(subs):
        d["subj"].loc[i, ["Sujeto", "Sexo"]] = [s["id"], s.get("sexo") or None]
        d["subj"].loc[i, "Edad"] = s.get("edad")
        for j, day in enumerate(s["dias"][:days]):
            for k in keys:
                if k in day:
                    d["days"][j].loc[i, k] = day[k]
    return d


# ------------------------------------------------------------------ pestaña
def render(opt, brand):
    ss.setdefault("evaluators", store.load_evaluators())
    st.markdown("##### Evaluadores y fiabilidad test-retest")
    st.markdown(
        "<span class='small'>Cada antropometrista mide a ≥ 5 sujetos (idealmente 10–20 o más) en <b>dos días distintos</b>. "
        "Con eso Anthropos calcula su <b>error típico</b> (Hopkins, 2000: TE = DE de las diferencias / √2, sin el sesgo "
        "entre días) y su <b>cambio mínimo detectable</b> (CMD95 = 1,96·√2·TE), que luego se usa en el seguimiento de "
        "las evaluaciones que él o ella haga. El CMD se puede desactivar por evaluador.</span>", unsafe_allow_html=True)

    opts = evaluator_options()
    c1, c2 = st.columns([2, 1])
    choices = list(opts) + ["__new__"]
    default = next((e["id"] for e in ss.evaluators if store.athlete_key(e["nombre"]) ==
                    store.athlete_key(ss.cfg.get("evaluator", ""))), choices[0])
    sel = c1.selectbox("Evaluador", choices, index=choices.index(ss.get("rel_sel", default)) if ss.get("rel_sel", default) in choices else 0,
                       format_func=lambda i: "➕ Nuevo evaluador" if i == "__new__" else
                       f"{opts[i]['nombre']}" + (f" · ISAK {opts[i]['nivel']}" if opts[i].get("nivel") else "")
                       + f" · {len(opts[i].get('estudios') or [])} estudio(s)")
    ss.rel_sel = sel

    if sel == "__new__":
        with st.form("new_eval"):
            a, b = st.columns([3, 1])
            nm = a.text_input("Nombre del antropometrista", ss.cfg.get("evaluator", "") if not ss.evaluators else "")
            lv = b.selectbox("Nivel ISAK", LEVELS, format_func=lambda x: x or "—")
            cmd = st.toggle("Usar el cambio mínimo detectable en sus informes", True)
            if st.form_submit_button("Crear evaluador", type="primary"):
                if not nm.strip():
                    st.error("Escribe un nombre.")
                elif store.find_evaluator(ss.evaluators, nm):
                    st.error("Ya existe un evaluador con ese nombre.")
                else:
                    ev = {"id": RL.new_id(nm), "nombre": nm.strip(), "nivel": lv, "cmd": cmd, "activo": None, "estudios": []}
                    ss.evaluators.append(ev)
                    _save()
                    ss.rel_sel = ev["id"]
                    st.rerun()
        _intra_session(opt)
        return

    ev = opts[sel]
    with c2:
        st.write("")
        new_cmd = st.toggle("CMD activado", ev.get("cmd", True), key=f"cmd_{sel}",
                            help="Desactivado: los informes de este evaluador muestran las diferencias sin juzgar si superan el error de medida.")
        if new_cmd != ev.get("cmd", True):
            ev["cmd"] = new_cmd
            _save()
    with st.expander("Datos del evaluador"):
        a, b, c = st.columns([3, 1, 1])
        nm = a.text_input("Nombre", ev["nombre"], key=f"nm_{sel}")
        lv = b.selectbox("Nivel ISAK", LEVELS, index=LEVELS.index(ev.get("nivel", "")), key=f"lv_{sel}",
                         format_func=lambda x: x or "—")
        c.write("")
        if c.button("Guardar", key=f"sv_{sel}"):
            ev["nombre"], ev["nivel"] = nm.strip() or ev["nombre"], lv
            _save()
            st.rerun()
        if st.checkbox("Quiero eliminar este evaluador y sus estudios", key=f"delchk_{sel}"):
            if st.button("Eliminar definitivamente", type="primary", key=f"del_{sel}"):
                ss.evaluators = [e for e in ss.evaluators if e["id"] != sel]
                _save()
                ss.pop("rel_sel", None)
                st.rerun()

    # --------------------------------------------------- estudios guardados
    studies = sorted(ev.get("estudios") or [], key=lambda s: s.get("fecha", ""), reverse=True)
    act = store.active_study(ev)
    if studies:
        st.markdown("**Estudios test-retest**")
        for s in studies:
            res = _analyze_cached(json.dumps(s, ensure_ascii=False, default=str), opt.tol_level)
            is_act = act and s["id"] == act["id"]
            with st.expander(f"{'✅ ' if is_act else ''}{s.get('fecha', '')} · {res['n']} sujetos · {res['k']} días"
                             f"{' · ' + s['descripcion'] if s.get('descripcion') else ''}", expanded=is_act and len(studies) == 1):
                show_results(res, s["id"])
                b1, b2, b3, b4 = st.columns(4)
                if not is_act and b1.button("Usar este estudio", key=f"act_{s['id']}"):
                    ev["activo"] = s["id"]
                    _save()
                    st.rerun()
                html = RP.reliability_report(ev, s, res, brand=brand, tol_level=opt.tol_level)
                base = f"fiabilidad_{store.athlete_key(ev['nombre']).replace(' ', '_')}_{s.get('fecha', '')}"
                b2.download_button("📄 Certificado (HTML)", html, f"{base}.html", "text/html", key=f"h_{s['id']}", width="stretch")
                if b3.button("📑 Certificado PDF", key=f"p_{s['id']}", width="stretch"):
                    import tempfile
                    from pathlib import Path
                    try:
                        with tempfile.TemporaryDirectory() as td:
                            ss[f"pdf_{s['id']}"] = RP.html_to_pdf(html, Path(td) / "c.pdf").read_bytes()
                    except Exception as e:  # noqa: BLE001
                        st.error(f"No se pudo generar el PDF: {e}")
                if ss.get(f"pdf_{s['id']}"):
                    b3.download_button("⬇ PDF", ss[f"pdf_{s['id']}"], f"{base}.pdf", "application/pdf", key=f"pd_{s['id']}")
                b4.download_button("💾 Datos (.json)", json.dumps(s, ensure_ascii=False, indent=1), f"{base}.json",
                                   "application/json", key=f"j_{s['id']}", width="stretch")
                if st.checkbox("Eliminar este estudio", key=f"dchk_{s['id']}") and st.button("Confirmar eliminación", key=f"d_{s['id']}"):
                    ev["estudios"] = [x for x in ev["estudios"] if x["id"] != s["id"]]
                    if ev.get("activo") == s["id"]:
                        ev["activo"] = None
                    _save()
                    st.rerun()
    else:
        st.info("Este evaluador aún no tiene estudio test-retest: sus informes usan el ETM de las réplicas o la tolerancia ISAK.")

    # --------------------------------------------------- nuevo estudio
    st.markdown("---")
    st.markdown("##### Nuevo estudio test-retest")
    step = st.segmented_control("Paso", ["1 · Diseño", "2 · Datos", "3 · Resultados y guardar"],
                                default="1 · Diseño", key=f"step_{sel}", label_visibility="collapsed") or "1 · Diseño"
    dk = f"draft_{sel}"
    meta_k = f"meta_{sel}"
    ss.setdefault(meta_k, {"fecha": dt.date.today().isoformat(), "descripcion": "", "intervalo": "", "n": 10, "dias": 2,
                           "grupos": ["bas", "pl", "pe"]})
    meta = ss[meta_k]

    if step.startswith("1"):
        a, b, c = st.columns(3)
        meta["fecha"] = a.date_input("Fecha del estudio", dt.date.fromisoformat(meta["fecha"]), key=f"f_{sel}").isoformat()
        meta["n"] = int(b.number_input("Sujetos", 5, 200, int(meta["n"]), key=f"n_{sel}",
                                       help="Mínimo 5; con 10–20 o más el error típico es mucho más preciso."))
        meta["dias"] = c.selectbox("Días de medición", [2, 3], index=[2, 3].index(meta["dias"]), key=f"d_{sel}")
        meta["grupos"] = st.multiselect("Variables incluidas", [g["id"] for g in GROUPS], default=meta["grupos"],
                                        format_func=lambda i: next(g["name"] for g in GROUPS if g["id"] == i), key=f"g_{sel}")
        a, b = st.columns(2)
        meta["intervalo"] = a.text_input("Intervalo entre días", meta["intervalo"], placeholder="p. ej. 2–7 días, misma hora",
                                         key=f"i_{sel}")
        meta["descripcion"] = b.text_input("Descripción", meta["descripcion"], placeholder="p. ej. estudiantes de Nutrición, 2026",
                                           key=f"ds_{sel}")
        n_ = meta["n"]
        st.caption(f"Con {n_} sujetos y 2 días, el IC 90 % del error típico va de ≈ {C.fmt(math_ci(n_)[0], 2)}× a "
                   f"{C.fmt(math_ci(n_)[1], 2)}× el valor estimado. Cada día usa el valor final de sus réplicas (M1–M3).")
        gkeys = [k for g in GROUPS if g["id"] in meta["grupos"] for k, *_ in g["vars"]]
        prev = [k for k in meta.get("vars") or gkeys if k in gkeys]
        meta["vars"] = st.multiselect("Ajusta las variables del estudio", gkeys, default=prev or gkeys,
                                      format_func=lambda k: f"{VAR[k].name} ({VAR[k].unit})", key=f"v_{sel}_{','.join(meta['grupos'])}")
        keys = [k for k in gkeys if k in meta["vars"]]
        st.markdown("**Planilla maestra**: descárgala con estas variables, regístrala en terreno y súbela en el paso 2.")
        a, b, c = st.columns([1, 1, 2])
        meta["reps"] = a.selectbox("Medidas por variable y día", [1, 2, 3], index=[1, 2, 3].index(meta.get("reps", 2)),
                                   key=f"rp_{sel}", help="Con 2 se usa la media; con 3, la mediana (ISAK).")
        nfil = b.number_input("Filas de sujetos", 5, 200, max(int(meta["n"]), 20), key=f"nf_{sel}")
        c.write("")
        c.download_button("⬇ Planilla maestra test-retest (.xlsx)",
                          RL.build_template(keys, meta["dias"], meta["reps"], int(nfil), ev["nombre"]) if keys else b"",
                          f"planilla_test-retest_{store.athlete_key(ev['nombre']).replace(' ', '_')}.xlsx",
                          "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", disabled=not keys,
                          key=f"tpl_{sel}", width="stretch")
        if ss.get(dk) is None or ss[dk]["keys"] != keys or len(ss[dk]["subj"]) != n_ or len(ss[dk]["days"]) != meta["dias"]:
            ss[dk] = _resize(ss[dk], keys, n_, meta["dias"]) if ss.get(dk) else _blank(keys, n_, meta["dias"])
        return

    draft = ss.get(dk)
    if draft is None:
        st.info("Primero define el diseño en el paso 1.")
        return

    if step.startswith("2"):
        src = st.radio("Origen de los datos", ["Cargar la planilla maestra completada", "Ingresar o pegar desde Excel",
                                               "Detectar pares en la base de evaluaciones"],
                       horizontal=True, key=f"src_{sel}")
        if src.startswith("Cargar"):
            up = st.file_uploader("Planilla maestra completada (.xlsx o .csv)", type=["xlsx", "csv"], key=f"up_{sel}")
            if up:
                subs, warns = RL.parse_template(up.getvalue())
                for w in warns:
                    st.warning(w)
                if subs:
                    ks = [k for k in VAR if any(k in d for s_ in subs for d in s_["dias"])]
                    nd = max(len(s_["dias"]) for s_ in subs)
                    st.caption(f"{len(subs)} sujeto(s) · {nd} días · {len(ks)} variables: "
                               + ", ".join(VAR[k].name for k in ks[:12]) + ("…" if len(ks) > 12 else ""))
                    if st.button(f"Usar estos {len(subs)} sujetos", type="primary", key=f"usetpl_{sel}"):
                        ss[dk] = _draft_from_subjects(subs, ks, nd)
                        meta.update(n=max(len(subs), 5), dias=nd)
                        ss[f"ver_{sel}"] = ss.get(f"ver_{sel}", 0) + 1
                        st.toast("Planilla cargada: revisa los datos y pasa al paso 3")
                        st.rerun()
        if src.startswith("Detectar"):
            a, b = st.columns([2, 1])
            maxd = a.slider("Días máximos entre las dos evaluaciones de un mismo sujeto", 1, 30, 14, key=f"mx_{sel}")
            only = b.checkbox(f"Solo evaluaciones de {ev['nombre']}", True, key=f"on_{sel}")
            subs = RL.from_evaluations(list(ss.get("evals", {}).values()), maxd, ev["nombre"] if only else "")
            st.caption(f"Pares encontrados: {len(subs)} sujeto(s).")
            if subs and st.button(f"Usar estos {len(subs)} sujetos", type="primary", key=f"use_{sel}"):
                ss[dk] = _draft_from_subjects(subs, draft["keys"], meta["dias"])
                meta["n"] = max(len(subs), 5)
                ss[f"ver_{sel}"] = ss.get(f"ver_{sel}", 0) + 1
                st.rerun()
        st.caption("Puedes pegar un bloque copiado desde Excel en cada tabla (clic en la primera celda y Ctrl+V). "
                   "Sexo M/F y edad permiten calcular el error típico de las variables derivadas (Σ6, masas de Kerr…).")
        tabs = st.tabs(["Sujetos"] + [f"Día {j + 1}" for j in range(len(draft["days"]))])
        with tabs[0]:
            draft["subj"] = st.data_editor(draft["subj"], key=f"subj_{sel}_{ss.get(f'ver_{sel}', 0)}", width="stretch", hide_index=True,
                                           column_config={"Sexo": st.column_config.SelectboxColumn(options=["M", "F"]),
                                                          "Edad": st.column_config.NumberColumn(format="%.1f")})
        for j, t in enumerate(tabs[1:]):
            with t:
                draft["days"][j] = st.data_editor(
                    draft["days"][j], key=f"day{j}_{sel}_{ss.get(f'ver_{sel}', 0)}", width="stretch",
                    column_config={k: st.column_config.NumberColumn(f"{VAR[k].name} ({VAR[k].unit})", format="%.2f")
                                   for k in draft["keys"]})
        return

    study = _draft_to_study(draft, {k: meta[k] for k in ("fecha", "descripcion", "intervalo")})
    res = RL.analyze(study, tol_level=opt.tol_level)
    show_results(res, "draft")
    if res["n"] >= RL.MIN_N and st.button("💾 Guardar estudio y usarlo en los informes de este evaluador", type="primary"):
        study["id"] = RL.new_id(ev["id"], study["fecha"])
        ev.setdefault("estudios", []).append(study)
        ev["activo"] = study["id"]
        _save()
        ss.pop(dk, None)
        ss.pop(meta_k, None)
        st.toast("Estudio guardado")
        st.rerun()

    _intra_session(opt)


def math_ci(n, k=2):
    """Factores del IC 90 % del error típico (multiplican el TE estimado)."""
    df = (n - 1) * (k - 1)
    return (df / RL.chi2_q(0.95, df)) ** 0.5, (df / RL.chi2_q(0.05, df)) ** 0.5


# ------------------------------------------------------------------ ETM intrasesión (réplicas)
def _intra_session(opt):
    with st.expander("ETM intrasesión de las réplicas M1–M3 (control de calidad, ISAK)"):
        st.markdown("<span class='small'>ETM = √(Σ(x − x̄ᵢ)² / Σ(kᵢ − 1)) (Perini et al., 2005) con las réplicas tomadas en una "
                    "misma sesión. Mide la técnica del evaluador, pero no la variación entre días: para el seguimiento "
                    "es preferible el estudio test-retest de arriba. Si lo aplicas, se usa solo en las variables que el "
                    "estudio test-retest no cubra.</span>", unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        gid = c1.selectbox("Grupo", [g_["id"] for g_ in GROUPS], index=1,
                           format_func=lambda i: next(g_["name"] for g_ in GROUPS if g_["id"] == i))
        n_sub = c2.number_input("Sujetos", 2, 80, 10)
        k_rep = c3.selectbox("Medidas por sujeto", [2, 3])
        gvars = next(g_["vars"] for g_ in GROUPS if g_["id"] == gid)
        cols = [f"{k}·M{j + 1}" for k, *_ in gvars for j in range(k_rep)]
        key = f"{gid}_{k_rep}"
        ss.setdefault("tem_study", {})
        base_df = ss.tem_study.get(key)
        if base_df is None or len(base_df) != n_sub:
            old = base_df
            base_df = pd.DataFrame([[None] * len(cols) for _ in range(int(n_sub))], columns=cols, dtype=float)
            if old is not None:
                m = min(len(old), len(base_df))
                base_df.iloc[:m] = old.iloc[:m].values
        if st.button("Rellenar con las réplicas de las evaluaciones cargadas (un sujeto/sesión por fila)"):
            rows = []
            for e in ss.get("evals", {}).values():
                r = []
                for k, *_ in gvars:
                    m = (e.M.get(k) or []) + [None] * 3
                    r += m[:k_rep]
                if sum(x is not None for x in r) >= 2:
                    rows.append(r)
            base_df = pd.DataFrame(rows or [[None] * len(cols)], columns=cols, dtype=float)
        ed = st.data_editor(base_df, num_rows="dynamic", width="stretch", key=f"etm_{key}",
                            column_config={c: st.column_config.NumberColumn(f"{VAR[c.split('·')[0]].name} {c.split('·')[1]}",
                                                                             format="%.2f") for c in cols})
        ss.tem_study[key] = ed
        res = []
        for k, name, unit, _ in gvars:
            rows_k = [[ed[f"{k}·M{j + 1}"].iloc[i] for j in range(k_rep)] for i in range(len(ed))]
            rows_k = [[None if pd.isna(x) else float(x) for x in r] for r in rows_k]
            t = E.tem_group(rows_k)
            if t:
                tol = tol_of(k, opt.tol_level)
                res.append({"key": k, "Variable": name, "n": t["n"], "Media": t["mean"], "ETM": t["tem"],
                            "ETM %": t["temPct"], "R": t["R"], "Tolerancia %": tol,
                            "Estado": "✔ dentro" if t["temPct"] <= tol else "✖ supera"})
        if res:
            rdf = pd.DataFrame(res)
            st.dataframe(rdf.drop(columns=["key"]).round(3), hide_index=True, width="stretch")
            a1, a2 = st.columns(2)
            if a1.button("Usar estos ETM % donde no haya estudio test-retest"):
                for r in res:
                    ss.user_tem[r["key"]] = float(r["ETM %"])
                st.toast("ETM aplicados")
            if a2.button("Quitar los ETM manuales de este grupo"):
                for r in res:
                    ss.user_tem.pop(r["key"], None)
        if ss.get("user_tem"):
            st.markdown("**ETM manuales en uso:** " + ", ".join(f"{VAR[k].name} {C.fmt(v, 2)} %" for k, v in ss.user_tem.items()))
