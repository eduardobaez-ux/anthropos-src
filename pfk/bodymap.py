"""Mapa corporal de pliegues y perímetros: sitios, posiciones por vista, validación y dibujo SVG.

Las figuras (pfk/assets/figuras/*.png) no se editan: los pliegues se dibujan sobre la lámina de piel y
los perímetros sobre la lámina muscular. Las marcas son una capa SVG encima y sus posiciones viven en
pfk/assets/mapa_corporal.json, normalizadas (0–1) respecto de cada figura:

    {"piel":    {"hombre": {"anterior": {"derecho": {"bic": {"x": .2, "y": .3}}, "izquierdo": {…}}, …}, …},
     "musculo": {"hombre": {"anterior": {"derecho": {"brel": {"x1": .15, "x2": .25, "y": .3, "c": .012}}, …}, …}, …}}
     …}                                     («libre»: true = extremos dentro de la silueta, sin borde)
     "mujer": {…}}

«c» es la curvatura del arco (fracción de la altura; positiva = hacia abajo). Hay posiciones para el
lado derecho (ISAK) y para el izquierdo; el mapa usa las del lado que mide el protocolo y, con el lado
izquierdo, intercambia las vistas en la lámina para que las etiquetas queden junto a sus marcas.

Los valores, el cambio y su interpretación frente al CMD95 vienen de tracking.site_changes(): el
mapa, la tabla y el PDF usan exactamente las mismas filas.
"""
from __future__ import annotations

import base64
import html
import json
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
FIG_DIR = ASSETS / "figuras"
POS_FILE = ASSETS / "mapa_corporal.json"

# sitio → (tipo, vista, lado anatómico). Cabeza excluida a propósito.
SITES = {
    "tri": ("pliegue", "posterior", "lateral"), "sub": ("pliegue", "posterior", "lateral"),
    "bic": ("pliegue", "anterior", "lateral"), "cres": ("pliegue", "anterior", "lateral"),
    "supra": ("pliegue", "anterior", "lateral"), "abd": ("pliegue", "anterior", "lateral"),
    "mus_p": ("pliegue", "anterior", "lateral"), "pan_p": ("pliegue", "anterior", "lateral"),
    "cue": ("perimetro", "anterior", "centro"), "brel": ("perimetro", "anterior", "lateral"),
    "bflex": ("perimetro", "anterior", "lateral"), "ant": ("perimetro", "anterior", "lateral"),
    "mun": ("perimetro", "anterior", "lateral"), "tor": ("perimetro", "anterior", "centro"),
    "cin": ("perimetro", "anterior", "centro"), "cad": ("perimetro", "posterior", "centro"),
    "mmax": ("perimetro", "posterior", "lateral"), "mmed": ("perimetro", "anterior", "lateral"),
    "pan": ("perimetro", "posterior", "lateral"), "tob": ("perimetro", "anterior", "lateral"),
}
SKINFOLDS = [k for k, v in SITES.items() if v[0] == "pliegue"]
GIRTHS = [k for k, v in SITES.items() if v[0] == "perimetro"]
VIEWS = ("anterior", "posterior")
STYLE = {"pliegue": "piel", "perimetro": "musculo"}     # lámina de cada tipo de medida

# estado → (color, símbolo). El texto acompaña siempre al color.
STATE_STYLE = {
    "aumento": ("#c2410c", "▲"), "disminucion": ("#1c5cab", "▼"), "no_supera": ("#6b6a65", "="),
    "no_disponible": ("#6b6a65", "○"), None: ("#15202e", "•"),
}


def figure_set(sex: str) -> str:
    return "mujer" if sex == "F" else "hombre"


@lru_cache(maxsize=16)
def _figure(style: str, set_: str, view: str):
    from PIL import Image
    return Image.open(FIG_DIR / f"{style}_{set_}_{view}.png").convert("RGBA")


@lru_cache(maxsize=16)
def figure_data_uri(style: str, set_: str, view: str) -> str:
    return "data:image/png;base64," + base64.b64encode((FIG_DIR / f"{style}_{set_}_{view}.png").read_bytes()).decode()


def figure_aspect(style: str, set_: str, view: str) -> float:
    im = _figure(style, set_, view)
    return im.width / im.height


def load_positions(path: Path | None = None) -> dict:
    return json.loads((path or POS_FILE).read_text(encoding="utf-8"))


