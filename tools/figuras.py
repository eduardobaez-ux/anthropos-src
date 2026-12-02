"""Recorta las cuatro figuras del mapa corporal (hombre/mujer × anterior/posterior) con fondo transparente.

Fuentes (1774 × 887, RGBA): «Lámina anatómica clínica de cuatro vistas.png» (piel: pliegues) y
«Cuatro vistas anatómicas de musculatura.png» (músculo: perímetros), en imagenes/. El fondo de las láminas
tiene ruido semitransparente; aquí se conserva solo la silueta (componente conexo mayor de cada vista,
con sus huecos rellenos), se limpia el color de los píxeles transparentes y se recorta con un margen.

Salida: pfk/assets/figuras/{piel,musculo}_{hombre,mujer}_{anterior,posterior}.png (altura 900 px, paleta de 256 colores
con alfa para que pesen poco en la versión web).

Uso:  .venv/bin/python tools/figuras.py
"""
from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SRCS = {"piel": ROOT / "imagenes" / "Lámina anatómica clínica de cuatro vistas.png",
        "musculo": ROOT / "imagenes" / "Cuatro vistas anatómicas de musculatura.png"}
OUT = ROOT / "pfk" / "assets" / "figuras"
NAMES = ["hombre_anterior", "hombre_posterior", "mujer_anterior", "mujer_posterior"]
HEIGHT = 900
PAD = 12


def largest_component(mask: np.ndarray) -> np.ndarray:
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32)
    best, best_n, cur = 0, 0, 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        cur += 1
        lab[y0, x0] = cur
        q, n = deque([(y0, x0)]), 0
        while q:
            y, x = q.popleft()
            n += 1
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur
                    q.append((yy, xx))
        if n > best_n:
            best, best_n = cur, n
    return lab == best


def fill_holes(mask: np.ndarray) -> np.ndarray:
    """Rellena lo que no está conectado con el borde (huecos dentro de la silueta)."""
    outside = largest_component(np.pad(~mask, 1, constant_values=True))[1:-1, 1:-1]
    return ~outside


def views(alpha: np.ndarray):
    """Columnas de cada vista: tramos de columnas con silueta opaca separados por huecos."""
    cols = (alpha > 200).sum(0) > 0
    spans, start = [], None
    for x, c in enumerate(cols):
        if c and start is None:
            start = x
        if not c and start is not None:
            spans.append((start, x))
            start = None
    if start is not None:
        spans.append((start, len(cols)))
    spans = [s for s in spans if s[1] - s[0] > 150]
    if len(spans) != 4:
        raise SystemExit(f"Se esperaban 4 vistas y hay {len(spans)}: {spans}")
    return spans


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    for style, src in SRCS.items():
        cut(style, np.array(Image.open(src).convert("RGBA")))


def cut(style, a):
    for name, (x0, x1) in zip(NAMES, views(a[..., 3])):
        name = f"{style}_{name}"
        x0, x1 = max(0, x0 - 20), min(a.shape[1], x1 + 20)
        v = a[:, x0:x1].copy()
        body = fill_holes(largest_component(v[..., 3] > 128))
        keep = np.array(Image.fromarray(body.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))) > 0
        v[..., 3] = np.where(keep, v[..., 3], 0)
        v[v[..., 3] < 8] = 0                       # sin color residual bajo el fondo transparente
        ys, xs = np.nonzero(v[..., 3])
        v = v[max(0, ys.min() - PAD):ys.max() + PAD + 1, max(0, xs.min() - PAD):xs.max() + PAD + 1]
        fig = Image.fromarray(v, "RGBA")
        fig = fig.resize((round(fig.width * HEIGHT / fig.height), HEIGHT), Image.LANCZOS)
        fig = fig.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        p = OUT / f"{name}.png"
        fig.save(p, optimize=True)
        print(f"  {p.relative_to(ROOT)}  {fig.width}×{fig.height}  {p.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
