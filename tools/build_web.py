"""Compila Anthropos web: un solo archivo HTML, sin internet, compatible con iPad (iOS 12+) y Android.

Salida en web/:
  anthropos.html          archivo único: se abre con doble clic (computador o Android)
  index.html + sw.js +    versión para publicar (GitHub Pages, servidor del laboratorio…):
  manifest.webmanifest    en el iPad/Android se «agrega a la pantalla de inicio» y funciona sin internet
  icons/

Uso:  .venv/bin/python tools/build_web.py      (necesita node y «npm install» una vez, por esbuild)
"""
from __future__ import annotations

import base64
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "web_src"
OUT = ROOT / "web"
MARCA = ROOT / "marca"
sys.path.insert(0, str(ROOT))
from pfk import __version__  # noqa: E402

ESBUILD = ROOT / "node_modules" / ".bin" / "esbuild"
TARGET = "safari12,ios12,chrome64,firefox68,edge79"


def esbuild(code: str, name: str, minify=False) -> str:
    """Traduce la sintaxis moderna a la que entienden Safari 12 / Chrome 64 y falla si algo no se puede."""
    if not ESBUILD.exists():
        raise SystemExit("Falta esbuild: ejecuta «npm install» en la carpeta del proyecto.")
    r = subprocess.run([str(ESBUILD), f"--target={TARGET}", "--charset=utf8", "--log-level=error",
                        "--legal-comments=inline", f"--sourcefile={name}"] + (["--minify"] if minify else []),
                       input=code.encode("utf-8"), capture_output=True)
    if r.returncode:
        raise SystemExit(f"esbuild ({name}):\n{r.stderr.decode()}")
    return r.stdout.decode("utf-8")


def png_data(path: Path, size: int) -> str:
    im = Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def script(code: str) -> str:
    return "<script>" + code.replace("</script", "<\\/script") + "</script>"


def build():
    OUT.mkdir(exist_ok=True)
    (OUT / "icons").mkdir(exist_ok=True)
    fonts = (SRC / "fonts.css").read_text(encoding="utf-8")
    css = (SRC / "style.css").read_text(encoding="utf-8")
    body = (SRC / "body.html").read_text(encoding="utf-8")
    logo = (MARCA / "logo.svg").read_text(encoding="utf-8") if (MARCA / "logo.svg").exists() else ""
    logo = logo.replace("#13284f", "currentColor")   # el anillo toma el color del texto (claro/oscuro)
    body = body.replace('<span id="appMark" aria-hidden="true"></span>', f'<span id="appMark" aria-hidden="true">{logo}</span>')

    vendor = [(SRC / "vendor" / f).read_text(encoding="utf-8") for f in ("xlsx.js", "html2canvas.js", "jspdf.js", "echarts.js")]
    vendor = [esbuild(v, n, minify=True) for v, n in zip(vendor, ("xlsx.js", "html2canvas.js", "jspdf.js", "echarts.js"))]
    poly = esbuild((SRC / "polyfills.js").read_text(encoding="utf-8"), "polyfills.js")
    engine = esbuild((SRC / "engine.js").read_text(encoding="utf-8"), "engine.js")
    proto = esbuild((SRC / "protocols.js").read_text(encoding="utf-8"), "protocols.js")
    app = (SRC / "app.js").read_text(encoding="utf-8").replace("const APP_VERSION='1.0.0';", f"const APP_VERSION='{__version__}';")
    app = esbuild(app, "app.js")

    # mapa corporal: figuras con fondo transparente + posiciones normalizadas (pfk/assets), validadas
    from pfk import bodymap as BM
    probs = [p for sx in ("M", "F") for sd in ("derecho", "izquierdo") for p in BM.validate(sx, sd)]
    if probs:
        raise SystemExit("Mapa corporal: marcas por revisar en pfk/assets/mapa_corporal.json:\n  " + "\n  ".join(probs))
    bmap = {"pos": BM.load_positions(), "style": BM.STYLE,
            "fig": {f"{sy}_{st}_{vw}": {"src": BM.figure_data_uri(sy, st, vw), "asp": BM.figure_aspect(sy, st, vw)}
                    for sy in ("piel", "musculo") for st in ("hombre", "mujer") for vw in BM.VIEWS}}
    bmap_js = "window.ANTHROPOS_MAP=" + json.dumps(bmap, ensure_ascii=False, separators=(",", ":")) + ";"
    # referencias de crecimiento: OMS 2007 (IMC para la edad) y, si está transcrita, la tabla de Khamis–Roche 1995
    from pfk import khamis_roche as KRM
    from pfk import oms as OMSM
    kr = KRM.load()
    ref_js = "window.ANTHROPOS_REF=" + json.dumps({"oms": OMSM.table(), "kr": kr}, ensure_ascii=False,
                                                  separators=(",", ":")) + ";"
    print("  Khamis–Roche: " + ("tabla de 1995 incluida" if kr else "sin tabla (el cálculo queda «no calculable»)"))

    icon = MARCA / "icono_512.png"
    fav = png_data(icon, 64)
    touch = png_data(icon, 180)

    def page(hosted: bool) -> str:
        head = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Anthropos · Cineantropometría</title>
