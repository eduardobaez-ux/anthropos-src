"""Genera la identidad visual de Anthropos en marca/.

  logo.svg, logo_horizontal.svg, icono.svg       vectores
  icono_{16..1024}.png, icono.ico, icono.icns    íconos de escritorio (Windows, Linux, macOS)
  fondos_escritorio/*.png                        fondos 3840×2160
  redes/*.png                                    banner y cuadrado para difusión

Uso:  .venv/bin/python tools/marca.py      (necesita Chrome sin interfaz: plotly_get_chrome)
"""
from __future__ import annotations

import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pfk.report import find_chrome  # noqa: E402

OUT = ROOT / "marca"
FONT = "Ubuntu, 'Ubuntu Sans', 'Segoe UI', Helvetica, Arial, sans-serif"
# Proporciones de un fraccionamiento típico (Kerr): muscular, ósea, residual, piel, adiposa
SEGMENTS = [("musc", 49), ("osea", 12), ("resid", 11), ("piel", 8), ("adip", 20)]

THEMES = {
    "01_azul_oscuro": dict(bg0="#16305e", bg1="#070f22", ink="#f4f6fb", accent="#ff7a66", muted="#9fb0cf", line="#ffffff"),
    "02_verde_petroleo": dict(bg0="#0f4a42", bg1="#04201c", ink="#f2f7f5", accent="#f2c14e", muted="#9cc4ba", line="#ffffff"),
    "03_grafito": dict(bg0="#2e3238", bg1="#121417", ink="#f3f3f1", accent="#5fd3b5", muted="#a9adb3", line="#ffffff"),
    "04_borgona": dict(bg0="#5a1a2b", bg1="#260811", ink="#fbf1f2", accent="#f3d9a4", muted="#d3a7b1", line="#ffffff"),
    "05_claro": dict(bg0="#f6f3ec", bg1="#e4ded2", ink="#13284f", accent="#e3533f", muted="#6d7480", line="#13284f"),
}


# ------------------------------------------------------------------ marca
def ring(cx, cy, r, w, ink, accent, gap_deg=9.0, accent_key="musc"):
    """Anillo de 5 segmentos (proporcionales a las 5 masas de Kerr), cortes rectos."""
    total = sum(v for _, v in SEGMENTS)
    a = -90.0
    out = []
    for k, v in SEGMENTS:
        span = 360.0 * v / total
        a0, a1 = math.radians(a + gap_deg / 2), math.radians(a + span - gap_deg / 2)
        x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        large = 1 if (span - gap_deg) > 180 else 0
        col = accent if k == accent_key else ink
        out.append(f'<path d="M{x0:.3f},{y0:.3f} A{r},{r} 0 {large} 1 {x1:.3f},{y1:.3f}" fill="none" '
                   f'stroke="{col}" stroke-width="{w}" stroke-linecap="butt"/>')
        a += span
    return "".join(out)


def mark(cx, cy, size, ink, accent):
    """Marca: anillo de 5 componentes + punto central (guiño a la familia Somatotipo)."""
    r = size * 0.36
    w = size * 0.105
    return ring(cx, cy, r, w, ink, accent) + f'<circle cx="{cx}" cy="{cy}" r="{size * 0.085:.2f}" fill="{accent}"/>'


def icon_svg(px=512):
    s = px
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 {s} {s}">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d3a70"/>
<stop offset="1" stop-color="#0a1630"/></linearGradient></defs>
<rect x="{s * .04}" y="{s * .04}" width="{s * .92}" height="{s * .92}" rx="{s * .2}" fill="url(#g)"/>
{mark(s / 2, s / 2, s * .78, "#f4f6fb", "#ff7a66")}</svg>'''


def logo_svg():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">
{mark(100, 100, 190, "#13284f", "#e3533f")}</svg>'''