def marks_for(sex: str, side: str = "derecho", positions: dict | None = None) -> dict:
    """{vista: {clave: marca}} del lado que mide el protocolo («derecho» o «izquierdo»)."""
    side = "izquierdo" if side == "izquierdo" else "derecho"
    allpos = positions or load_positions()
    out = {v: {} for v in VIEWS}
    for k, (tipo, view, lado) in SITES.items():
        pos = (allpos.get(STYLE[tipo]) or {}).get(figure_set(sex)) or {}
        m = ((pos.get(view) or {}).get(side) or {}).get(k)
        if m:
            out[view][k] = dict(m)
    return out


# ------------------------------------------------------------------ validación
def _alpha_at(im, x, y):
    px, py = min(im.width - 1, max(0, round(x * im.width))), min(im.height - 1, max(0, round(y * im.height)))
    return im.getpixel((px, py))[3]


def _midline(im, y):
    """Línea media del cuerpo a la altura y: centro del tramo opaco que contiene el centro de la imagen."""
    row = [im.getpixel((i, min(im.height - 1, round(y * im.height))))[3] > 128 for i in range(im.width)]
    c = im.width // 2
    if not row[c]:
        return 0.5
    a = b = c
    while a > 0 and row[a - 1]:
        a -= 1
    while b < im.width - 1 and row[b + 1]:
        b += 1
    return (a + b) / 2 / im.width


def validate(sex: str, side: str = "derecho", keys=None, positions: dict | None = None) -> list[str]:
    """Problemas de ubicación o lateralidad de las marcas (lista vacía = todo bien).

    - cada sitio pedido tiene marca en la vista que le corresponde;
    - el punto (o el centro del arco) cae sobre la silueta;
    - los extremos del arco quedan en el borde de la silueta (≤ 3 % del ancho hacia fuera o dentro);
    - lateralidad: el lado derecho del evaluado está a la izquierda de la imagen en la vista anterior y
      a la derecha en la posterior (al revés si el protocolo mide el lado izquierdo); los perímetros
      del tronco y cuello quedan centrados en la línea media.
    """
    from .variables import VAR
    set_ = figure_set(sex)
    marks = marks_for(sex, side, positions)
    probs = []
    for k in keys or list(SITES):
        if k not in SITES:
            continue
        tipo, view, lado = SITES[k]
        m = marks[view].get(k)
        name = VAR[k].name
        if not m:
            probs.append(f"{name}: falta su marca en la vista {view} ({STYLE[tipo]}, {set_}).")
            continue
        im = _figure(STYLE[tipo], set_, view)
        y = m["y"]
        cx = m["x"] if "x" in m else (m["x1"] + m["x2"]) / 2
        cy = y + (m.get("c", 0) / 2 if "x1" in m else 0)
        if tipo == "perimetro" and "x1" not in m:
            probs.append(f"{name}: un perímetro se marca con un arco (x1, x2), no con un punto.")
            continue
        if tipo == "pliegue" and "x" not in m:
            probs.append(f"{name}: un pliegue se marca con un punto (x, y).")
            continue
        if _alpha_at(im, cx, cy) < 128:
            probs.append(f"{name}: la marca queda fuera de la silueta ({view}).")
        if tipo == "perimetro" and m.get("libre"):
            if not all(_alpha_at(im, xe, y) > 128 for xe in (m["x1"], m["x2"])):
                probs.append(f"{name}: un extremo del arco queda fuera de la silueta ({view}).")
        elif tipo == "perimetro":
            # justo fuera de cada extremo, transparente; justo dentro, opaco (±0,8 % del ancho)
            for xe, out_ in ((m["x1"], -1), (m["x2"], 1)):
                if _alpha_at(im, xe + out_ * 0.008, y) > 128 or _alpha_at(im, xe - out_ * 0.008, y) < 128:
                    probs.append(f"{name}: un extremo del arco no está en el borde de la silueta ({view}).")
                    break
        mid = _midline(im, y)
        if lado == "centro":
            if abs(cx - mid) > 0.04:
                probs.append(f"{name}: un perímetro del tronco debe quedar centrado en la línea media ({view}).")
        else:
            right_is_left = (view == "anterior") == (side != "izquierdo")
            ok = cx < mid if right_is_left else cx > mid
            if not ok:
                probs.append(f"{name}: lateralidad incorrecta; el protocolo mide el lado {side} ({view}).")
    return probs


# ------------------------------------------------------------------ dibujo
W, H = 1000, 520
FIG_H = 490
TOP = 15
COL = 250                  # ancho de cada columna de etiquetas
SLOT = (W - 2 * COL) / 2   # ancho de cada figura
LINE = 14.5
BLOCK = 3 * LINE + 6


def _esc(t):
    return html.escape(str(t if t is not None else ""))


