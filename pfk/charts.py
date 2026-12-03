"""Gráficos Plotly: evaluación individual e informe comparativo.

Principios: una escala por variable (paneles pequeños, nunca doble eje), banda del error de
medida (CMD95) en cada panel, colores fijos por componente, rampa ordinal para las fechas
(más antigua = más clara, más reciente = más oscura) y etiquetas directas selectivas.
"""
from __future__ import annotations

import math

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .tracking import METRIC, Tracking
from .variables import GROUPS, VAR

# ----------------------------------------------------------------- tema
FONT = "IBM Plex Sans, Segoe UI, Helvetica, Arial, sans-serif"
INK, MUTED, FAINT, GRID, SURFACE = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e1", "#fcfcfb"
BAND = "rgba(82,81,78,0.10)"
BLUE, BLUE_DARK = "#2a78d6", "#184f95"
COMP_COLORS = {"adip": "#eda100", "musc": "#e34948", "osea": "#2a78d6", "resid": "#1baf7a", "piel": "#6250d6"}
STATUS = {"ok": "#0ca30c", "warn": "#ec835a", "na": "#a3a29c", "critical": "#d03b3b"}
RAMP = ["#86b6ef", "#6da7ec", "#5598e7", "#3987e5", "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281"]

THEME = "light"
_LIGHT = dict(INK=INK, MUTED=MUTED, FAINT=FAINT, GRID=GRID, SURFACE=SURFACE, BAND=BAND, BLUE=BLUE,
              BLUE_DARK=BLUE_DARK, RAMP=list(RAMP))
_DARK = dict(INK="#f0efec", MUTED="#c3c2b7", FAINT="#8a8984", GRID="#2c323b", SURFACE="#14181f",
             BAND="rgba(240,239,236,0.10)", BLUE="#5598e7", BLUE_DARK="#b7d3f6",
             RAMP=["#1c5cab", "#256abf", "#2a78d6", "#3987e5", "#5598e7", "#6da7ec", "#86b6ef", "#9ec5f4", "#b7d3f6"])


def set_theme(mode: str):
    """'light' | 'dark'. Los gráficos leen estos colores al construirse."""
    global THEME
    THEME = "dark" if mode == "dark" else "light"
    globals().update(_DARK if THEME == "dark" else _LIGHT)


class use_theme:
    """Contexto para construir con un tema y restaurar el anterior (los informes siempre en claro)."""
    def __init__(self, mode):
        self.mode = mode

    def __enter__(self):
        self.prev = THEME
        set_theme(self.mode)

    def __exit__(self, *a):
        set_theme(self.prev)


EXPORT_CONFIG = {
    "displaylogo": False,
    "toImageButtonOptions": {"format": "png", "scale": 3},
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
}


def fmt(v, d=1, sign=False):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "–"
    s = f"{v:+.{d}f}" if sign else f"{v:.{d}f}"
    return s.replace(".", ",").replace("-", "−")


def date_ramp(n):
    """n colores ordinales (antiguo → reciente)."""
    if n <= 1:
        return [RAMP[-2]]
    idx = np.linspace(0, len(RAMP) - 1, n).round().astype(int)
    return [RAMP[i] for i in idx]


def _base_layout(fig, title=None, height=None, legend=True):
    fig.update_layout(
        template="plotly_white" if THEME == "light" else "plotly_dark", font=dict(family=FONT, size=13, color=INK), separators=", ",
        paper_bgcolor=SURFACE, plot_bgcolor=SURFACE, height=height,
        title=dict(text=title, x=0, xanchor="left", font=dict(size=17)) if title else None,
        margin=dict(l=60, r=24, t=70 if title else 30, b=50), showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=12, color=MUTED)),
        hoverlabel=dict(bgcolor=SURFACE, bordercolor=GRID, font=dict(family=FONT, color=INK, size=12.5)),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, ticks="outside", tickcolor=GRID, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, tickfont=dict(color=MUTED))
    return fig


