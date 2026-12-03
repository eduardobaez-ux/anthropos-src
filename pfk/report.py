"""Informes HTML autocontenidos (funcionan sin internet) y exportación a PDF con Chrome sin interfaz."""
from __future__ import annotations

import datetime as dt
import glob
import html
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from plotly.offline import get_plotlyjs

from . import __version__
from . import charts as C
from . import engine as E
from .model import Evaluation, Options
from .tracking import METRIC, METRICS, Tracking
from .variables import GROUPS, VAR, tol_of

esc = lambda t: html.escape(str(t if t is not None else ""))  # noqa: E731

CSS = """
:root{--ink:#0b0b0b;--muted:#52514e;--line:#e2e1dc;--sunk:#f3f2ee;--accent:#1c5cab;--good:#0a7f0a;--warn:#b4541f}
*{box-sizing:border-box} body{margin:0;background:#eceae5;color:var(--ink);font-family:'IBM Plex Sans','Segoe UI',Helvetica,Arial,sans-serif;font-size:13.5px;line-height:1.45}
.page{max-width:1100px;margin:24px auto;background:#fff;padding:34px 40px;border-radius:6px;box-shadow:0 2px 14px rgba(0,0,0,.08)}
header{display:flex;justify-content:space-between;gap:24px;border-bottom:3px solid var(--ink);padding-bottom:14px;margin-bottom:18px}
header h1{font-family:'Source Serif 4',Georgia,serif;font-size:27px;margin:0 0 2px} header .kicker{font-size:11.5px;letter-spacing:.09em;text-transform:uppercase;color:var(--muted)}
header .who{font-size:15px} header .meta{text-align:right;font-size:12.5px;color:var(--muted)} header .meta b{color:var(--ink)}
h2{font-family:'Source Serif 4',Georgia,serif;font-size:20px;margin:28px 0 6px;display:flex;gap:10px;align-items:baseline}
h2 .n{font-family:'IBM Plex Mono',Consolas,monospace;font-size:13px;color:var(--accent)} h3{font-size:14.5px;margin:16px 0 4px}
p.note{color:var(--muted);font-size:12.5px;margin:4px 0 10px;max-width:95ch}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:12.8px;margin:6px 0 12px}
th,td{padding:5px 8px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);font-weight:600;vertical-align:bottom}
td.n,th.n{text-align:right;font-family:'IBM Plex Mono',Consolas,monospace}
tr.grp td{background:var(--sunk);font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:600}
.chip{display:inline-block;border-radius:999px;padding:1px 9px;font-size:11.5px;font-weight:600}
.chip.real{background:#e3f1e3;color:var(--good)} .chip.err{background:var(--sunk);color:var(--muted)} .chip.warn{background:#fbeadf;color:var(--warn)}
.alerts{background:#fbeadf;color:#7a3410;border-radius:8px;padding:10px 14px;margin:10px 0;font-size:12.8px} .alerts ul{margin:4px 0 0 18px;padding:0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:8px 0 6px}
.kpi{border:1px solid var(--line);border-top:4px solid var(--c,var(--accent));border-radius:8px;padding:8px 11px}
.kpi span{font-size:10.5px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)} .kpi b{display:block;font-family:'IBM Plex Mono',monospace;font-size:21px}
.kpi i{font-style:normal;font-size:11.5px;color:var(--muted)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
table.pf{table-layout:fixed} table.pf td{white-space:normal;vertical-align:top} table.pf th:nth-child(1){width:43%}
table.pf th:nth-child(2){width:14%} table.pf th:nth-child(3){width:26%} table.pf td.n{white-space:nowrap} .fig{break-inside:avoid;margin:4px 0}
.notes{white-space:pre-wrap;border:1px solid var(--line);border-radius:8px;padding:10px 12px;min-height:60px}
.ruled div{border-bottom:1px solid #c9c7c0;height:30px}
footer{margin-top:28px;border-top:1px solid var(--line);padding-top:10px;font-size:11.5px;color:var(--muted)}
@page{size:A4;margin:12mm}
@media print{body{background:#fff;font-size:11.5px}.page{box-shadow:none;margin:0;padding:0;max-width:none}
 section{break-inside:auto} h2,h3{break-after:avoid} .pb{break-before:page} .grid2{grid-template-columns:1fr}
 .modebar-container{display:none!important} .keep{break-inside:avoid}}
"""


def _clas(ev):
    from . import clasificacion as CL
    try:
        return CL.resumen(ev)
    except Exception:  # noqa: BLE001
        return ev.activity

def _mark_svg():
    p = Path(__file__).resolve().parents[1] / "marca" / "logo.svg"
    if not p.exists():
        return ""
    svg = p.read_text(encoding="utf-8").replace('width="200" height="200"', 'width="18" height="18"')
    return f'<span style="display:inline-block;vertical-align:-4px;margin-right:7px">{svg}</span>'


_MARK = _mark_svg()

REFS = ("Fraccionamiento: Kerr (1988); Ross y Kerr (1991). Proporcionalidad: Ross y Wilson (1974); "
        "Ross y Marfell-Jones (1991). Somatotipo: Carter y Heath (1990). ETM: Perini et al. (2005). "
        "Planilla de Fraccionamiento Kineantropométrico (PFK): E. Báez San Martín (2008).")


def _fig(fig, h=None):
    if fig is None:
        return ""
    if h:
        fig.update_layout(height=h)
    return '<div class="fig">' + fig.to_html(full_html=False, include_plotlyjs=False, config=C.EXPORT_CONFIG) + "</div>"


def _page(title, body, brand=None):
    brand = brand or {}
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title>
<style>{CSS}</style><script>{get_plotlyjs()}</script></head><body><div class="page">{body}
<footer>{esc(brand.get('lab', ''))}{' · ' if brand.get('lab') else ''}{esc(brand.get('inst', ''))}<br>
{REFS}<br>Generado el {dt.date.today():%d-%m-%Y} con Anthropos v{__version__}.</footer></div></body></html>"""


def _header(kicker, title, ev: Evaluation, extra_meta="", brand=None):
    brand = brand or {}
    sex = {"M": "Masculino", "F": "Femenino"}.get(ev.sex, "—")
    age = f"{ev.age:.1f} años" if ev.age else "—"
    logo = f'<img src="{brand["logo"]}" style="max-height:56px;margin-bottom:6px">' if brand.get("logo") else ""
    return f"""<header><div>{logo}<div class="kicker">{_MARK}{esc(kicker)}</div><h1>{esc(title)}</h1>