def fmt(v, d=1, sign=False):
    if v is None:
        return "–"
    if round(v, d) == 0:
        v, sign = 0.0, False          # «0,0», nunca «+0,0» ni «−0,0»
    s = f"{v:+.{d}f}" if sign else f"{v:.{d}f}"
    return s.replace(".", ",").replace("-", "−")


def _spread(items, lo, hi):
    """Reparte etiquetas en vertical sin solaparse, lo más cerca posible de su marca."""
    items.sort(key=lambda t: t[0])
    ys, prev = [], lo - BLOCK
    for want, _ in items:
        y = max(want - BLOCK / 2, prev + BLOCK)
        ys.append(y)
        prev = y
    over = (ys[-1] + BLOCK) - hi if ys else 0
    if over > 0:
        ys = [y - over for y in ys]
        for i in range(len(ys) - 2, -1, -1):
            ys[i] = min(ys[i], ys[i + 1] - BLOCK)
        if ys and ys[0] < lo:            # no cabe: se comprime el espaciado
            step = (hi - lo - BLOCK) / max(1, len(ys) - 1)
            ys = [lo + i * step for i in range(len(ys))]
    return [(y, it) for y, (_, it) in zip(ys, items)]


def svg_map(rows: list[dict], sex: str, kind: str, side: str = "derecho", positions: dict | None = None,
            cmd_on: bool = True, title: str = "") -> str:
    """HTML (figuras + capa SVG) del mapa. rows: filas de tracking.site_changes de un tipo («pliegue»
    o «perimetro»). Vista anterior a la izquierda y posterior a la derecha (al revés para el lado
    izquierdo), etiquetas en la columna más cercana."""
    set_ = figure_set(sex)
    marks = marks_for(sex, side, positions)
    order = ["anterior", "posterior"] if side != "izquierdo" else ["posterior", "anterior"]
    slots = {}
    imgs = []
    style = STYLE[kind]
    for i, view in enumerate(order):
        asp = figure_aspect(style, set_, view)
        fw = FIG_H * asp
        x0 = COL + i * SLOT + (SLOT - fw) / 2
        slots[view] = (x0, TOP, fw, FIG_H, i)
        imgs.append(f'<img src="{figure_data_uri(style, set_, view)}" alt="Vista {view}" style="position:absolute;'
                    f'left:{x0 / W * 100:.3f}%;top:{TOP / H * 100:.3f}%;width:{fw / W * 100:.3f}%;'
                    f'height:{FIG_H / H * 100:.3f}%">')
    shapes, labels = [], {0: [], 1: []}
    for r in rows:
        k = r["key"]
        tipo, view, _ = SITES[k]
        m = marks[view].get(k)
        if not m:
            continue
        x0, y0, fw, fh, col = slots[view]
        quiet = not shows_value(r, cmd_on)     # sin cambio real: marca gris, sin etiqueta (detalle en la tabla)
        color, sym = ("#a3a29c", "") if quiet else STATE_STYLE[r["estado"] if cmd_on else None]
        px = lambda x: x0 + x * fw  # noqa: E731
        py = lambda y: y0 + y * fh  # noqa: E731
        if "x" in m:
            ax, ay = px(m["x"]), py(m["y"])
            shapes.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{4.5 if quiet else 6.5}" fill="{color}" stroke="#fff" '
                          f'stroke-width="{1.6 if quiet else 2.2}"/>')
        else:
            x1, x2, y, c = px(m["x1"]), px(m["x2"]), py(m["y"]), m.get("c", 0.012) * fh
            d = f"M{x1:.1f},{y:.1f} Q{(x1 + x2) / 2:.1f},{y + 2 * c:.1f} {x2:.1f},{y:.1f}"
            shapes.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{4.5 if quiet else 6.5}" stroke-linecap="round"/>'
                          f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{2.2 if quiet else 3.6}" stroke-linecap="round"'
                          f'{" stroke-dasharray=&quot;5 4&quot;" if r["estado"] == "no_disponible" and cmd_on else ""}/>')
            ax, ay = (x1 if col == 0 else x2), y
        if not quiet:
            labels[col].append((ay, dict(r, ax=ax, ay=ay, color=color, sym=sym)))
    for col, items in labels.items():
        if not items:
            continue
        for y, r in _spread(items, 4, H - 4):
            right = col == 1
            # etiquetas pegadas a la figura: la línea guía termina justo en el texto
            tx = W - COL + 18 if right else COL - 18
            anchor = "start" if right else "end"
            lx = W - COL + 12 if right else COL - 12
            ly = y + LINE - 4
            shapes.append(f'<polyline points="{r["ax"]:.1f},{r["ay"]:.1f} {lx + (-10 if right else 10):.1f},{ly:.1f} {lx:.1f},{ly:.1f}"'
                          f' fill="none" stroke="#8a8984" stroke-width="1"/>')
            u, dec = r["unidad"], r["dec"]
            l2 = f'{fmt(r["anterior"], dec)} → {fmt(r["actual"], dec)} {u}'
            l3 = f'{fmt(r["delta"], dec, True)} {u}' + (f' · {r["corto"]}' if cmd_on else "")
            sym = f'<tspan fill="{r["color"]}" font-weight="700">{r["sym"]} </tspan>' if cmd_on else ""
            shapes.append(
                f'<text x="{tx}" y="{y + LINE:.1f}" text-anchor="{anchor}" font-size="13" fill="#15202e">'
                f'<tspan font-weight="700">{_esc(r["nombre"])}</tspan>'
                f'<tspan x="{tx}" dy="{LINE}" font-size="12" fill="#3d4a5a">{_esc(l2)}</tspan>'
                f'<tspan x="{tx}" dy="{LINE}" font-size="12">{sym}'
                f'<tspan font-weight="700">{_esc(l3)}</tspan></tspan></text>')
    svg = (f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{_esc(title)}" '
           f'style="position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible" '
           f'font-family="IBM Plex Sans, Segoe UI, Helvetica, Arial, sans-serif">{"".join(shapes)}</svg>')
    return (f'<div class="bmap" style="position:relative;width:100%;height:0;padding-bottom:{H / W * 100:.3f}%;'
            f'background:#fff;border-radius:10px">'
            f'{"".join(imgs)}{svg}</div>')