# =================================================================== INFORME COMPARATIVO
def tracking_panels(T: Tracking, metrics: list[str], cols=3, title=None, panel_h=250):
    """Paneles pequeños, cada uno con su escala. Banda gris = 1.ª evaluación ± CMD95.
    Punto relleno = el cambio respecto de la evaluación anterior supera el CMD95."""
    metrics = [m for m in metrics if m in T.values and T.values[m].notna().sum() >= 1]
    n = len(metrics)
    rows = max(1, math.ceil(n / cols))
    titles = []
    for m in metrics:
        M = METRIC[m]
        v = T.values[m].dropna()
        mdc = T.mdc.get(m)
        mdc = None if mdc is None or (isinstance(mdc, float) and math.isnan(mdc)) else float(mdc)
        sub = ""
        if len(v) >= 2:
            dt_ = v.iloc[-1] - v.iloc[0]
            is_real = bool(mdc and abs(dt_) > mdc)
            sub = (f"Δ {fmt(dt_, M.dec, True)}"
                   + ((" · <b>cambio real</b>" if is_real else " · dentro del error") + f" (±{fmt(mdc, M.dec)})"
                      if mdc else ""))
            sub = f"<br><span style='font-size:11.5px;color:{INK if is_real else MUTED}'>{sub}</span>"
        titles.append(f"<b>{M.label}</b>" + (f" <span style='color:{MUTED}'>({M.unit})</span>" if M.unit else "") + sub)
    total_h = rows * panel_h + 130
    fig = make_subplots(rows=rows, cols=cols, subplot_titles=titles,
                        vertical_spacing=min(0.3, 120 / total_h), horizontal_spacing=0.07)
    dates = list(T.values.index)
    for i, m in enumerate(metrics):
        r, c = i // cols + 1, i % cols + 1
        M = METRIC[m]
        s = T.values[m]
        mdc = T.mdc.get(m)
        mdc = None if mdc is None or (isinstance(mdc, float) and math.isnan(mdc)) else float(mdc)
        valid = s.dropna()
        base = valid.iloc[0]
        # banda del error de medida
        if mdc:
            fig.add_trace(go.Scatter(x=[dates[0], dates[-1], dates[-1], dates[0]],
                                     y=[base - mdc, base - mdc, base + mdc, base + mdc], fill="toself", mode="lines",
                                     fillcolor=BAND, line=dict(width=0), hoverinfo="skip", showlegend=False),
                          row=r, col=c)
            fig.add_trace(go.Scatter(x=[dates[0], dates[-1]], y=[base, base], mode="lines",
                                     line=dict(color=FAINT, width=1, dash="dot"), hoverinfo="skip",
                                     showlegend=False), row=r, col=c)
        # serie
        real, hover, prev = [], [], None
        for d, v in s.items():
            head = f"{d:%d-%m-%Y}<br><b>{fmt(v, M.dec)} {M.unit}</b>"
            if prev is None or math.isnan(v):
                real.append(False)
                hover.append(head)
            else:
                dv = v - prev
                is_real = bool(mdc and abs(dv) > mdc)
                real.append(is_real)
                hover.append(head + f"<br>Δ vs anterior: {fmt(dv, M.dec, True)}" +
                             (f"<br>CMD95 ±{fmt(mdc, M.dec)} · {'<b>cambio real</b>' if is_real else 'dentro del error'}"
                              if mdc else ""))
            if not math.isnan(v):
                prev = v
        fig.add_trace(go.Scatter(
            x=dates, y=s.values, mode="lines+markers", connectgaps=True,
            line=dict(color=BLUE, width=2),
            marker=dict(size=[12 if x else 9 for x in real], color=[BLUE_DARK if x else SURFACE for x in real],
                        line=dict(color=[BLUE_DARK if x else BLUE for x in real], width=2)),
            hovertemplate="%{text}<extra></extra>", text=hover, showlegend=False), row=r, col=c)
        # etiquetas directas: primera, última y cambios reales
        for j, (d, v) in enumerate(s.items()):
            if math.isnan(v) or not (j == 0 or j == len(s) - 1 or real[j]):
                continue
            fig.add_annotation(x=d, y=v, text=fmt(v, M.dec), showarrow=False, yshift=15,
                               font=dict(size=11.5, color=INK), row=r, col=c)
        # escala propia con margen; mínimo = banda de error, así el ruido no parece tendencia
        lo, hi = valid.min(), valid.max()
        if mdc:
            lo, hi = min(lo, base - mdc), max(hi, base + mdc)
        span = (hi - lo) or abs(base) * 0.05 or 1
        fig.update_yaxes(range=[lo - span * 0.22, hi + span * 0.32], nticks=5, row=r, col=c)
        fig.update_xaxes(tickvals=dates, ticktext=[f"{d:%d-%m-%y}" for d in dates],
                         range=[dates[0] - (dates[-1] - dates[0]) * 0.1 - _td(1),
                                dates[-1] + (dates[-1] - dates[0]) * 0.1 + _td(1)], row=r, col=c)
    _base_layout(fig, title, height=total_h, legend=False)
    fig.update_layout(margin=dict(t=115 if title else 70, b=78))
    for a in fig.layout.annotations[:n]:
        a.update(font=dict(size=13.5, color=INK), yanchor="bottom", yshift=6)
    fig.add_annotation(xref="paper", yref="paper", x=0, y=0, yshift=-70, xanchor="left", showarrow=False,
                       align="left", font=dict(size=11.5, color=MUTED),
                       text="Banda gris: 1.ª evaluación ± cambio mínimo detectable (CMD95 = 1,96·√2·ETM propagado).<br>"
                            "Punto relleno: el cambio respecto de la evaluación anterior supera el CMD95. "
                            "Δ: última − primera evaluación (± CMD95).")
    return fig


def _td(days):
    import datetime as _dt
    return _dt.timedelta(days=days)