<div class="who"><b>{esc(ev.name or 'Sin nombre')}</b> · {sex} · {age}{' · ' + esc(_clas(ev)) if _clas(ev) else ''}</div></div>
<div class="meta">{extra_meta}<br>Antropometrista: <b>{esc(ev.evaluator or '—')}</b>{' · ISAK ' + esc(ev.isak_level) if ev.isak_level else ''}
<br>{esc(brand.get('lab', ''))}</div></header>"""


def _alerts(evs):
    items = [f"<li><b>{esc(e.label)}</b>: {esc(w)}</li>" for e in evs for w in e.warnings]
    return f'<div class="alerts"><b>Control de calidad de los datos</b><ul>{"".join(items)}</ul></div>' if items else ""


# =================================================================== INFORME COMPARATIVO
PANELS = [
    ("Adiposidad", ["s6", "s8", "adip_kg", "adip_pct", "pct_yuhC", "iam"]),
    ("Masa muscular", ["musc_kg", "musc_pct", "imo", "bflex"]),
    ("Tamaño y salud", ["peso", "imc", "cin", "ict"]),
    ("Somatotipo", ["endo", "meso", "ecto"]),
]
SUMMARY = ["peso", "s6", "adip_kg", "adip_pct", "musc_kg", "musc_pct", "imo", "osea_kg", "resid_kg", "endo", "meso",
           "ecto"]


def change_table(T: Tracking, keys=SUMMARY):
    dates = list(T.values.index)
    head = "".join(f'<th class="n">{d:%d-%m-%Y}</th>' for d in dates)
    rows = []
    for k in keys:
        if k not in T.values or T.values[k].isna().all():
            continue
        M = METRIC[k]
        s = T.values[k]
        v = s.dropna()
        cells = "".join(f'<td class="n">{C.fmt(x, M.dec)}</td>' for x in s)
        mdc = T.mdc.get(k)
        mdc = None if mdc is None or math.isnan(mdc) else mdc
        if len(v) >= 2:
            d = v.iloc[-1] - v.iloc[0]
            dp = d / v.iloc[0] * 100 if v.iloc[0] else None
            real = mdc is not None and abs(d) > mdc
            arrow = "↑" if d > 0 else "↓"
            chip = (f'<span class="chip real">{arrow} cambio real</span>' if real
                    else '<span class="chip err">≈ dentro del error</span>') if mdc else ""
            tail = (f'<td class="n"><b>{C.fmt(d, M.dec, True)}</b></td><td class="n">{C.fmt(dp, 1, True)} %</td>'
                    + (f'<td class="n">±{C.fmt(mdc, M.dec)}</td><td>{chip}</td>' if T.cmd_on else ""))
        else:
            tail = "<td></td>" * (4 if T.cmd_on else 2)
        rows.append(f"<tr><td>{esc(M.label)}{' (' + esc(M.unit) + ')' if M.unit else ''}</td>{cells}{tail}</tr>")
    return (f'<table><thead><tr><th>Variable</th>{head}<th class="n">Δ total</th><th class="n">Δ %</th>'
            + ('<th class="n">CMD95</th><th>Interpretación</th>' if T.cmd_on else "")
            + f'</tr></thead><tbody>{"".join(rows)}</tbody></table>')


def soma_table(T: Tracking):
    rows, prev = [], None
    for vis, e in enumerate(T.evals, start=1):
        S = E.somatotype(e.V)
        if not S["ok"]:
            continue
        sdd = E.sdd(S, prev) if prev else None
        sad = E.sad(S, prev) if prev else None
        rows.append(f'<tr><td><b>{vis}</b> · {e.label}</td><td class="n">{C.fmt(S["endo"], 2)}</td><td class="n">{C.fmt(S["meso"], 2)}</td>'
                    f'<td class="n">{C.fmt(S["ecto"], 2)}</td><td>{esc(S["cls"])}</td>'
                    f'<td class="n">{C.fmt(sdd, 2)}</td><td class="n">{C.fmt(sad, 2)}</td>'
                    f'<td>{"<span class=\"chip real\">diferente</span>" if sad is not None and sad >= 1 else ""}</td></tr>')
        prev = S
    return ('<table><thead><tr><th>Visita · fecha</th><th class="n">Endo</th><th class="n">Meso</th><th class="n">Ecto</th>'
            '<th>Categoría</th><th class="n">SDD vs anterior</th><th class="n">SAD vs anterior</th><th></th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


def tem_source_table(T: Tracking):
    t = T.tem_raw
    rows = []
    for g in GROUPS:
        ks = [k for k, *_ in g["vars"] if k in t.index and T.raw[k].notna().any()]
        if not ks:
            continue
        rows.append(f'<tr class="grp"><td colspan="5">{esc(g["name"])}</td></tr>')
        for k in ks:
            r = t.loc[k]
            over = r["etm_pct"] > r["tolerancia"]
            rows.append(f'<tr><td>{esc(r["variable"])}</td><td class="n">{C.fmt(r["etm_pct"], 2)} %</td>'
                        f'<td class="n">≤ {C.fmt(r["tolerancia"], 1)} %</td><td>{esc(r["fuente"])}</td>'
                        f'<td>{"<span class=\"chip warn\">supera la tolerancia</span>" if over else ""}</td></tr>')
    return ('<table><thead><tr><th>Variable</th><th class="n">Error usado</th><th class="n">Tolerancia ISAK</th>'
            f'<th>Fuente</th><th></th></tr></thead><tbody>{"".join(rows)}</tbody></table>')


def mdc_source_table(T: Tracking):
    rows = []
    for m in METRICS:
        mdc = T.mdc.get(m.key)
        if mdc is None or math.isnan(mdc) or m.key not in T.values or T.values[m.key].notna().sum() < 1:
            continue
        rows.append(f'<tr><td>{esc(m.label)}{" (" + esc(m.unit) + ")" if m.unit else ""}</td>'
                    f'<td class="n">±{C.fmt(mdc, m.dec)}</td><td>{esc((T.mdc_src or {}).get(m.key, ""))}</td></tr>')
    if not rows:
        return ""
    return ('<h3>CMD95 de las variables derivadas</h3><table><thead><tr><th>Variable</th><th class="n">CMD95</th>'
            f'<th>Origen</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')


def body_map_section(T: Tracking, N=None, ref="prev") -> str:
    """Mapa corporal de pliegues y perímetros (figura + capa SVG) con su tabla equivalente.
    Valores, cambio y estado frente al CMD95 vienen de tracking.site_changes."""
    from . import bodymap as BM
    from .tracking import site_changes
    last = T.evals[-1]
    prot = last.protocol_obj()
    side = getattr(prot, "side", "derecho") or "derecho"
    keys = [k for k in BM.SITES if k in prot.vars]
    rows = site_changes(T, keys, ref=ref, side=side)
    if not rows:
        return ""
    probs = BM.validate(last.sex, side, [r["key"] for r in rows])
    bad = {r["key"] for r in rows if any(r["nombre"] + ":" in p for p in probs)}
    ref_txt = "la evaluación anterior" if ref == "prev" else "la primera evaluación"
    out = [(N.h2("Mapa corporal de pliegues y perímetros") if N else "<section>") +
           f'<p class="note">Valor de {ref_txt} → valor actual y cambio con signo, en el lado {side} del evaluado '
           '(pliegues: puntos; perímetros: arcos). ' +
           ("El estado frente al CMD95 se indica con símbolo y texto, además del color." if T.cmd_on else
            "CMD95 desactivado: solo valores y diferencias.") + "</p>"]
    if probs:
        out.append('<div class="alerts"><b>Marcas del mapa por revisar</b> (se omiten del dibujo, no de la tabla):<ul>'
                   + "".join(f"<li>{esc(p)}</li>" for p in probs) + "</ul></div>")
    for tipo, title in (("pliegue", "Pliegues cutáneos"), ("perimetro", "Perímetros")):
        rs = [r for r in rows if r["tipo"] == tipo]
        if not rs:
            continue
        draw = [r for r in rs if r["key"] not in bad]
        n_val = sum(BM.shows_value(r, T.cmd_on) for r in draw)
        if T.cmd_on and not n_val:
            title += ' <span style="font-weight:400;color:var(--muted);font-size:12.5px">· ningún sitio supera el CMD95</span>'
        out.append(f'<div class="keep"><h3>{title}</h3>'
                   + BM.svg_map(draw, last.sex, tipo, side, cmd_on=T.cmd_on, title=f"Mapa corporal · {title}")
                   + "</div>" + BM.table_html(rs, T.cmd_on))
    out.append(BM.legend_html(T.cmd_on) + "</section>")
    return "".join(out)


LEVEL_STYLE = {"ok": ("#0a7f0a", "✓"), "alerta": ("#b4541f", "!"), "riesgo": ("#c2410c", "▲"), "info": ("#1c5cab", "•"),
               "": ("#52514e", "")}


def profile_for(ev: Evaluation, prot=None):
    """Perfil del protocolo o, si el protocolo no lo fija, el que corresponde a la edad."""
    from . import perfiles as PF
    pid = getattr(prot, "perfil", "") if prot and ev.protocol else ""   # solo si la evaluación declara el protocolo
    return PF.PERFILES.get(pid) or PF.perfil_por_edad(ev.age)


def maturity_bar(mo: float, label="") -> str:
    """Barra horizontal del offset de madurez (−4 a +4 años) con las zonas pre, circa y post-PHV."""
    lo, hi, w = -4.0, 4.0, 640
    x = lambda v: 20 + (min(max(v, lo), hi) - lo) / (hi - lo) * (w - 40)  # noqa: E731
    zones = [(-4, -1, "#e8eef7", "pre-PHV"), (-1, 1, "#fbeadf", "circa-PHV"), (1, 4, "#e3f1e3", "post-PHV")]
    g = "".join(f'<rect x="{x(a):.1f}" y="18" width="{x(b) - x(a):.1f}" height="18" fill="{c}"/>'
                f'<text x="{(x(a) + x(b)) / 2:.1f}" y="31" text-anchor="middle" font-size="11" fill="#3d4a5a">{t}</text>'
                for a, b, c, t in zones)
    ticks = "".join(f'<text x="{x(v):.1f}" y="52" text-anchor="middle" font-size="10" fill="#52514e">'
                    f'{("0" if v == 0 else f"{v:+d}").replace("-", "−")}</text>' for v in range(-4, 5))
    m = (f'<path d="M{x(mo):.1f},16 l-6,-9 h12 z" fill="#15202e"/>'
         f'<text x="{x(mo):.1f}" y="6" text-anchor="middle" font-size="11" font-weight="700" fill="#15202e">'
         f'{C.fmt(mo, 2, True)} años</text>')
    return (f'<svg viewBox="0 0 {w} 58" style="width:100%;max-width:{w}px;overflow:visible" role="img" '
            f'aria-label="Offset de madurez {esc(label)}" font-family="IBM Plex Sans, Arial, sans-serif">{g}{ticks}{m}</svg>'
            '<p class="note">Años respecto del pico de velocidad de crecimiento en estatura (PHV): negativo = antes, '
            'positivo = después.</p>')


def growth_rows(evals) -> list[dict]:
    """IMC para la edad (OMS 2007) de cada evaluación: los mismos valores en la app, el informe y el PDF."""
    from . import oms as O
    out = []
    for e in evals:
        V = e.V
        r = {"ev": e, "fecha": e.date, "edad": e.age, "peso": V.get("peso"), "talla": V.get("talla"), "imc": None,
             "z": None, "percentil": None, "categoria": "", "nivel": "", "referencia": O.REF, "motivo": ""}
        if E.isf(V.get("peso")) and E.isf(V.get("talla")):
            r["imc"] = V["peso"] / (V["talla"] / 100) ** 2
        try:
            g = O.bmi_for_age(V.get("peso"), V.get("talla"), e.sex, e.age)
            r.update(z=g["z"], percentil=g["percentil"], categoria=g["categoria"], nivel=g["nivel"])
            if g["improbable"]:
                r["motivo"] = "|z| > 5: valor biológicamente improbable"
        except O.NoCalculable as ex:
            r["motivo"] = str(ex)
        out.append(r)
    return out


def growth_chart(evals, height=440):
    """Gráfico OMS de IMC para la edad con todas las visitas (None si ninguna está en 5–19 años)."""
    rows = growth_rows(evals)
    if not any(r["z"] is not None for r in rows) or evals[-1].sex not in ("M", "F"):
        return None
    cols = C.date_ramp(len(evals))
    pts = [(r["edad"], r["imc"], f'{r["fecha"]:%d-%m-%Y}' if r["fecha"] else "", c)
           for r, c in zip(rows, cols) if r["z"] is not None]
    return C.bmi_for_age_chart(pts, evals[-1].sex, height=height)


def growth_section(evals, N=None, fig=True) -> str:
    """Sección «Crecimiento»; fig=False omite el gráfico (la app lo dibuja aparte)."""
    rows = growth_rows(evals)
    if not any(r["z"] is not None for r in rows):
        return ""
    head = N.h2("Crecimiento: IMC para la edad (OMS 2007)") if N else "<section>"
    body = []
    for r in rows:
        col, sym = LEVEL_STYLE.get(r["nivel"], LEVEL_STYLE[""])
        cat = f'<b style="color:{col}">{sym}</b> {esc(r["categoria"])}' if r["categoria"] else esc(r["motivo"])
        if r["categoria"] and r["motivo"]:
            cat += f'<br><span class="chip warn">{esc(r["motivo"])}</span>'
        body.append(f'<tr><td>{r["fecha"]:%d-%m-%Y}</td><td class="n">{C.fmt(r["edad"], 2)}</td>'
                    f'<td class="n">{C.fmt(r["peso"], 1)}</td><td class="n">{C.fmt(r["talla"], 1)}</td>'
                    f'<td class="n">{C.fmt(r["imc"], 1)}</td><td class="n"><b>{C.fmt(r["z"], 2, True)}</b></td>'
                    f'<td class="n">{C.fmt(r["percentil"], 1)}</td><td style="white-space:normal">{cat}</td>'
                    f'<td style="white-space:normal;font-size:11.5px">{esc(r["referencia"])}</td></tr>')
    return (head + '<p class="note">Edad en el eje horizontal e IMC en el vertical; líneas oficiales de la OMS '
            '(mediana, ±1, ±2 y ±3 DE) para el sexo del evaluado, sin extrapolar fuera de 5–19 años. Puntaje z con el '
            'método LMS (restringido más allá de ±3 DE). Categoría OMS: > +2 obesidad, > +1 sobrepeso, < −2 delgadez, '
            '< −3 delgadez severa; la categoría MINSAL queda pendiente porque usa el estadio de Tanner.</p>'
            + (_fig(growth_chart(evals)) if fig else "")
            + '<table class="gr"><thead><tr><th>Fecha</th><th class="n">Edad (años)</th><th class="n">Peso (kg)</th>'
            '<th class="n">Talla (cm)</th><th class="n">IMC</th><th class="n">z</th><th class="n">Percentil</th>'
            f'<th>Categoría OMS</th><th>Referencia</th></tr></thead><tbody>{"".join(body)}</tbody></table></section>')


def profile_values(ev: Evaluation) -> dict:
    """Medidas finales más los datos del perfil que no son medidas (tallas de los padres)."""
    return dict(ev.V, talla_madre=ev.talla_madre, talla_padre=ev.talla_padre,
                origen_madre=ev.origen_madre, origen_padre=ev.origen_padre)


def profile_section(ev: Evaluation, prot=None, N=None, fig=True) -> str:
    """Sección «Perfil por edad»: indicadores del perfil con su interpretación, cita y validez."""
    from . import perfiles as PF
    pf = profile_for(ev, prot)
    if not pf:
        return ""
    rows = PF.evaluar(pf, profile_values(ev), ev.sex, ev.age)
    if not any(r["valor"] is not None for r in rows):
        return ""
    head = (N.h2(f"Perfil por edad: {esc(pf.nombre)}", pb=False) if N else f"<section><h3>{esc(pf.nombre)}</h3>")
    out = [head + f'<p class="note">{esc(pf.descripcion)}</p>']
    imc_z = next((r for r in rows if r["id"] == "imc_oms" and r["valor"] is not None), None)
    if imc_z and ev.sex in ("M", "F") and fig:
        bmi = ev.V["peso"] / (ev.V["talla"] / 100) ** 2
        out.append("<h3>IMC para la edad · OMS 2007 (5–19 años)</h3>"
                   + _fig(C.bmi_for_age_chart([(ev.age, bmi, ev.label, None)], ev.sex, height=360)))
    mo = next((r for r in rows if r["id"] in ("mo_moore", "mo_mirwald") and r["valor"] is not None), None)
    if mo:
        out.append(f"<h3>Maduración somática · {esc(mo['nombre'])}</h3>" + maturity_bar(mo["valor"], mo["nombre"]))
    body, grp = [], None
    for r in rows:
        if r["grupo"] != grp:
            grp = r["grupo"]
            body.append(f'<tr class="grp"><td colspan="4">{esc(grp)}</td></tr>')
        if r["valor"] is None:
            miss = ", ".join(PF.LABELS.get(k) or (VAR[k].name.lower() if k in VAR else k) for k in r["faltan"])
            why = r["motivo"] or (f"falta {miss}" if miss else "no se pudo calcular")
            body.append(f'<tr><td>{esc(r["nombre"])}</td><td class="n">–</td>'
                        f'<td colspan="2" style="color:var(--muted)">No calculado: {esc(why)}.</td></tr>')
            continue
        col, sym = LEVEL_STYLE.get(r["nivel"], LEVEL_STYLE[""])
        interp = f'<b style="color:{col}">{sym}</b> {esc(r["categoria"])}' if r["categoria"] else ""
        extra = "".join(f'<br><span class="chip warn">{esc(a)}</span>' for a in r["alertas"])
        note = f'<br><span style="color:var(--muted);font-size:11.5px">{esc(r["nota"])}</span>' if r["nota"] else ""
        body.append(f'<tr><td>{esc(r["nombre"])}{note}</td>'
                    f'<td class="n"><b>{C.fmt(r["valor"], r["dec"])}</b> {esc(r["unidad"])}</td>'
                    f'<td>{interp}{extra}</td><td style="font-size:11.5px">{esc(r["cita"])}</td></tr>')
    out.append('<table class="pf"><thead><tr><th>Indicador</th><th class="n">Valor</th><th>Interpretación</th>'
               f'<th>Referencia</th></tr></thead><tbody>{"".join(body)}</tbody></table>')
    out.append('<p class="note">Los puntos de corte orientan el tamizaje; no reemplazan la evaluación clínica. '
               'Si la edad está fuera del rango de validación de una ecuación, el valor se informa con una alerta.</p>'
               "</section>")
    return "".join(out)


def norm_section(cmp, N=None) -> str:
    """Comparación del evaluado con un grupo de referencia (z, percentil y lectura)."""
    from . import normas as NM
    if not cmp or not cmp["rows"]:
        return ""
    g = cmp["grupo"]
    est = {"ok": f"n = {cmp['n']}", "preliminar": f"n = {cmp['n']} · referencia preliminar (n < 20)",
           "insuficiente": f"n = {cmp['n']} · grupo pequeño: sin percentiles (n < 10)"}[cmp["estado"]]
    notes = []
    if cmp["excluido"]:
        notes.append("El evaluado pertenece al grupo y se excluyó del cálculo para no compararlo consigo mismo.")
    if cmp["no_corresponde"]:
        notes.append("Atención: el evaluado no corresponde al grupo (" + ", ".join(cmp["no_corresponde"]) + ").")
    rows = []
    for r in cmp["rows"]:
        d = r["dec"]
        ms = f'{C.fmt(r["media"], d)} ± {C.fmt(r["de"], d + 1)}' if r["de"] else C.fmt(r["media"], d)
        al = f'<br><span style="color:#b4541f;font-size:11px">{esc("; ".join(r["alertas"]))}</span>' \
            if any("asimétrica" in a for a in r["alertas"]) else ""
        rows.append(f'<tr><td>{esc(r["nombre"])}</td><td>{esc(r["unidad"])}</td><td class="n"><b>{C.fmt(r["valor"], d)}</b></td>'
                    f'<td class="n">{ms}</td><td class="n">{C.fmt(r["z"], 2, True) if r["z"] is not None else "–"}</td>'
                    f'<td class="n">{esc(r["pct_txt"] or "–")}</td>'
                    f'<td>{r["flecha"]} {esc(r["lectura"])}{al}</td></tr>')
    met = sorted({r["metodo"] for r in cmp["rows"] if r["metodo"]})
    radar = ""
    if cmp.get("radar"):
        rd = cmp["radar"]
        lab, plab = cmp.get("radar_labels") or ("", "")
        pts, omit = NM.radar_points(cmp["rows"], rd["escala"], rd.get("invertir"))
        series = [(lab or "evaluación actual", pts, C.BLUE_DARK, True)]
        if cmp.get("radar_prev"):
            series.insert(0, (plab or "evaluación anterior", NM.radar_points(cmp["radar_prev"]["rows"], rd["escala"],
                                                                         rd.get("invertir"))[0], C.RAMP[1], False))
        fig = C.deportograma(series, rd["escala"], height=600)
        if fig is not None:
            inv = [p["nombre"] for p in pts if p["invertido"]]
            radar = ("<h3>Deportograma</h3>" + _fig(fig, 600) + '<p class="note">'
                     + ("Ejes en puntaje z (−3 a +3); banda gris: ±1 DE del grupo; línea discontinua: media."
                        if rd["escala"] == "z" else "Ejes en percentil (0–100); banda gris: P25–P75 del grupo; línea discontinua: P50.")
                     + (f" Ejes invertidos (⇄, hacia afuera = menor valor): {esc(', '.join(inv))}." if inv else "")
                     + (" ▲ valor fuera de la escala, dibujado en el borde." if any(p["recortado"] for p in pts) else "")
                     + (f" Sin dato en esta escala: {esc(', '.join(omit))}." if omit else "") + "</p>")
    head = (N.h2 if N else (lambda t, pb=True: f"<section><h2>{t}</h2>"))(f"Comparación con grupo de referencia: {esc(g.get('nombre', ''))}")
    return (head + f'<p class="note">{esc(NM.describe_group(g))} · {est}</p>'
            + "".join(f'<p class="note">{esc(x)}</p>' for x in notes)
            + '<table><thead><tr><th>Variable</th><th></th><th class="n">Evaluado</th><th class="n">Grupo (media ± DE)</th>'
              '<th class="n">z</th><th class="n">Percentil</th><th>Lectura</th></tr></thead><tbody>' + "".join(rows)
            + "</tbody></table>"
            + '<p class="note">z = (valor − media del grupo) / DE. Percentil: '
            + "; ".join(NM.METODO[m] for m in met)
            + ". La lectura sitúa al evaluado respecto del grupo (▼▼ < P5, ▼ P5–P25, ● P25–P75, ▲ P75–P95, ▲▲ > P95); "
              "no es un juicio de valor: que un valor alto o bajo sea favorable depende de la variable y del deporte.</p>"
            + radar + "</section>")


class _Num:
    """Numeración correlativa de secciones (las ausentes no dejan huecos)."""
    def __init__(self):
        self.n = 0

    def h2(self, title, pb=True):
        self.n += 1
        return f'<section{" class=\"pb\"" if pb else ""}><h2><span class="n">{self.n}</span>{title}</h2>'


def comparative_report(*a, **k) -> str:
    with C.use_theme("light"):
        return _comparative_report(*a, **k)


def individual_report(*a, **k) -> str:
    with C.use_theme("light"):
        return _individual_report(*a, **k)


def _notes_block(N, notes, lines):
    if not notes and not lines:
        return ""
    ruled = '<div class="ruled">' + "".join("<div></div>" for _ in range(9)) + "</div>" if lines else ""
    body = f'<div class="notes">{esc(notes)}</div>' if notes else ""
    return N.h2("Comentarios", pb=False) + body + ruled + "</section>"


def _ref_table(refs):
    if not refs:
        return ""
    rows = "".join(f'<tr><td>{esc(r["name"])}</td><td class="n">{C.fmt(r["endo"], 1)}</td><td class="n">{C.fmt(r["meso"], 1)}</td>'
                   f'<td class="n">{C.fmt(r["ecto"], 1)}</td><td>{esc(r["cls"])}</td><td class="n">{C.fmt(r.get("SDD"), 2)}</td>'
                   f'<td class="n">{C.fmt(r.get("SAD"), 2)}</td>'
                   f'<td>{"<span class=\"chip warn\">diferente</span>" if r.get("SAD") is not None and r["SAD"] >= 1 else ""}</td></tr>'
                   for r in refs)
    return ('<h3>Comparación con somatotipos de referencia</h3><table><thead><tr><th>Referencia</th><th class="n">Endo</th>'
            '<th class="n">Meso</th><th class="n">Ecto</th><th>Categoría</th><th class="n">SDD vs evaluado</th>'
            f'<th class="n">SAD vs evaluado</th><th></th></tr></thead><tbody>{rows}</tbody></table>'
            '<p class="note">SDD ≥ 2 o SAD ≥ 1: somatotipos diferentes (Carter y Heath, 1990).</p>')


def _comparative_report(T: Tracking, opt: Options | None = None, notes="", brand=None, sections=None,
                        protocol_name="", refs=None, note_lines=False, map_ref="prev") -> str:
    """sections: lista de claves de protocols.SECTIONS_CMP; None = las que permiten los datos."""
    from . import protocols as PR
    opt = opt or Options()
    evs = T.evals
    last = evs[-1]
    measured = sorted({k for e in evs for k in e.measured})
    avail = PR.sections_for(measured, last.sex, "cmp")
    sections = [x for x in (sections or avail) if x in avail]
    dates = [e.date for e in evs]
    span_days = (dates[-1] - dates[0]).days
    cols = C.date_ramp(len(evs))
    meta = (f"<b>{len(evs)} evaluaciones</b><br>{dates[0]:%d-%m-%Y} → {dates[-1]:%d-%m-%Y} "
            f"({span_days // 30} meses)" + (f"<br>Protocolo: <b>{esc(protocol_name)}</b>" if protocol_name else ""))
    b = [_header("Informe de seguimiento cineantropométrico", "Informe comparativo", last, meta, brand)]
    b.append(_alerts(evs))
    N = _Num()

    kp = []
    for k, col in [("peso", "#52514e"), ("s6", "#eda100"), ("adip_kg", "#eda100"), ("pct_yuhC", "#eda100"),
                   ("musc_kg", "#e34948"), ("imo", "#e34948"), ("cin", "#52514e")]:
        v = T.values[k].dropna() if k in T.values else []
        if len(v) < 2 or len(kp) >= 5:
            continue
        M = METRIC[k]
        d = v.iloc[-1] - v.iloc[0]
        mdc = T.mdc.get(k)
        real = mdc is not None and not math.isnan(mdc) and abs(d) > mdc
        verdict = (" · " + ("cambio real" if real else "dentro del error")) if T.cmd_on else ""
        kp.append(f'<div class="kpi" style="--c:{col}"><span>{esc(M.label)}{" (" + M.unit + ")" if M.unit else ""}</span>'
                  f'<b>{C.fmt(v.iloc[-1], M.dec)}</b><i>Δ {C.fmt(d, M.dec, True)}{verdict}</i></div>')
    b.append(f'<div class="kpis">{"".join(kp)}</div>')

    if "resumen" in sections:
        note = ('Δ total: última menos primera evaluación. CMD95: cambio mínimo detectable al 95 % '
                '(1,96 · √2 · error de medida de cada variable). Un cambio mayor que el CMD95 se interpreta como real; '
                'uno menor no se distingue del error de medida.' if T.cmd_on else
                'Δ total: última menos primera evaluación. El evaluador desactivó el cambio mínimo detectable: '
                'las diferencias se muestran sin interpretar frente al error de medida.')
        b.append(N.h2("Resumen de cambios", pb=False) + f'<p class="note">{note}</p>'
                 + change_table(T, [m.key for m in METRICS]) + "</section>")

    if "crecimiento" in sections:
        b.append(growth_section(T.evals, N))

    if "mapa" in sections:
        b.append(body_map_section(T, N, map_ref))

    if "paneles" in sections:
        b.append(N.h2("Seguimiento por variable") +
                 '<p class="note">Cada panel tiene su propia escala.' +
                 (' La banda gris marca la 1.ª evaluación ± CMD95: un punto fuera de la banda se aleja de la línea '
                  'base más de lo que explica el error de medida.' if T.cmd_on else '') + '</p>')
        for name, ks in PANELS:
            ks = [k for k in ks if k in T.values and T.values[k].notna().sum() >= 2]
            if ks:
                b.append(f'<div class="keep"><h3>{esc(name)}</h3>'
                         + _fig(C.tracking_panels(T, ks, cols=2, panel_h=215)) + "</div>")
        b.append("</section>")

    if "kerr" in sections and T.values["adip_kg"].notna().sum() >= 1:
        b.append(N.h2("Composición corporal en 5 componentes (Kerr, 1988)") +
                 '<div class="grid2">' + _fig(C.composition_stack(T, title="kg")) +
                 _fig(C.composition_stack(T, pct=True, title="% del peso")) + "</div></section>")
    if "pliegues" in sections:
        b.append(N.h2("Pliegues cutáneos, sitio por sitio", pb="kerr" not in sections) +
                 '<p class="note">Barra gris: rango entre evaluaciones. A la derecha, Δ primera → última evaluación '
                 'y su CMD95 (o «real» si lo supera).</p>' + _fig(C.skinfold_dumbbell(T)) + "</section>")

    pts = []
    for vis, (e, c) in enumerate(zip(evs, cols), start=1):
        S = E.somatotype(e.V)
        if S["ok"]:
            pts.append(dict(S, label=e.label, color=c, num=vis))
    if "soma" in sections and pts:
        b.append(N.h2("Somatotipo de Heath-Carter") +
                 '<div class="grid2">' + _fig(C.somatochart(pts, title="Somatocarta", height=520,
                                                           refs=E.soma_refs(refs, pts[-1]))) +
                 _fig(C.somatochart(pts, title="Detalle de la trayectoria", zoom=True, height=520)) + "</div>"
                 '<p class="note">SDD: distancia en la somatocarta; SAD: distancia actitudinal. SAD ≥ 1 indica '
                 'somatotipos diferentes (Carter y Heath, 1990).</p>' + soma_table(T)
                 + _ref_table(E.soma_refs(refs, pts[-1])) + "</section>")

    series = [(e.label, c, E.phantom(e.V)["rows"]) for e, c in zip(evs, cols) if E.phantom(e.V)["ok"]]
    if "phantom" in sections and series:
        b.append(N.h2("Proporcionalidad Phantom") +
                 '<p class="note">z = (v · (170,18 / estatura)^d − P) / s. Franja sombreada: ±1 z.</p>'
                 + _fig(C.phantom_profile(series, groups=["pl", "pe", "di"])) + "</section>")

    if "etm" in sections and T.cmd_on:
        b.append(N.h2("Error de medida usado") +
                 '<p class="note">El error de cada variable se toma, en este orden: del <b>error típico</b> (Hopkins, '
                 '2000) del estudio test-retest del evaluador; de un ETM ingresado a mano; de las réplicas M1–M3 de '
                 'estas evaluaciones (DE intrasujeto agrupada); de un valor por defecto (medidas básicas) o de la '
                 f'tolerancia ISAK (nivel {"1" if opt.tol_level == "n1" else "2–4"}). Para las variables derivadas, '
                 'si el estudio test-retest las incluye se usa su error típico directo; si no, el error se propaga '
                 'por simulación de Monte Carlo.</p>'
                 + (f'<p class="note"><b>Estudio de fiabilidad:</b> {esc(T.rel_label)}</p>' if T.rel_label else '')
                 + tem_source_table(T) + mdc_source_table(T) + "</section>")
    b.append(_notes_block(N, notes, note_lines))
    return _page(f"Informe comparativo · {last.name}", "".join(b), brand)


# =================================================================== INFORME INDIVIDUAL
def _individual_report(ev: Evaluation, opt: Options | None = None, notes="", brand=None, prev: Evaluation | None = None,
                       sections=None, refs=None, note_lines=False, eq_all=False, norma=None):
    """sections: claves de protocols.SECTIONS_IND; None = las del protocolo de la evaluación."""
    from . import protocols as PR
    opt = opt or Options()
    prot = ev.protocol_obj()
    avail = PR.sections_for(ev.measured, ev.sex, "ind")
    sections = [x for x in (sections if sections is not None else prot.report_sections(ev.sex)) if x in avail]
    R = ev.compute(opt)
    K, S, Q, P = R["K"], R["S"], R["Q"], R["P"]
    meta = f"Evaluación: <b>{ev.label}</b>" + (f"<br>Protocolo: <b>{esc(prot.name)}</b>" if ev.protocol else "")
    b = [_header("Evaluación cineantropométrica", "Informe individual", ev, meta, brand), _alerts([ev])]
    N = _Num()
    I = {x["k"]: x for x in R["I"]}
    kp = []
    if E.isf(R["V"].get("peso")):
        kp.append(f'<div class="kpi" style="--c:#52514e"><span>Masa corporal (kg)</span><b>{C.fmt(R["V"]["peso"], 1)}</b></div>')
    for k, col in [("imc", "#52514e"), ("ict", "#52514e"), ("s6", "#eda100"), ("imo", "#e34948")]:
        if k in I:
            kp.append(f'<div class="kpi" style="--c:{col}"><span>{esc(I[k]["name"])}</span>'
                      f'<b>{C.fmt(I[k]["v"], 2 if k in ("imo", "ict") else 1)}</b><i>{esc(I[k]["unit"])}</i></div>')
    if E.isf(R["V"].get("cin")):
        kp.append(f'<div class="kpi" style="--c:#52514e"><span>Perímetro de cintura (cm)</span>'
                  f'<b>{C.fmt(R["V"]["cin"], 1)}</b></div>')
    if K["ok"] and "kerr" in sections:
        for c in K["comp"][:2]:
            kp.append(f'<div class="kpi" style="--c:{C.COMP_COLORS[c["k"]]}"><span>{c["name"]}</span>'
                      f'<b>{C.fmt(c["kg"], 1)} kg</b><i>{C.fmt(c["pctPeso"], 1)} % del peso</i></div>')
    if S["ok"] and "soma" in sections:
        kp.append(f'<div class="kpi" style="--c:#2a78d6"><span>Somatotipo</span>'
                  f'<b>{C.fmt(S["endo"], 1)}-{C.fmt(S["meso"], 1)}-{C.fmt(S["ecto"], 1)}</b><i>{esc(S["cls"])}</i></div>')
    b.append(f'<div class="kpis">{"".join(kp)}</div>')

    if "perfil" in sections:
        b.append(profile_section(ev, prot, N))

    if norma:
        b.append(norm_section(norma, N))

    if "kerr" in sections and K["ok"]:
        rows = "".join(f'<tr><td><span style="display:inline-block;width:10px;height:10px;border-radius:3px;'
                       f'background:{C.COMP_COLORS[c["k"]]};margin-right:7px"></span>{c["name"]}</td>'
                       f'<td class="n">{C.fmt(c["kg"], 2)}</td><td class="n">{C.fmt(c["pctPeso"], 1)}</td>'
                       f'<td class="n">{C.fmt(c["z"], 2)}</td><td class="n">{C.fmt(c["idx"], 2)}</td></tr>' for c in K["comp"])
        chip = '<span class="chip real">válida</span>' if K["valid"] else '<span class="chip warn">revisar</span>'
        b.append(N.h2("Fraccionamiento en 5 componentes (Kerr, 1988)", pb=False) +
                 '<div class="grid2">' + _fig(C.kerr_bars(K)) + _fig(C.kerr_donut(K)) + "</div>"
                 '<table><thead><tr><th>Componente</th><th class="n">kg</th><th class="n">% peso</th><th class="n">z</th>'
                 f'<th class="n">Índice (kg·m⁻²)</th></tr></thead><tbody>{rows}<tr><td><b>Masa estructurada</b></td>'
                 f'<td class="n"><b>{C.fmt(K["est"], 2)}</b></td><td colspan="3">Diferencia con el peso bruto: '
                 f'{C.fmt(K["dif"], 2, True)} kg ({C.fmt(K["difPct"], 2, True)} %) {chip}</td></tr></tbody></table></section>')

    if "indices" in sections and R["I"]:
        irows = "".join(f'<tr><td>{esc(x["name"])}</td><td class="n">{C.fmt(x["v"], 2)}</td><td>{esc(x["unit"])}</td></tr>'
                        for x in R["I"])
        b.append(N.h2("Índices", pb=False) + f"<table><tbody>{irows}</tbody></table></section>")

    Qc = [q for q in Q if q.get("pct") is not None or (eq_all and q["status"] == "na")]
    if "ecuaciones" in sections and any(q.get("pct") is not None for q in Qc):
        qrows = []
        for q in Qc:
            st = {"ok": '<span class="chip real">aplicable</span>', "warn": '<span class="chip warn">con alerta</span>',
                  "na": '<span class="chip err">no aplicable</span>'}[q["status"]]
            qrows.append(f'<tr><td>{esc(q["name"])}</td><td class="n">{C.fmt(q.get("pct"), 1)}</td><td>{st}</td>'
                         f'<td style="white-space:normal;color:#52514e;font-size:12px">{esc(" ".join(q["alerts"]))}</td></tr>')
        b.append(N.h2("Ecuaciones de % de grasa (análisis secundario)") + _fig(C.equations_dots(Q)) +
                 '<table><thead><tr><th>Ecuación</th><th class="n">% grasa</th><th>Estado</th><th>Alertas</th></tr></thead>'
                 f'<tbody>{"".join(qrows)}</tbody></table></section>')

    if "otros" in sections and (R["L"]["ok"] or R["F"]["ok"]):
        rows = []
        if R["L"]["ok"]:
            rows.append(f'<tr><td>Masa muscular esquelética (Lee et al., 2000)</td><td class="n">{C.fmt(R["L"]["smm"], 2)} kg</td>'
                        f'<td class="n">{C.fmt(R["L"]["pct"], 1)} %</td><td>{esc(" ".join(R["L"]["alerts"]))}</td></tr>')
        if R["F"]["ok"]:
            F = R["F"]
            for k, lab in [("grasa", "grasa"), ("musc", "muscular"), ("osea", "ósea"), ("resid", "residual")]:
                rows.append(f'<tr><td>4 componentes (De Rose y Guimarães) · masa {lab}</td>'
                            f'<td class="n">{C.fmt(F[k], 2)} kg</td><td class="n">{C.fmt(F[k] / R["V"]["peso"] * 100, 1)} %</td><td></td></tr>')
        b.append(N.h2("Otros modelos", pb=False) + f"<table><tbody>{''.join(rows)}</tbody></table></section>")

    if "soma" in sections and S["ok"]:
        pts = [dict(S, label=ev.label, color=C.BLUE_DARK, cls=S["cls"])]
        if prev is not None and E.somatotype(prev.V)["ok"]:
            pts.insert(0, dict(E.somatotype(prev.V), label=prev.label, color=C.RAMP[0]))
        rr = E.soma_refs(refs, S)
        b.append(N.h2("Somatotipo de Heath-Carter") +
                 f'<p><b>{C.fmt(S["endo"], 1)} – {C.fmt(S["meso"], 1)} – {C.fmt(S["ecto"], 1)}</b> · {esc(S["cls"])}</p>'
                 + _fig(C.somatochart(pts, height=520, refs=rr)) + _ref_table(rr) + "</section>")
    if "phantom" in sections and P["ok"] and P["rows"]:
        series = [(ev.label, C.BLUE_DARK, P["rows"])]
        if prev is not None and E.phantom(prev.V)["ok"]:
            series.insert(0, (prev.label, C.RAMP[0], E.phantom(prev.V)["rows"]))
        b.append(N.h2("Proporcionalidad Phantom") + _fig(C.phantom_profile(series)) + "</section>")

    if "medidas" in sections:
        rows = []
        for g in GROUPS:
            ks = [k for k, *_ in g["vars"] if any(x is not None for x in (ev.M.get(k) or []))]
            if not ks:
                continue
            rows.append(f'<tr class="grp"><td colspan="8">{esc(g["name"])}</td></tr>')
            for k in ks:
                m = (ev.M.get(k) or []) + [None] * 3
                r = R["R"][k]
                tol = tol_of(k, opt.tol_level)
                flag = ('<span class="chip warn">ETM alto</span>' if r["temPct"] is not None and r["temPct"] > tol else "")
                rows.append(f'<tr><td>{esc(VAR[k].name)}</td><td>{VAR[k].unit}</td>'
                            + "".join(f'<td class="n">{C.fmt(x, 1)}</td>' for x in m[:3])
                            + f'<td class="n"><b>{C.fmt(r["final"], 2)}</b></td><td class="n">{C.fmt(r["temPct"], 2)}</td>'
                              f'<td>{flag}</td></tr>')
        b.append(N.h2("Medidas y error técnico de medición") +
                 _fig(C.tem_bars(R["R"], opt.tol_level, title="ETM % por variable con réplica")) +
                 '<table><thead><tr><th>Variable</th><th></th><th class="n">M1</th><th class="n">M2</th><th class="n">M3</th>'
                 f'<th class="n">Final</th><th class="n">ETM %</th><th></th></tr></thead><tbody>{"".join(rows)}</tbody></table></section>')
    b.append(_notes_block(N, notes, note_lines))
    return _page(f"Informe · {ev.name} · {ev.label}", "".join(b), brand)


# =================================================================== PDF
def find_chrome():
    for c in [os.environ.get("PFK_CHROME"), shutil.which("google-chrome"), shutil.which("chromium"),
              shutil.which("chromium-browser"),
              *glob.glob(os.path.expanduser("~/.local/share/choreographer/deps/*/chrome")),
              *glob.glob(os.path.expanduser("~/AppData/Local/choreographer/deps/*/chrome.exe")),
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]:
        if c and Path(c).exists():
            return c
    return None


def html_to_pdf(html_text: str, pdf_path) -> Path:
    chrome = find_chrome()
    if not chrome:
        raise RuntimeError("No encuentro Chrome. Ejecuta una vez «plotly_get_chrome» o abre el HTML y usa Imprimir → PDF.")
    pdf_path = Path(pdf_path).resolve()
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "informe.html"
        src.write_text(html_text, encoding="utf-8")
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
                        "--virtual-time-budget=15000", f"--print-to-pdf={pdf_path}", src.as_uri()],
                       check=True, capture_output=True, timeout=180)
    return pdf_path


# =================================================================== CERTIFICADO DE FIABILIDAD
def reliability_report(*a, **k) -> str:
    with C.use_theme("light"):
        return _reliability_report(*a, **k)


def _reliability_report(evaluator: dict, study: dict, res: dict, brand=None, tol_level="n2"):
    """Informe del estudio test-retest de un evaluador: error típico (Hopkins) y CMD95 por variable."""
    from .reliability import GOOD_N
    from .tracking import METRIC as MT
    brand = brand or {}
    logo = f'<img src="{brand["logo"]}" style="max-height:56px;margin-bottom:6px">' if brand.get("logo") else ""
    n, k = res["n"], res["k"]
    head = (f'<header><div>{logo}<div class="kicker">{_MARK}Fiabilidad del evaluador</div>'
            f'<h1>Estudio test-retest</h1><div class="who"><b>{esc(evaluator.get("nombre", ""))}</b>'
            f'{" · ISAK " + esc(evaluator.get("nivel")) if evaluator.get("nivel") else ""}</div></div>'
            f'<div class="meta">Fecha del estudio: <b>{esc(study.get("fecha", "—"))}</b><br>'
            f'{n} sujetos · {k} días{" · " + esc(study.get("intervalo")) if study.get("intervalo") else ""}'
            f'<br>{esc(brand.get("lab", ""))}</div></header>')
    b = [head]
    if n < GOOD_N:
        b.append(f'<div class="alerts"><b>Estimación preliminar.</b> Con {n} sujetos el intervalo de confianza del error '
                 f'típico es amplio; se recomienda ampliar el estudio a 10–20 sujetos o más.</div>')
    if study.get("descripcion"):
        b.append(f'<p class="note">{esc(study["descripcion"])}</p>')
    N = _Num()
    b.append(N.h2("Método", pb=False) +
             '<p class="note">Cada sujeto se midió en días distintos; por día se usó el valor final de las réplicas. '
             'Error típico (TE): DE residual del ANOVA sujeto × día; con 2 días, TE = DE(día 2 − día 1)/√2 '
             '(Hopkins, 2000). A diferencia del ETM de ISAK, no incluye el cambio sistemático entre días, que se informa '
             'como sesgo. En pliegues y sumatorias el TE se expresa como coeficiente de variación (cálculo sobre '
             'logaritmos). IC 90 % del TE por χ²; IC 95 % del sesgo por t. CCI(3,1) de consistencia. '
             'CMD95 = 1,96 · √2 · TE: el cambio mínimo que, entre dos evaluaciones de este evaluador, supera el error '
             'de medida con 95 % de confianza.</p></section>')

    def rows_for(items, label_of, unit_of, dec_of, tol=True):
        out = []
        for key, r in items:
            unit, dec = unit_of(key), dec_of(key)
            pct_lo_hi = ((r["cv_lo"], r["cv_hi"]) if r["log"] else
                         (r["te_lo"] / r["media"] * 100, r["te_hi"] / r["media"] * 100) if r["media"] else (None, None))
            flags = []
            if tol and r.get("supera_tol"):
                flags.append('<span class="chip warn">supera la tolerancia</span>')
            if r["sesgo_relevante"]:
                flags.append('<span class="chip warn">sesgo entre días</span>')
            out.append(
                f'<tr><td>{esc(label_of(key))}</td><td class="n">{r["n"]}</td>'
                f'<td class="n">{C.fmt(r["media"], dec)}</td>'
                f'<td class="n">{C.fmt(r["te"], dec + 1)} {esc(unit)}</td>'
                f'<td class="n"><b>{C.fmt(r["pct"], 2)} %</b>{" ᴸ" if r["log"] else ""}<br>'
                f'<span style="color:var(--muted);font-size:11px">{C.fmt(pct_lo_hi[0], 2)}–{C.fmt(pct_lo_hi[1], 2)}</span></td>'
                + (f'<td class="n">≤ {C.fmt(r["tol"], 1)} %</td>' if tol else "")
                + f'<td class="n">{C.fmt(r["sesgo"], dec + 1, True)}<br><span style="color:var(--muted);font-size:11px">'
                f'{C.fmt(r["sesgo_lo"], dec + 1, True)} a {C.fmt(r["sesgo_hi"], dec + 1, True)}</span></td>'
                f'<td class="n">{C.fmt(r["icc"], 3)}</td>'
                f'<td class="n"><b>±{C.fmt(r["cmd"], dec + 1)}</b> {esc(unit)}<br><span style="color:var(--muted);'
                f'font-size:11px">±{C.fmt(r["cmd_pct"], 1)} %</span></td><td>{" ".join(flags)}</td></tr>')
        return out

    th = lambda tol: ('<table><thead><tr><th>Variable</th><th class="n">n</th><th class="n">Media</th>'  # noqa: E731
                      '<th class="n">TE</th><th class="n">TE % (IC 90 %)</th>'
                      + ('<th class="n">Tolerancia ISAK</th>' if tol else '')
                      + '<th class="n">Sesgo (IC 95 %)</th><th class="n">CCI</th><th class="n">CMD95</th><th></th>'
                      '</tr></thead><tbody>')
    raw = res["raw"]
    body = []
    for g in GROUPS:
        items = [(k_, raw[k_]) for k_, *_ in g["vars"] if k_ in raw]
        if items:
            body.append(f'<tr class="grp"><td colspan="10">{esc(g["name"])}</td></tr>')
            body += rows_for(items, lambda x: VAR[x].name, lambda x: VAR[x].unit, lambda x: 1 if VAR[x].unit == "kg" else 1)
    if body:
        b.append(N.h2("Error típico por variable medida", pb=False)
                 + '<p class="note">ᴸ: TE % como coeficiente de variación (logaritmos). El IC 90 % del TE % aparece bajo el valor.</p>'
                 + th(True) + "".join(body) + "</tbody></table>"
                 + _fig(C.te_forest(raw, title="Error típico (%) frente a la tolerancia ISAK")) + "</section>")
    der = [(m, r) for m, r in res["derived"].items()]
    if der:
        b.append(N.h2("Error típico de las variables derivadas") +
                 '<p class="note">Calculado directamente sobre cada resultado (no propagado). Estos CMD95 son los que '
                 'Anthropos usa en el seguimiento cuando la evaluación es de este evaluador.</p>'
                 + th(False) + "".join(rows_for(der, lambda x: MT[x].label, lambda x: MT[x].unit, lambda x: MT[x].dec, tol=False))
                 + "</tbody></table></section>")
    subs = [s for s in study.get("sujetos", []) if len(s.get("dias") or []) >= 2]
    figs = []
    for key in ("tri", "sub", "abd", "mus_p", "brel", "cin", "peso"):
        if key in raw:
            Y = [[(d or {}).get(key) for d in s["dias"][:2]] for s in subs]
            f = C.bland_altman([y for y in Y if None not in y], VAR[key].name, VAR[key].unit)
            if f:
                figs.append(_fig(f))
        if len(figs) == 4:
            break
    if figs:
        b.append(N.h2("Concordancia entre días (Bland-Altman)") + '<div class="grid2">' + "".join(figs) + "</div></section>")
    b.append('<p class="note">Referencias: Hopkins WG (2000). Measures of reliability in sports medicine and science. '
             'Sports Med 30(1):1-15. Perini TA et al. (2005). Rev Bras Med Esporte 11(1):81-85.</p>')
    return _page(f"Fiabilidad · {evaluator.get('nombre', '')}", "".join(b), brand)