def shows_value(r: dict, cmd_on: bool) -> bool:
    """¿Lleva valor en el mapa? Con CMD95: solo los cambios que lo superan. Sin CMD95: todos."""
    return (not cmd_on) or r["estado"] in ("aumento", "disminucion")


def legend_html(cmd_on: bool) -> str:
    if not cmd_on:
        return ('<p class="note">CMD95 desactivado por el profesional: se muestran los valores y su diferencia, '
                'sin interpretarlos frente al error de medida.</p>')
    items = [("aumento", "Aumento que supera el CMD95"), ("disminucion", "Disminución que supera el CMD95"),
             ("no_supera", "No supera el CMD95"), ("no_disponible", "CMD95 no disponible")]
    return ('<p class="note" style="display:flex;gap:16px;flex-wrap:wrap">' + "".join(
        f'<span><b style="color:{STATE_STYLE[s][0]}">{STATE_STYLE[s][1]}</b> {t}</span>' for s, t in items)
        + '<span><b style="color:#a3a29c">●</b> En el mapa, en gris y sin valor: no supera el CMD95 o no hay CMD95 '
          '(detalle en la tabla)</span></p>')


def table_html(rows: list[dict], cmd_on: bool) -> str:
    if not rows:
        return ""
    d0, d1 = rows[0]["fecha_anterior"], rows[0]["fecha_actual"]
    same = all(r["fecha_anterior"] == d0 and r["fecha_actual"] == d1 for r in rows)
    h0 = f"Anterior<br><small>{d0:%d-%m-%Y}</small>" if same and d0 else "Anterior"
    h1 = f"Actual<br><small>{d1:%d-%m-%Y}</small>" if same and d1 else "Actual"
    body = []
    for r in rows:
        color, sym = STATE_STYLE[r["estado"] if cmd_on else None]
        tail = (f'<td class="n">{"±" + fmt(r["cmd95"], r["dec"]) + " " + r["unidad"] if r["cmd95"] is not None else "–"}</td>'
                f'<td><b style="color:{color}">{sym}</b> {_esc(r["texto"])}</td>') if cmd_on else ""
        body.append(f'<tr><td>{_esc(r["nombre"])}</td><td>{_esc(r["vista"])}</td>'
                    f'<td class="n">{fmt(r["anterior"], r["dec"])}</td><td class="n">{fmt(r["actual"], r["dec"])}</td>'
                    f'<td class="n"><b>{fmt(r["delta"], r["dec"], True)} {_esc(r["unidad"])}</b></td>{tail}</tr>')
    head = (f'<tr><th>Sitio</th><th>Vista · lado</th><th class="n">{h0}</th><th class="n">{h1}</th><th class="n">Cambio</th>'
            + ('<th class="n">CMD95</th><th>Interpretación</th>' if cmd_on else "") + "</tr>")
    return f'<table class="bmap-t"><thead>{head}</thead><tbody>{"".join(body)}</tbody></table>'