<meta name="description" content="Anthropos: fraccionamiento de Kerr, somatotipo, proporcionalidad Phantom, ETM y seguimiento longitudinal. Funciona sin internet.">
<meta name="theme-color" content="#13284f">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Anthropos">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="format-detection" content="telephone=no">
<link rel="icon" type="image/png" href="{fav}">
<link rel="apple-touch-icon" href="{'icons/apple-touch-icon.png' if hosted else touch}">
{'<link rel="manifest" href="manifest.webmanifest">' if hosted else ''}
<style id="fontcss">{fonts}</style>
<style>{css}</style></head><body>
"""
        sw = ("<script>if('serviceWorker' in navigator&&/^https?:/.test(location.protocol)){window.addEventListener('load',function(){"
              "navigator.serviceWorker.register('sw.js').catch(function(){});});}</script>") if hosted else ""
        return (head + body + script(poly) + "".join(script(v) for v in vendor) + script(engine) + script(proto) + script(bmap_js) + script(ref_js)
                + script(app) + sw + "\n</body></html>\n")

    (OUT / "anthropos.html").write_text(page(False), encoding="utf-8")
    (OUT / "index.html").write_text(page(True), encoding="utf-8")
    for s in (192, 512):
        Image.open(icon).convert("RGBA").resize((s, s), Image.LANCZOS).save(OUT / "icons" / f"icon-{s}.png")
    Image.open(icon).convert("RGB").resize((180, 180), Image.LANCZOS).save(OUT / "icons" / "apple-touch-icon.png")
    manifest = {"name": "Anthropos · Cineantropometría", "short_name": "Anthropos", "lang": "es",
                "description": "Fraccionamiento de Kerr, somatotipo, Phantom, ETM y seguimiento longitudinal.",
                "start_url": "./", "scope": "./", "display": "standalone", "orientation": "any",
                "background_color": "#F1F4F7", "theme_color": "#13284f",
                "icons": [{"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                          {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}
    (OUT / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "sw.js").write_text(f"""// Anthropos {__version__}: guarda la aplicación para usarla sin internet.
var CACHE='anthropos-{__version__}';
var FILES=['./','index.html','manifest.webmanifest','icons/icon-192.png','icons/icon-512.png','icons/apple-touch-icon.png'];
self.addEventListener('install',function(e){{e.waitUntil(caches.open(CACHE).then(function(c){{return c.addAll(FILES);}}).then(function(){{return self.skipWaiting();}}));}});
self.addEventListener('activate',function(e){{e.waitUntil(caches.keys().then(function(ks){{return Promise.all(ks.filter(function(k){{return k!==CACHE;}}).map(function(k){{return caches.delete(k);}}));}}).then(function(){{return self.clients.claim();}}));}});
self.addEventListener('fetch',function(e){{if(e.request.method!=='GET')return;var u=new URL(e.request.url);if(u.origin!==location.origin)return;
// la página: primero la red (así se actualiza) y, sin internet, la copia guardada
if(e.request.mode==='navigate'||/[/](index[.]html)?$/.test(u.pathname)){{e.respondWith(fetch(e.request).then(function(res){{var cp=res.clone();caches.open(CACHE).then(function(c){{c.put('index.html',cp);}});return res;}}).catch(function(){{return caches.match('index.html');}}));return;}}
e.respondWith(caches.match(e.request,{{ignoreSearch:true}}).then(function(r){{return r||fetch(e.request).then(function(res){{var cp=res.clone();caches.open(CACHE).then(function(c){{c.put(e.request,cp);}});return res;}});}}));}});
""", encoding="utf-8")
    (OUT / "LEEME.txt").write_text(f"""ANTHROPOS WEB {__version__}
====================
anthropos.html   Un solo archivo. Doble clic en un computador (Windows, Mac, Linux) o ábrelo con
                 Chrome en Android. Funciona sin internet. Los datos quedan en ese navegador.

PARA IPAD (y Android, como app de pantalla de inicio):
Safari en iPad no ejecuta páginas abiertas desde «Archivos», así que la página debe abrirse desde una
dirección web una vez. Publica la carpeta completa (index.html, sw.js, manifest.webmanifest, icons/)
en GitHub Pages, en el servidor del laboratorio o en cualquier hosting estático, y en el iPad:
  1. Abre la dirección en Safari.
  2. Compartir → «Agregar a pantalla de inicio».
  3. Desde ese ícono, Anthropos abre a pantalla completa y funciona sin internet (iOS 12 o superior).

Sin publicar: con el computador y el iPad en la misma red Wi-Fi, en la carpeta web/ ejecuta
  python3 -m http.server 8000
y en el iPad abre http://<IP-del-computador>:8000 (para el modo sin internet hace falta HTTPS,
es decir, una publicación como GitHub Pages).

RESPALDO: los datos viven en el navegador de cada equipo. Usa «Exportar base (.json)» a menudo.
""", encoding="utf-8")
    import zipfile
    dist = ROOT / "dist" / f"Anthropos-web-{__version__}.zip"
    dist.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dist, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(OUT.rglob("*")):
            if f.is_file() and not f.relative_to(OUT).parts[0].startswith("_"):
                z.write(f, f"Anthropos-web-{__version__}/{f.relative_to(OUT).as_posix()}")
    for f in sorted(OUT.rglob("*")):
        if f.is_file():
            print(f"  {f.relative_to(ROOT)}  {f.stat().st_size / 1e6:.2f} MB")
    print(f"  {dist.relative_to(ROOT)}  {dist.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    build()