def composition_stack(T: Tracking, pct=False, title=None):
    """5 masas de Kerr por evaluación, barras apiladas (kg o % del peso)."""
    dates = list(T.values.index)
    x = [f"{d:%d-%m-%Y}" for d in dates]
    fig = go.Figure()
    order = [("adip", "Masa adiposa"), ("musc", "Masa muscular"), ("osea", "Masa ósea"),
             ("resid", "Masa residual"), ("piel", "Masa de piel")]
    for k, name in order:
        kg = T.values[f"{k}_kg"]
        y = kg / T.values["peso"] * 100 if pct else kg
        fig.add_trace(go.Bar(
            x=x, y=y, name=name, marker=dict(color=COMP_COLORS[k], line=dict(color=SURFACE, width=2)),
            text=[fmt(v, 1) for v in y], textposition="inside", insidetextanchor="middle",
            textfont=dict(color="white" if k in ("musc", "osea", "piel") else INK, size=12),
            customdata=np.stack([kg, kg / T.values["peso"] * 100], axis=1),
            hovertemplate=f"<b>{name}</b><br>%{{x}}<br>%{{customdata[0]:.2f}} kg · %{{customdata[1]:.1f}} %<extra></extra>"))
    fig.update_layout(barmode="stack", bargap=0.45)
    _base_layout(fig, title, height=440)
    fig.update_layout(legend=dict(orientation="v", yanchor="top", y=1, x=1.02, xanchor="left", traceorder="reversed",
                                  font=dict(size=12, color=MUTED)), margin=dict(r=130, t=50 if title else 20))
    fig.update_yaxes(title_text="% del peso" if pct else "kg")
    return fig


REF_COLORS = ["#eb6834", "#1baf7a", "#6250d6", "#e87ba4", "#eda100", "#008300", "#e34948"]


