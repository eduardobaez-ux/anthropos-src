"""Arma el ZIP para distribuir: dist/Anthropos-<versión>.zip

Incluye solo el programa (lista blanca). Nunca incluye datos/, informes/, .venv ni planillas de evaluados.
Uso:  .venv/bin/python tools/empaquetar.py [--fondos]   (--fondos agrega los fondos de pantalla 4K)
"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pfk import __version__  # noqa: E402

TOP = f"Anthropos-{__version__}"
INCLUDE = ["app.py", "ui_protocol.py", "ui_common.py", "ui_reliability.py", "ui_clasificacion.py", "ui_normas.py", "lanzador.py", "README.md", "requirements.txt", "pyproject.toml",
           ".streamlit/config.toml", "pfk", "plantillas", "instalar", "marca"]
SKIP_DIRS = {"__pycache__"}
EXEC = (".sh", ".command")

ROOT_FILES = {
    "Instalar en Windows.bat": "@echo off\r\npowershell -NoProfile -ExecutionPolicy Bypass -File \"%~dp0instalar\\instalar_windows.ps1\" %*\r\npause\r\n",
    "Instalar en Mac.command": "#!/bin/bash\ncd \"$(dirname \"$0\")\" && bash instalar/instalar_linux_mac.sh \"$@\"\nread -n 1 -s -r -p \"Presiona una tecla para cerrar…\"\n",
    "Instalar en Linux.sh": "#!/usr/bin/env bash\ncd \"$(dirname \"$0\")\" && bash instalar/instalar_linux_mac.sh \"$@\"\n",
    "LEEME - INSTALAR.txt": f"""ANTHROPOS · CINEANTROPOMETRÍA {__version__}
=====================================
Instalación en 1 paso. No necesita Python ni permisos de administrador
(la primera vez descarga Python y las bibliotecas: ~5 min con internet).

WINDOWS 10/11   Doble clic en «Instalar en Windows.bat».
                Si aparece «Windows protegió su PC»: Más información > Ejecutar de todas formas.
MACOS           Clic derecho en «Instalar en Mac.command» > Abrir (la primera vez).
LINUX           En una terminal:  bash "Instalar en Linux.sh"

Queda un ícono «Anthropos» en el Escritorio y en el menú.
Al abrirlo se inicia el programa y se abre en el navegador (http://localhost:8510).

Dónde queda:  Windows  %LOCALAPPDATA%\\Programs\\Anthropos
              macOS/Linux  ~/anthropos
Tus evaluaciones se guardan en la subcarpeta «datos».

ACTUALIZAR: ejecuta el instalador de la versión nueva; «datos» se conserva.
DETENER EL SERVIDOR: menú del ícono > «Detener el servidor local» (o cerrar sesión).
""",
}


def main():
    big = "--fondos" in sys.argv
    out = ROOT / "dist" / f"{TOP}.zip"
    out.parent.mkdir(exist_ok=True)
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for item in INCLUDE:
            p = ROOT / item
            files = [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())
            for f in files:
                rel = f.relative_to(ROOT)
                if SKIP_DIRS & set(rel.parts) or rel.name.startswith(("hoja_de_marca", "propuestas")):
                    continue
                if rel.parts[0] == "marca" and (rel.parts[1:2] == ("fondos_escritorio",) or rel.parts[1:2] == ("redes",)) and not big:
                    continue
                zi = zipfile.ZipInfo(f"{TOP}/{rel.as_posix()}")
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = (0o755 if f.suffix in EXEC else 0o644) << 16
                z.writestr(zi, f.read_bytes())
                n += 1
        for name, text in ROOT_FILES.items():
            zi = zipfile.ZipInfo(f"{TOP}/{name}")
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = (0o755 if name.endswith(EXEC) else 0o644) << 16
            z.writestr(zi, text.encode("utf-8"))
            n += 1
    print(f"{out}  ({n} archivos, {out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