def logo_h_svg(ink="#13284f", accent="#e3533f", sub="#6d7480"):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="200" viewBox="0 0 1040 200">
{mark(100, 100, 180, ink, accent)}
<text x="215" y="104" font-family="{FONT}" font-size="96" font-weight="400" fill="{ink}">Anthropos</text>
<text x="219" y="150" font-family="{FONT}" font-size="21" letter-spacing="4.4" fill="{sub}">CINEANTROPOMETRÍA · COMPOSICIÓN · PROPORCIONALIDAD</text>
</svg>'''


# ------------------------------------------------------------------ fondos
W, H = 3840, 2160
SUB = "CINEANTROPOMETRÍA · PROPORCIONALIDAD · COMPOSICIÓN CORPORAL · SEGUIMIENTO"
FOOT = "KERR (1988) · ROSS Y WILSON (1974) · CARTER Y HEATH (1990) · PFK, BÁEZ SAN MARTÍN (2008)"


def _bg(t, extra=""):
    dark = t["bg0"] != "#f6f3ec"
    vign = "rgba(0,0,0,.35)" if dark else "rgba(120,100,70,.10)"
    return f'''<defs><radialGradient id="bg" cx="50%" cy="42%" r="75%"><stop offset="0" stop-color="{t['bg0']}"/>
