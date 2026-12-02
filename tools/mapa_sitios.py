"""Genera o revisa pfk/assets/mapa_corporal.json (posiciones normalizadas de las marcas por vista).

Los pliegues son puntos (x, y) sobre la lámina de piel; los perímetros, arcos sobre la lámina muscular. Para los perímetros basta indicar el centro del segmento (x, y): el
arco se ajusta solo a los bordes de la silueta a esa altura (x1, x2). Después, el JSON se puede
editar a mano sin tocar las imágenes; con «--revisar» solo se valida y se dibuja una lámina de control.

Uso:  .venv/bin/python tools/mapa_sitios.py            (escribe el JSON desde CENTROS y valida)
      .venv/bin/python tools/mapa_sitios.py --revisar  (valida el JSON actual y genera la lámina de control)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pfk import bodymap as B  # noqa: E402

# Lado DERECHO del evaluado (ISAK). Vista anterior: el lado derecho queda a la izquierda de la imagen.
# Pliegues sobre la lámina de piel; perímetros sobre la lámina muscular.
CENTROS = {
    "piel": {
        "hombre": {
            "anterior": {"bic": (.266, .312), "cres": (.345, .428), "supra": (.385, .422), "abd": (.452, .385),
                         "mus_p": (.398, .588), "pan_p": (.427, .775)},
            "posterior": {"tri": (.736, .312), "sub": (.625, .305)},
        },
        "mujer": {
            "anterior": {"bic": (.290, .312), "cres": (.352, .428), "supra": (.390, .422), "abd": (.458, .395),
                         "mus_p": (.405, .594), "pan_p": (.437, .770)},
            "posterior": {"tri": (.711, .312), "sub": (.620, .335)},
        },
    },
    "musculo": {
        "hombre": {
            "anterior": {"cue": (.503, .135), "tor": (.300, .700, .262), "cin": (.502, .370),
                         "bflex": (.194, .290, .285), "brel": (.229, .322), "ant": (.178, .390),
                         "mun": (.100, .470), "mmed": (.370, .620), "tob": (.325, .900)},
            "posterior": {"cad": (.500, .500), "mmax": (.626, .560), "pan": (.670, .760)},
        },
        "mujer": {
            "anterior": {"cue": (.502, .145), "tor": (.330, .672, .255), "cin": (.503, .360),
                         "bflex": (.230, .322, .287), "brel": (.262, .322), "ant": (.203, .390),
                         "mun": (.110, .480), "mmed": (.380, .620), "tob": (.355, .900)},
            "posterior": {"cad": (.500, .500), "mmax": (.620, .565), "pan": (.630, .770)},
        },
    },
}
# (x1, x2, y): arco libre dentro de la silueta (el tórax: los brazos tocan el tronco a esa altura)
CURVA = {"cue": .008, "tor": .018, "cin": .016, "cad": .018}   # resto: .010


def snap(im, x, y, inset=0.006):
    """Bordes de la silueta a la altura y, partiendo de x (que debe estar dentro)."""
    py = round(y * im.height)
    row = [im.getpixel((i, py))[3] > 128 for i in range(im.width)]
    c = round(x * im.width)
    if not row[c]:
        raise SystemExit(f"El centro ({x}, {y}) queda fuera de la silueta.")
    a = b = c
    while a > 0 and row[a - 1]:
        a -= 1
    while b < im.width - 1 and row[b + 1]:
        b += 1
    return round(a / im.width + inset, 4), round(b / im.width - inset, 4)


def build():
    out = {}
    for style, sets in CENTROS.items():
        out[style] = {}
        for set_, views in sets.items():
            out[style][set_] = {}
            for view, sites in views.items():
                im = B._figure(style, set_, view)
                out[style][set_][view] = {"derecho": {}, "izquierdo": {}}
                for side in ("derecho", "izquierdo"):
                    for k, v in sites.items():
                        lateral = B.SITES[k][2] == "lateral"
                        mx = (lambda x: 1 - x) if side == "izquierdo" and lateral else (lambda x: x)
                        if B.SITES[k][0] == "pliegue":
                            m = {"x": round(mx(v[0]), 4), "y": v[1]}
                        elif len(v) == 3:
                            x1, x2 = sorted((round(mx(v[0]), 4), round(mx(v[1]), 4)))
                            m = {"x1": x1, "x2": x2, "y": v[2], "c": CURVA.get(k, .010), "libre": True}
                        else:
                            x1, x2 = snap(im, mx(v[0]), v[1])
                            m = {"x1": x1, "x2": x2, "y": v[1], "c": CURVA.get(k, .010)}
                        out[style][set_][view][side][k] = m
    B.POS_FILE.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {B.POS_FILE.relative_to(ROOT)}")


def review(folder: Path):
    ok = True
    for sex in ("M", "F"):
        for side in ("derecho", "izquierdo"):
            p = B.validate(sex, side)
            ok &= not p
            print(f"  {B.figure_set(sex)} · lado {side}: " + ("sin problemas" if not p else "\n    " + "\n    ".join(p)))
    # lámina de control: todas las marcas con su clave
    from PIL import Image, ImageDraw
    pos = B.load_positions()
    tiles = []
    for style in ("piel", "musculo"):
        for set_ in ("hombre", "mujer"):
            for view in B.VIEWS:
                im = B._figure(style, set_, view).copy()
                bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
                bg.alpha_composite(im)
                d = ImageDraw.Draw(bg)
                for k, m in pos[style][set_][view]["derecho"].items():
                    if "x" in m:
                        x, y = m["x"] * im.width, m["y"] * im.height
                        d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(28, 92, 171, 255), outline="white", width=2)
                        d.text((x + 8, y - 6), k, fill=(0, 0, 0, 255))
                    else:
                        y = m["y"] * im.height
                        d.line((m["x1"] * im.width, y, m["x2"] * im.width, y), fill=(20, 60, 200, 255), width=4)
                        d.text((m["x2"] * im.width + 4, y - 6), k, fill=(0, 0, 0, 255))
                tiles.append(bg)
    sheet = Image.new("RGBA", (sum(t.width for t in tiles[:4]) + 30, tiles[0].height * 2), (255, 255, 255, 255))
    for row in range(2):
        x = 0
        for t in tiles[row * 4:row * 4 + 4]:
            sheet.paste(t, (x, row * tiles[0].height))
            x += t.width + 10
    folder.mkdir(parents=True, exist_ok=True)
    sheet.save(folder / "control_mapa_corporal.png")
    print(f"  lámina de control: {folder / 'control_mapa_corporal.png'}")
    return ok


if __name__ == "__main__":
    if "--revisar" not in sys.argv:
        build()
    out = Path(sys.argv[sys.argv.index("--salida") + 1]) if "--salida" in sys.argv else ROOT / "dist"
    sys.exit(0 if review(out) else 1)