def somatochart(points, title=None, path=True, height=560, zoom=False, refs=None, ref_lines=True):
    """points: lista de dict {endo, meso, ecto, X, Y, label, color}. Con path=True dibuja la trayectoria.
    refs: somatotipos de referencia (engine.soma_refs) en rombos huecos; ref_lines los une al último punto."""
    refs = refs or []
    R3 = math.sqrt(3)
    Vt = [(-6, -6 / R3), (0, 12 / R3), (6, -6 / R3)]
    rad = 12
    out = []
    for cI, aI, bI in [(1, 0, 2), (0, 2, 1), (2, 1, 0)]:
        cx, cy = Vt[cI]
        a = math.atan2(Vt[aI][1] - cy, Vt[aI][0] - cx)
        b = math.atan2(Vt[bI][1] - cy, Vt[bI][0] - cx)
        dl = b - a
        while dl > math.pi:
            dl -= 2 * math.pi
        while dl <= -math.pi:
            dl += 2 * math.pi
        for k in range(41):
            t = a + dl * k / 40
            out.append((cx + rad * math.cos(t), (cy + rad * math.sin(t)) * R3))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[p[0] for p in out], y=[p[1] for p in out], mode="lines", fill="toself",
                             fillcolor="rgba(42,120,214,0.05)", line=dict(color=INK, width=1.6),
                             hoverinfo="skip", showlegend=False))
    for x, y in Vt:
        L = math.hypot(x, y)
        fig.add_trace(go.Scatter(x=[x, x - x / L * rad], y=[y * R3, (y - y / L * rad) * R3], mode="lines",
                                 line=dict(color=FAINT, width=1, dash="dash"), hoverinfo="skip", showlegend=False))
    for txt, x, y in [("ENDOMORFIA", -7.5, -7.4), ("MESOMORFIA", 0, 13.2), ("ECTOMORFIA", 7.5, -7.4)]:
        fig.add_annotation(x=x, y=y, text=txt, showarrow=False, font=dict(size=11, color=MUTED))
    if path and len(points) > 1:
        for a, b in zip(points[:-1], points[1:]):
            if math.hypot(b["X"] - a["X"], (b["Y"] - a["Y"]) / R3) < 0.15:
                continue
            fig.add_annotation(x=b["X"], y=b["Y"], ax=a["X"], ay=a["Y"], xref="x", yref="y", axref="x", ayref="y",
                               showarrow=True, arrowhead=2, arrowsize=1.1, arrowwidth=1.8, arrowcolor=b["color"],
                               standoff=8, startstandoff=8, text="")
    me = points[-1] if points else None
    for j, r in enumerate(refs):
        col = REF_COLORS[j % len(REF_COLORS)]
        if ref_lines and me:
            fig.add_trace(go.Scatter(x=[me["X"], r["X"]], y=[me["Y"], r["Y"]], mode="lines", hoverinfo="skip",
                                     line=dict(color=col, width=1.4, dash="dot"), showlegend=False))
        extra = (f"<br>SDD {fmt(r['SDD'], 2)} · SAD {fmt(r['SAD'], 2)} vs {me['label']}" if "SDD" in r and me else "")
        fig.add_trace(go.Scatter(
            x=[r["X"]], y=[r["Y"]], mode="markers+text", name=r["name"],
            marker=dict(size=13, symbol="diamond-open", color=col, line=dict(color=col, width=2.6)),
            text=[r["name"]], textposition="bottom center", textfont=dict(size=11, color=MUTED),
            hovertemplate=(f"<b>{r['name']}</b> (referencia)<br>Endo {fmt(r['endo'], 2)} · Meso {fmt(r['meso'], 2)} · "
                           f"Ecto {fmt(r['ecto'], 2)}{extra}<extra></extra>")))
    numbered = len(points) > 1      # seguimiento: número de visita en el punto; la fecha va en la leyenda al pie
    for i, p in enumerate(points):
        fig.add_trace(go.Scatter(
            x=[p["X"]], y=[p["Y"]], mode="markers+text" if numbered else "markers",
            name=f"{p.get('num', i + 1)} · {p['label']}" if numbered else p["label"],
            marker=dict(size=22 if numbered else 13, color=p["color"], line=dict(color=SURFACE, width=2)),
            text=[str(p.get("num", i + 1))] if numbered else None, textposition="middle center",
            textfont=dict(size=12, color="white", family=FONT),
            hovertemplate=(f"<b>{p.get('num', i + 1) if numbered else ''}{' · ' if numbered else ''}{p['label']}</b><br>"
                           f"Endo {fmt(p['endo'], 2)} · Meso {fmt(p['meso'], 2)} · "
                           f"Ecto {fmt(p['ecto'], 2)}<br>X {fmt(p['X'], 2)} · Y {fmt(p['Y'], 2)}"
                           + (f"<br>{p['cls']}" if p.get("cls") else "") + "<extra></extra>")))
    if zoom:  # detalle: encuadre alrededor de los puntos, misma relación de aspecto
        xs0, ys0 = [p["X"] for p in points + refs], [p["Y"] for p in points + refs]
        cx, cy = (min(xs0) + max(xs0)) / 2, (min(ys0) + max(ys0)) / 2
        hw = max((max(xs0) - min(xs0)) / 2 + 0.8, (max(ys0) - min(ys0)) / 2 / R3 + 0.8, 1.2)
        xs, ys = [cx - hw + 1, cx + hw - 1], [cy - hw * R3 + 1, cy + hw * R3 - 1]
    else:
        xs = [p["X"] for p in points + refs] + [-9, 9]
        ys = [p["Y"] for p in points + refs] + [-9, 15]
    _base_layout(fig, title, height=height, legend=len(points) + len(refs) > 1)
    if len(points) + len(refs) > 1:   # leyenda al pie (fechas de cada visita), no sobre el gráfico
        fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.13, x=0, title_text="Visitas: ",
                                      font=dict(size=12, color=INK), itemsizing="constant"),
                          margin=dict(b=110))
    fig.update_xaxes(range=[min(xs) - 1, max(xs) + 1], zeroline=False, showgrid=True, gridcolor=GRID,
                     dtick=0.5 if zoom else 2,
                     title_text="X = ecto − endo")
    fig.update_yaxes(range=[min(ys) - 1, max(ys) + 1], scaleanchor="x", scaleratio=1 / R3,
                     dtick=1 if zoom else 4,
                     title_text="Y = 2·meso − (endo + ecto)")
    return fig


def phantom_profile(series, title=None, groups=None):
    """series: lista de (etiqueta, color, filas phantom). Perfil z (Ross y Wilson, 1974)."""
    groups = groups or [g["id"] for g in GROUPS]
    keys = [k for g in GROUPS if g["id"] in groups for k, _, _, ph in g["vars"] if ph]
    present = set()
    for _, _, rows in series:
        present |= {r["key"] for r in rows}
    keys = [k for k in keys if k in present]
    names = [VAR[k].name for k in keys][::-1]
    fig = go.Figure()
    fig.add_vrect(x0=-1, x1=1, fillcolor=BAND, line_width=0, layer="below")
    fig.add_vline(x=0, line=dict(color=FAINT, width=1))
    for label, color, rows in series:
        zmap = {r["key"]: r for r in rows}
        ks = [k for k in keys if k in zmap][::-1]
        fig.add_trace(go.Scatter(
            x=[zmap[k]["z"] for k in ks], y=[VAR[k].name for k in ks], mode="lines+markers", name=label,
            line=dict(color=color, width=1.6), marker=dict(size=9, color=color, line=dict(color=SURFACE, width=1.5)),
            customdata=[[zmap[k]["v"], VAR[k].unit] for k in ks],
            hovertemplate=f"<b>{label}</b><br>%{{y}}: %{{customdata[0]:.1f}} %{{customdata[1]}}<br>z = %{{x:.2f}}<extra></extra>"))
    _base_layout(fig, title, height=max(320, 26 * len(keys) + 140), legend=len(series) > 1)
    fig.update_yaxes(categoryorder="array", categoryarray=names, showgrid=False, tickfont=dict(color=INK, size=12))
    zs = [r["z"] for _, _, rows in series for r in rows if r["key"] in keys]
    lim = max(3, math.ceil(max(abs(z) for z in zs) + 0.5)) if zs else 3
    fig.update_xaxes(range=[-lim, lim], showgrid=True, gridcolor=GRID, zeroline=False, dtick=1,
                     title_text="puntaje z Phantom")
    fig.update_layout(margin=dict(l=210))
    return fig