<stop offset="1" stop-color="{t['bg1']}"/></radialGradient>
<radialGradient id="vg" cx="50%" cy="50%" r="70%"><stop offset=".6" stop-color="rgba(0,0,0,0)"/>
<stop offset="1" stop-color="{vign}"/></radialGradient></defs>
<rect width="{W}" height="{H}" fill="url(#bg)"/>{extra}<rect width="{W}" height="{H}" fill="url(#vg)"/>'''


def _rings_motif(t):
    """Anillos concéntricos tenues y una retícula de puntajes z como textura de fondo."""
    op = .05 if t["bg0"] != "#f6f3ec" else .08
    g = [f'<g stroke="{t["line"]}" fill="none" opacity="{op}">']
    for i, r in enumerate([560, 820, 1080, 1340, 1600]):
        g.append(f'<circle cx="{W / 2}" cy="{H * .44}" r="{r}" stroke-width="{2 if i % 2 else 3}" '
                 f'stroke-dasharray="{"" if i % 2 == 0 else "6 14"}"/>')
    for x in range(0, W + 1, 160):
        g.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{H}" stroke-width="1" opacity=".5"/>')
    g.append("</g>")
    return "".join(g)


def wallpaper_logo(t):
    cx, cy = W / 2, H * .40
    body = (_rings_motif(t) + mark(cx, cy, 520, t["ink"], t["accent"]) +
            f'<text x="{cx}" y="{H * .62}" text-anchor="middle" font-family="{FONT}" font-size="150" fill="{t["ink"]}">'
            f'Anthropos</text>'
            f'<rect x="{cx - 70}" y="{H * .655}" width="140" height="5" rx="2.5" fill="{t["accent"]}"/>'
            f'<text x="{cx}" y="{H * .715}" text-anchor="middle" font-family="{FONT}" font-size="40" letter-spacing="10" '
            f'fill="{t["muted"]}">{SUB}</text>'
            f'<text x="{cx}" y="{H * .93}" text-anchor="middle" font-family="{FONT}" font-size="28" letter-spacing="7" '
            f'fill="{t["muted"]}" opacity=".75">{FOOT}</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{_bg(t, body)}</svg>'


def wallpaper_tracking(t):
    """Arte de datos: paneles pequeños de seguimiento con su banda de cambio mínimo detectable."""
    rnd = random.Random(1988)
    x0, y0, pw, ph, gx, gy, cols, rows = 1700, 300, 560, 310, 70, 130, 3, 4
    titles = ["Σ 6 PLIEGUES", "MASA ADIPOSA", "% ADIPOSO", "MASA MUSCULAR", "ÍNDICE MÚSCULO/ÓSEO", "MASA CORPORAL",
              "CINTURA", "ÍNDICE CINTURA/ESTATURA", "IMC", "ENDOMORFIA", "MESOMORFIA", "ECTOMORFIA"]
    g = []
    for i in range(rows * cols):
        c, r = i % cols, i // cols
        X, Y = x0 + c * (pw + gx), y0 + r * (ph + gy)
        n = 6
        base = .5
        vals = [base]
        for _ in range(n - 1):
            vals.append(min(.95, max(.05, vals[-1] + rnd.gauss(0, .11))))
        band = .16
        g.append(f'<rect x="{X}" y="{Y + ph * (1 - base - band)}" width="{pw}" height="{ph * 2 * band}" '
                 f'fill="{t["line"]}" opacity=".07"/>')
        g.append(f'<line x1="{X}" y1="{Y + ph * (1 - base)}" x2="{X + pw}" y2="{Y + ph * (1 - base)}" '
                 f'stroke="{t["line"]}" stroke-dasharray="6 10" opacity=".25" stroke-width="2"/>')
        g.append(f'<line x1="{X}" y1="{Y + ph}" x2="{X + pw}" y2="{Y + ph}" stroke="{t["line"]}" opacity=".18" stroke-width="2"/>')
        pts = [(X + 20 + j * (pw - 40) / (n - 1), Y + ph * (1 - v)) for j, v in enumerate(vals)]
        g.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="none" '
                 f'stroke="{t["ink"]}" stroke-width="5" opacity=".85" stroke-linejoin="round"/>')
        for j, (a, b) in enumerate(pts):
            real = j > 0 and abs(vals[j] - base) > band
            g.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{14 if real else 10}" '
                     f'fill="{t["accent"] if real else t["bg1"]}" stroke="{t["accent"] if real else t["ink"]}" stroke-width="4"/>')
        g.append(f'<text x="{X}" y="{Y - 26}" font-family="{FONT}" font-size="26" letter-spacing="5" fill="{t["muted"]}">{titles[i]}</text>')
    left = (mark(560, 820, 300, t["ink"], t["accent"]) +
            f'<text x="330" y="1180" font-family="{FONT}" font-size="140" font-weight="400" fill="{t["ink"]}">Anthropos</text>'
            f'<text x="334" y="1300" font-family="{FONT}" font-size="64" font-weight="300" fill="{t["muted"]}">Seguimiento</text>'
            f'<text x="336" y="1420" font-family="{FONT}" font-size="34" fill="{t["muted"]}">Cada variable en su escala.</text>'
            f'<text x="336" y="1472" font-family="{FONT}" font-size="34" fill="{t["muted"]}">Cada cambio frente a su error de medida.</text>'
            f'<circle cx="352" cy="1580" r="14" fill="{t["accent"]}"/><text x="384" y="1592" font-family="{FONT}" '
            f'font-size="30" fill="{t["muted"]}">cambio real (supera el CMD95)</text>'
            f'<rect x="338" y="1630" width="30" height="30" fill="{t["line"]}" opacity=".18"/><text x="384" y="1655" '
            f'font-family="{FONT}" font-size="30" fill="{t["muted"]}">banda del error de medida</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{_bg(t, "".join(g) + left)}</svg>'


def wallpaper_phantom(t):
    """Arte de datos: 240 perfiles de proporcionalidad Phantom sintéticos y uno destacado."""
    rnd = random.Random(1974)
    nv = 34
    X0, X1, Y0, Y1 = 1500, 3560, 260, 1900
    zx = lambda z: (X0 + X1) / 2 + z * (X1 - X0) / 8  # noqa: E731   ±4 z
    ys = [Y0 + i * (Y1 - Y0) / (nv - 1) for i in range(nv)]
    g = [f'<rect x="{zx(-1)}" y="{Y0 - 40}" width="{zx(1) - zx(-1)}" height="{Y1 - Y0 + 80}" fill="{t["line"]}" opacity=".06"/>']
    for z in range(-4, 5):
        g.append(f'<line x1="{zx(z)}" y1="{Y0 - 40}" x2="{zx(z)}" y2="{Y1 + 40}" stroke="{t["line"]}" '
                 f'opacity="{.3 if z == 0 else .1}" stroke-width="{3 if z == 0 else 2}"/>')
        g.append(f'<text x="{zx(z)}" y="{Y1 + 100}" text-anchor="middle" font-family="{FONT}" font-size="30" '
                 f'fill="{t["muted"]}">{"+" if z > 0 else ""}{z}</text>')
    shape = [rnd.gauss(0, .5) for _ in range(nv)]
    for k in range(240):
        lvl = rnd.gauss(0, .5)
        zs = [max(-3.9, min(3.9, shape[i] * .6 + lvl + rnd.gauss(0, .55))) for i in range(nv)]
        g.append(f'<polyline points="{" ".join(f"{zx(z):.1f},{y:.1f}" for z, y in zip(zs, ys))}" fill="none" '
                 f'stroke="{t["ink"]}" stroke-width="1.6" opacity=".07"/>')
    zs = [max(-3.5, min(3.5, shape[i] * .55 + .8 + rnd.gauss(0, .12))) for i in range(nv)]
    g.append(f'<polyline points="{" ".join(f"{zx(z):.1f},{y:.1f}" for z, y in zip(zs, ys))}" fill="none" '
             f'stroke="{t["accent"]}" stroke-width="6" stroke-linejoin="round"/>')
    for z, y in zip(zs, ys):
        g.append(f'<circle cx="{zx(z):.1f}" cy="{y:.1f}" r="11" fill="{t["accent"]}" stroke="{t["bg1"]}" stroke-width="4"/>')
    g.append(f'<text x="{(X0 + X1) / 2}" y="{Y1 + 170}" text-anchor="middle" font-family="{FONT}" font-size="30" '
             f'letter-spacing="7" fill="{t["muted"]}">PUNTAJE Z PHANTOM (ROSS Y WILSON, 1974)</text>')
    left = (mark(560, 820, 300, t["ink"], t["accent"]) +
            f'<text x="330" y="1180" font-family="{FONT}" font-size="140" font-weight="400" fill="{t["ink"]}">Anthropos</text>'
            f'<text x="334" y="1300" font-family="{FONT}" font-size="64" font-weight="300" fill="{t["muted"]}">Proporcionalidad</text>'
            f'<text x="336" y="1420" font-family="{FONT}" font-size="34" fill="{t["muted"]}">240 perfiles de proporcionalidad sintéticos</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{_bg(t, "".join(g) + left)}</svg>'


def social(t, w, h, kind):
    cx = w / 2
    s = min(w, h)
    if kind == "banner":
        body = (mark(w * .2, h / 2, h * .62, t["ink"], t["accent"]) +
                f'<text x="{w * .38}" y="{h * .46}" font-family="{FONT}" font-size="{h * .14}" fill="{t["ink"]}">'
                f'Anthropos</text>'
                f'<rect x="{w * .38 + 4}" y="{h * .52}" width="70" height="4" fill="{t["accent"]}"/>'
                f'<text x="{w * .38 + 4}" y="{h * .62}" font-family="{FONT}" font-size="{h * .035}" letter-spacing="3" '
                f'fill="{t["muted"]}">FRACCIONAMIENTO · SOMATOTIPO · PROPORCIONALIDAD</text>'
                f'<text x="{w * .38 + 4}" y="{h * .69}" font-family="{FONT}" font-size="{h * .035}" letter-spacing="3" '
                f'fill="{t["muted"]}">SEGUIMIENTO CON ERROR DE MEDIDA</text>')
    else:
        body = (mark(cx, h * .4, s * .42, t["ink"], t["accent"]) +
                f'<text x="{cx}" y="{h * .74}" text-anchor="middle" font-family="{FONT}" font-size="{s * .075}" fill="{t["ink"]}">'
                f'Anthropos</text>'
                f'<rect x="{cx - 35}" y="{h * .78}" width="70" height="4" fill="{t["accent"]}"/>'
                f'<text x="{cx}" y="{h * .84}" text-anchor="middle" font-family="{FONT}" font-size="{s * .024}" '
                f'letter-spacing="4" fill="{t["muted"]}">FRACCIONAMIENTO · SOMATOTIPO · PROPORCIONALIDAD</text>')
    bg = (f'<defs><radialGradient id="bg" cx="50%" cy="42%" r="80%"><stop offset="0" stop-color="{t["bg0"]}"/>'
          f'<stop offset="1" stop-color="{t["bg1"]}"/></radialGradient></defs><rect width="{w}" height="{h}" fill="url(#bg)"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{bg}{body}</svg>'


# ------------------------------------------------------------------ renderizado
def render(svg: str, path: Path, w: int, h: int, transparent=False):
    chrome = find_chrome()
    if not chrome:
        raise SystemExit("Falta Chrome sin interfaz: ejecuta .venv/bin/plotly_get_chrome -y")
    bg = "transparent" if transparent else "#000"
    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;background:{bg};'
            f'overflow:hidden}}svg{{display:block}}</style></head><body>{svg}</body></html>')
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "x.html"
        f.write_text(html, encoding="utf-8")
        args = [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                "--force-device-scale-factor=1", f"--window-size={max(w, 800) + 100},{max(h, 600) + 300}",
                f"--screenshot={path}"]
        if transparent:
            args.append("--default-background-color=00000000")
        subprocess.run(args + [f.as_uri()], check=True, capture_output=True, timeout=120)
    Image.open(path).crop((0, 0, w, h)).save(path)


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "fondos_escritorio").mkdir(exist_ok=True)
    (OUT / "redes").mkdir(exist_ok=True)
    (OUT / "icono.svg").write_text(icon_svg(), encoding="utf-8")
    (OUT / "logo.svg").write_text(logo_svg(), encoding="utf-8")
    (OUT / "logo_horizontal.svg").write_text(logo_h_svg(), encoding="utf-8")
    (OUT / "logo_horizontal_blanco.svg").write_text(logo_h_svg("#f4f6fb", "#ff7a66", "#9fb0cf"), encoding="utf-8")

    big = OUT / "icono_1024.png"
    render(icon_svg(1024), big, 1024, 1024, transparent=True)
    base = Image.open(big).convert("RGBA")
    for s in (16, 24, 32, 48, 64, 128, 256, 512):
        base.resize((s, s), Image.LANCZOS).save(OUT / f"icono_{s}.png")
    base.save(OUT / "icono.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    base.save(OUT / "icono.icns")
    render(logo_h_svg(), OUT / "logo_horizontal.png", 1040, 200, transparent=True)
    render(logo_h_svg("#f4f6fb", "#ff7a66", "#9fb0cf"), OUT / "logo_horizontal_blanco.png", 1040, 200, transparent=True)
    render(logo_svg(), OUT / "logo_512.png", 200, 200, transparent=True)
    Image.open(OUT / "logo_512.png")  # comprobación
    # logo en alta resolución
    render(f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 200 200">'
           f'{mark(100, 100, 190, "#13284f", "#e3533f")}</svg>', OUT / "logo_512.png", 1024, 1024, transparent=True)
    Image.open(OUT / "logo_512.png").resize((512, 512), Image.LANCZOS).save(OUT / "logo_512.png")

    for name, t in THEMES.items():
        render(wallpaper_logo(t), OUT / "fondos_escritorio" / f"{name}_logo.png", W, H)
        print("  ✔", name)
    render(wallpaper_tracking(THEMES["01_azul_oscuro"]), OUT / "fondos_escritorio" / "06_seguimiento_azul.png", W, H)
    render(wallpaper_tracking(THEMES["03_grafito"]), OUT / "fondos_escritorio" / "07_seguimiento_grafito.png", W, H)
    render(wallpaper_phantom(THEMES["01_azul_oscuro"]), OUT / "fondos_escritorio" / "08_phantom_azul.png", W, H)
    render(wallpaper_phantom(THEMES["02_verde_petroleo"]), OUT / "fondos_escritorio" / "09_phantom_verde.png", W, H)
    render(social(THEMES["01_azul_oscuro"], 1200, 630, "banner"), OUT / "redes" / "banner_1200x630.png", 1200, 630)
    render(social(THEMES["01_azul_oscuro"], 1080, 1080, "square"), OUT / "redes" / "cuadrado_1080x1080.png", 1080, 1080)
    render(social(THEMES["05_claro"], 1080, 1080, "square"), OUT / "redes" / "cuadrado_claro_1080x1080.png", 1080, 1080)
    print("Marca generada en", OUT)


if __name__ == "__main__":
    main()