def skinfold_dumbbell(T: Tracking, title=None):
    """Pliegue por pliegue: todas las evaluaciones (rampa ordinal), Δ primera→última y si supera el CMD95."""
    keys = [k for k in ["tri", "sub", "bic", "cres", "supra", "abd", "mus_p", "pan_p"] if T.raw[k].notna().sum() >= 1]
    rc = T.raw_changes(keys).set_index("key") if len(T.raw) > 1 else None
    dates = list(T.raw.index)
    cols = date_ramp(len(dates))
    names = [VAR[k].name for k in keys][::-1]
    fig = go.Figure()
    for k in keys:
        s = T.raw[k].dropna()
        fig.add_trace(go.Scatter(x=[s.min(), s.max()], y=[VAR[k].name] * 2, mode="lines",
                                 line=dict(color=GRID, width=6), hoverinfo="skip", showlegend=False))
    for d, c in zip(dates, cols):
        vals = [T.raw.loc[d, k] for k in keys]
        fig.add_trace(go.Scatter(x=vals, y=[VAR[k].name for k in keys], mode="markers", name=f"{d:%d-%m-%Y}",
                                 marker=dict(size=12, color=c, line=dict(color=SURFACE, width=1.5)),
                                 hovertemplate=f"<b>{d:%d-%m-%Y}</b><br>%{{y}}: %{{x:.1f}} mm<extra></extra>"))
    if rc is not None:
        xmax = np.nanmax(T.raw[keys].values)
        for k in keys:
            if k not in rc.index:
                continue
            r = rc.loc[k]
            txt = f"Δ {fmt(r['delta'], 1, True)} mm" + ("" if r["real"] is None else
                                                       " · <b>real</b>" if r["real"] else f" · ±{fmt(r['cmd95'], 1)}")
            fig.add_annotation(x=xmax, y=VAR[k].name, text=txt, showarrow=False, xanchor="left", xshift=18,
                               font=dict(size=11.5, color=INK if r["real"] else MUTED))
    _base_layout(fig, title, height=60 + 44 * len(keys) + 80)
    fig.update_yaxes(categoryorder="array", categoryarray=names, showgrid=False, tickfont=dict(color=INK))
    fig.update_xaxes(title_text="mm", showgrid=True, gridcolor=GRID, rangemode="tozero")
    fig.update_layout(margin=dict(l=150, r=190))
    return fig


# =================================================================== EVALUACIÓN INDIVIDUAL
def kerr_bars(K, title=None):
    comp = K["comp"]
    fig = go.Figure(go.Bar(
        y=[c["name"] for c in comp][::-1], x=[c["kg"] for c in comp][::-1], orientation="h",
        marker=dict(color=[COMP_COLORS[c["k"]] for c in comp][::-1], line=dict(color=SURFACE, width=2)),
        text=[f"{fmt(c['kg'], 1)} kg · {fmt(c['pctPeso'], 1)} %" for c in comp][::-1], textposition="outside",
        textfont=dict(color=INK, size=12.5), cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:.2f} kg<extra></extra>"))
    _base_layout(fig, title, height=300, legend=False)
    fig.update_xaxes(title_text="kg", showgrid=True, gridcolor=GRID, range=[0, max(c["kg"] for c in comp) * 1.35])
    fig.update_yaxes(showgrid=False, tickfont=dict(color=INK))
    fig.update_layout(margin=dict(l=130), bargap=0.35)
    return fig


def kerr_donut(K, title=None):
    """Las 5 masas en kg: los mismos valores que las barras (y el mismo % del peso en el detalle).
    Las porciones son proporcionales a la suma de las 5 masas (masa estructurada), que puede diferir del
    peso medido; por eso no se rotulan con «% del peso», que no suma 100."""
    comp = K["comp"]
    tot = sum(c["kg"] for c in comp)
    fig = go.Figure(go.Pie(
        labels=[c["name"] for c in comp], values=[c["kg"] for c in comp], hole=0.58, sort=False,
        marker=dict(colors=[COMP_COLORS[c["k"]] for c in comp], line=dict(color=SURFACE, width=2)),
        text=[f"{fmt(c['kg'], 1)} kg" if c["kg"] / tot >= 0.07 else "" for c in comp], textinfo="text",
        textposition="inside", insidetextorientation="horizontal", textfont=dict(size=12),
        customdata=[[fmt(c["kg"], 2), fmt(c["pctPeso"], 1), fmt(c["kg"] / tot * 100, 1)] for c in comp],
        hovertemplate="<b>%{label}</b><br>%{customdata[0]} kg · %{customdata[1]} % del peso"
                      "<br>%{customdata[2]} % de la masa estructurada<extra></extra>"))
    fig.add_annotation(text=f"<b>{fmt(K['est'], 1)} kg</b><br><span style='font-size:11px;color:{MUTED}'>"
                            f"suma de las 5 masas</span>", showarrow=False, font=dict(size=17))
    _base_layout(fig, title, height=340)
    fig.update_layout(legend=dict(orientation="v", y=0.5, x=1.02, yanchor="middle"))
    return fig


def equations_dots(Q, title=None):
    rows = [q for q in Q if q.get("pct") is not None]
    rows = sorted(rows, key=lambda q: q["pct"])
    lab = {"ok": "aplicable", "warn": "con alerta"}
    fig = go.Figure()
    for st in ("ok", "warn"):
        rs = [q for q in rows if q["status"] == st]
        if not rs:
            continue
        fig.add_trace(go.Scatter(
            x=[q["pct"] for q in rs], y=[q["name"] for q in rs], mode="markers+text", name=lab[st],
            marker=dict(size=13, color=STATUS[st], symbol="circle" if st == "ok" else "diamond",
                        line=dict(color=SURFACE, width=1.5)),
            text=[fmt(q["pct"], 1) + " %" for q in rs], textposition="middle right", textfont=dict(color=INK),
            customdata=["<br>".join(q["alerts"]) or "sin alertas" for q in rs],
            hovertemplate="<b>%{y}</b><br>%{x:.1f} %<br>%{customdata}<extra></extra>"))
    _base_layout(fig, title, height=max(260, 34 * len(rows) + 120))
    fig.update_yaxes(categoryorder="array", categoryarray=[q["name"] for q in rows], showgrid=False,
                     tickfont=dict(color=INK))
    xs = [q["pct"] for q in rows] or [0, 30]
    fig.update_xaxes(title_text="% grasa", showgrid=True, gridcolor=GRID, range=[0, max(xs) * 1.25])
    fig.update_layout(margin=dict(l=300))
    return fig


def tem_bars(rep, tol_level="n2", title=None):
    """ETM % por variable con réplica, frente a la tolerancia ISAK."""
    from .variables import tol_of
    keys = [k for k, r in rep.items() if r["temPct"] is not None]
    if not keys:
        return None
    names = [VAR[k].name for k in keys]
    vals = [rep[k]["temPct"] for k in keys]
    tols = [tol_of(k, tol_level) for k in keys]
    over = [v > t for v, t in zip(vals, tols)]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=vals, y=names, orientation="h", name="ETM %",
                         marker=dict(color=[STATUS["critical"] if o else BLUE for o in over]),
                         text=[fmt(v, 2) + (" · supera" if o else "") for v, o in zip(vals, over)],
                         textposition="outside", cliponaxis=False, textfont=dict(color=INK),
                         hovertemplate="<b>%{y}</b><br>ETM %{x:.2f} %<extra></extra>"))
    fig.add_trace(go.Scatter(x=tols, y=names, mode="markers", name="tolerancia ISAK",
                             marker=dict(symbol="line-ns", size=18, line=dict(color=INK, width=2.5)),
                             hovertemplate="tolerancia %{x:.1f} %<extra></extra>"))
    _base_layout(fig, title, height=max(260, 28 * len(keys) + 120))
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(color=INK))
    fig.update_xaxes(title_text="ETM %", showgrid=True, gridcolor=GRID, range=[0, max(vals + tols) * 1.3])
    fig.update_layout(margin=dict(l=200), bargap=0.4)
    return fig


def te_forest(raw: dict, title=None):
    """Error típico (%) por variable con su IC 90 %, frente a la tolerancia ISAK (estudio test-retest)."""
    keys = [k for k in VAR if k in raw and raw[k].get("pct") is not None]
    if not keys:
        return None
    def lims(r):
        if r["log"]:
            return r["cv_lo"], r["cv_hi"]
        m = r["media"] or 1
        return r["te_lo"] / m * 100, r["te_hi"] / m * 100
    names = [VAR[k].name for k in keys]
    vals = [raw[k]["pct"] for k in keys]
    lo_hi = [lims(raw[k]) for k in keys]
    tols = [raw[k]["tol"] for k in keys]
    over = [raw[k]["supera_tol"] for k in keys]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=tols, y=names, mode="markers", name="tolerancia ISAK",
                             marker=dict(symbol="line-ns", size=16, line=dict(color=MUTED, width=3)),
                             hovertemplate="tolerancia %{x:.1f} %<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=vals, y=names, mode="markers", name="error típico % (IC 90 %)",
        marker=dict(size=10, color=[STATUS["critical"] if o else BLUE for o in over], line=dict(color=SURFACE, width=2)),
        error_x=dict(type="data", symmetric=False, array=[h - v for v, (_, h) in zip(vals, lo_hi)],
                     arrayminus=[v - l_ for v, (l_, _) in zip(vals, lo_hi)], color=MUTED, thickness=1.5, width=0),
        customdata=[[raw[k]["n"], raw[k]["te"], VAR[k].unit, "CV (log)" if raw[k]["log"] else "TE / media"] for k in keys],
        hovertemplate="<b>%{y}</b><br>%{x:.2f} % (%{customdata[3]})<br>TE = %{customdata[1]:.3f} %{customdata[2]}"
                      "<br>n = %{customdata[0]}<extra></extra>"))
    _base_layout(fig, title, height=max(260, 26 * len(keys) + 120))
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(color=INK))
    hi = max([h for _, h in lo_hi] + tols)
    fig.update_xaxes(title_text="error típico (% del valor)", showgrid=True, gridcolor=GRID, range=[0, hi * 1.15],
                     rangemode="tozero")
    fig.update_layout(margin=dict(l=200, t=95 if title else 40), legend=dict(y=1.0, yanchor="bottom"))
    return fig


def bland_altman(Y, name="", unit="", title=None):
    """Diferencia (día 2 − día 1) frente a la media de ambos días, con sesgo y límites de acuerdo."""
    Y = [r for r in Y if r and len(r) >= 2 and all(isinstance(x, (int, float)) and not math.isnan(x) for x in r[:2])]
    if len(Y) < 3:
        return None
    m = [(a + b) / 2 for a, b, *_ in Y]
    d = [b - a for a, b, *_ in Y]
    md = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    fig = go.Figure()
    x0, x1 = min(m), max(m)
    pad = (x1 - x0) * 0.08 or 1
    for y, dash, lab in [(md, "solid", f"sesgo {fmt(md, 2, True)}"), (md + 1.96 * sd, "dot", f"+1,96 DE {fmt(md + 1.96 * sd, 2, True)}"),
                         (md - 1.96 * sd, "dot", f"−1,96 DE {fmt(md - 1.96 * sd, 2, True)}")]:
        fig.add_shape(type="line", x0=x0 - pad, x1=x1 + pad, y0=y, y1=y, line=dict(color=MUTED, width=1.5, dash=dash))
        fig.add_annotation(x=x1 + pad, y=y, text=lab, showarrow=False, xanchor="right", yanchor="bottom",
                           font=dict(size=11, color=MUTED))
    fig.add_shape(type="line", x0=x0 - pad, x1=x1 + pad, y0=0, y1=0, line=dict(color=GRID, width=1))
    fig.add_trace(go.Scatter(x=m, y=d, mode="markers", name=name,
                             marker=dict(size=9, color=BLUE, line=dict(color=SURFACE, width=2)),
                             hovertemplate=f"media %{{x:.2f}} {unit}<br>Δ %{{y:+.2f}} {unit}<extra></extra>"))
    _base_layout(fig, title or f"{name}: Bland-Altman", height=320)
    fig.update_xaxes(title_text=f"media de los dos días ({unit})", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(title_text=f"día 2 − día 1 ({unit})", showgrid=True, gridcolor=GRID)
    fig.update_layout(showlegend=False)
    return fig


def bmi_for_age_chart(points, sex, title=None, height=420):
    """IMC para la edad (OMS 2007, 5–19 años): líneas oficiales −3…+3 DE y las visitas.
    points: [(edad_años, imc, etiqueta, color)]. Sin extrapolar fuera de 61–228 meses."""
    from . import oms as O
    ages, sd = O.curves(sex)
    fig = go.Figure()
    styles = {0: (INK, 2.2, "solid"), 1: (MUTED, 1.3, "dash"), -1: (MUTED, 1.3, "dash"), 2: (STATUS["warn"], 1.5, "solid"),
              -2: (STATUS["warn"], 1.5, "solid"), 3: (STATUS["critical"], 1.5, "solid"), -3: (STATUS["critical"], 1.5, "solid")}
    for k in sorted(sd):
        col, w, dash = styles[k]
        lab = "mediana" if k == 0 else f"{k:+d} DE".replace("-", "−")
        fig.add_trace(go.Scatter(x=ages, y=sd[k], mode="lines", name=lab, line=dict(color=col, width=w, dash=dash),
                                 hoverinfo="skip", showlegend=False))
        fig.add_annotation(x=ages[-1], y=sd[k][-1], text=lab, showarrow=False, xanchor="left", xshift=4,
                           font=dict(size=11, color=col))
    pts = [p for p in points if p[1] is not None]
    if pts:
        fig.add_trace(go.Scatter(
            x=[p[0] for p in pts], y=[p[1] for p in pts], mode="lines+markers+text", name="visitas",
            line=dict(color=BLUE, width=1.5), text=[p[2] if i in (0, len(pts) - 1) else "" for i, p in enumerate(pts)],
            textposition=["top left" if i == 0 and len(pts) > 1 else "top center" for i in range(len(pts))],
            textfont=dict(size=11, color=INK),
            marker=dict(size=10, color=[p[3] or BLUE for p in pts], line=dict(color=SURFACE, width=2)),
            customdata=[[p[2], fmt(p[0], 1), fmt(p[1], 1)] for p in pts],
            hovertemplate="%{customdata[0]}<br>edad %{customdata[1]} años<br>IMC %{customdata[2]} kg·m⁻²<extra></extra>",
            showlegend=False))
    _base_layout(fig, title, height=height, legend=False)
    fig.update_xaxes(title_text="edad (años)", range=[5, 19.9], dtick=1, showgrid=True, gridcolor=GRID)
    fig.update_yaxes(title_text="IMC (kg·m⁻²)", showgrid=True, gridcolor=GRID)
    fig.update_layout(margin=dict(r=70))
    return fig


# =================================================================== exportación estática
def deportograma(series, escala="z", title=None, height=560):
    """Radar del evaluado frente a su grupo. series: [(etiqueta, puntos de normas.radar_points, color, actual)].
    Banda del grupo: ±1 DE (z) o P25–P75 (percentil); línea central: media (z = 0) o P50."""
    import plotly.graph_objects as go
    base = series[-1][1]
    if len(base) < 3:
        return None
    lo, hi, band, mid = ((-3, 3, (-1, 1), 0) if escala == "z" else (0, 100, (25, 75), 50))
    theta = [p["nombre"] + (" ⇄" if p["invertido"] else "") + "<br><span style='font-size:11px'>"
             + p["texto"] + "</span>" for p in base]
    th = theta + theta[:1]
    fig = go.Figure()
    # banda del grupo como anillo (contorno exterior y luego interior en sentido contrario)
    fig.add_trace(go.Scatterpolar(r=[band[1]] * len(th) + [band[0]] * len(th), theta=th + th[::-1], fill="toself",
                                  mode="lines", fillcolor=BAND, line=dict(width=0), hoverinfo="skip",
                                  name="grupo: ±1 DE" if escala == "z" else "grupo: P25–P75"))
    fig.add_trace(go.Scatterpolar(r=[mid] * len(th), theta=th, mode="lines", line=dict(color=MUTED, width=1.4, dash="dash"),
                                  hoverinfo="skip", name="media del grupo" if escala == "z" else "P50 del grupo"))
    for label, pts, color, actual in series:
        by = {p["key"]: p for p in pts}
        rr = [by[p["key"]]["r"] if p["key"] in by else None for p in base]
        sym = ["triangle-up" if p["key"] in by and by[p["key"]]["recortado"] else "circle" for p in base]
        fig.add_trace(go.Scatterpolar(
            r=rr + rr[:1], theta=th, mode="lines+markers", name=label, connectgaps=True,
            line=dict(color=color, width=2.6 if actual else 1.6, dash=None if actual else "dot"),
            marker=dict(size=9 if actual else 7, color=color, symbol=sym + sym[:1], line=dict(color=SURFACE, width=1.5)),
            customdata=[by[p["key"]]["texto"] if p["key"] in by else "" for p in base] + [""],
            hovertemplate="%{customdata}<extra>" + label + "</extra>"))
    _base_layout(fig, title, height)
    ticks = [-3, -2, -1, 0, 1, 2, 3] if escala == "z" else [0, 25, 50, 75, 100]
    fig.update_layout(
        polar=dict(bgcolor=SURFACE, hole=0,
                   radialaxis=dict(range=[lo, hi], tickvals=ticks, ticktext=[(f"{t:+d}" if t else "0").replace("-", "−") if escala == "z" else f"P{t}" for t in ticks],
                                   gridcolor=GRID, linecolor=GRID, tickfont=dict(size=10, color=FAINT), angle=90, tickangle=90),
                   angularaxis=dict(gridcolor=GRID, linecolor=GRID, tickfont=dict(size=11.5, color=INK), direction="clockwise", rotation=90)),
        margin=dict(l=120, r=120, t=80 if title else 50, b=95),
        legend=dict(orientation="h", yanchor="top", y=-0.1, x=0.5, xanchor="center"))
    return fig


def export_figure(fig, path, scale=3, width=None, height=None):
    """Exporta a PNG/SVG/PDF según la extensión. Requiere kaleido + Chrome
    (si falta, ejecuta una vez: `plotly_get_chrome`)."""
    fig.write_image(str(path), scale=scale, width=width or 1100, height=height or fig.layout.height or 600)


def export_many(figs: dict, folder, formats=("svg", "png", "pdf"), scale=3, width=1100):
    """Exporta varios gráficos en una sola sesión de Chrome (mucho más rápido que uno por uno)."""
    import plotly.io as pio
    from pathlib import Path
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    fl, paths, hs = [], [], []
    for name, fig in figs.items():
        for ext in formats:
            fl.append(fig)
            paths.append(folder / f"{name}.{ext}")
            hs.append(int(fig.layout.height or 600))
    pio.write_images(fl, paths, scale=scale, width=width, height=hs)
    return paths
