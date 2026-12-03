#!/usr/bin/env bash
# Instala Anthropos en Linux o macOS y crea el ícono en el Escritorio y en el menú.
# No necesita permisos de administrador ni Python instalado (usa «uv», que descarga Python solo).
#
#   bash instalar_linux_mac.sh          instala en ~/anthropos (conserva datos/ al actualizar)
#   bash instalar_linux_mac.sh --aqui   usa la carpeta actual sin copiarla
set -u
NAME="Anthropos"
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE"; [ -f "$SRC/app.py" ] || SRC="$(cd "$HERE/.." && pwd)"
[ -f "$SRC/app.py" ] || { echo "No encuentro app.py junto al instalador."; exit 1; }
if [ "${1:-}" = "--aqui" ]; then APP="$SRC"; else APP="$HOME/anthropos"; fi
OS="$(uname -s)"
echo "== Instalador de $NAME =="
echo "Carpeta del programa: $APP"

# 1. Copiar el programa (los datos del usuario en datos/ no se tocan)
if [ "$APP" != "$SRC" ]; then
  [ -x "$APP/.venv/bin/python" ] && "$APP/.venv/bin/python" "$APP/lanzador.py" --stop >/dev/null 2>&1
  mkdir -p "$APP"
  for item in app.py ui_protocol.py ui_common.py ui_reliability.py ui_clasificacion.py ui_normas.py lanzador.py pfk marca plantillas instalar README.md requirements.txt pyproject.toml .streamlit; do
    [ -e "$SRC/$item" ] || continue
    rm -rf "${APP:?}/$item"; cp -R "$SRC/$item" "$APP/"
  done
fi
cd "$APP" || exit 1

# 2. Entorno de Python con uv (o con el Python del sistema si uv no se puede instalar)
UV="$(command -v uv 2>/dev/null)"
for c in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do [ -z "$UV" ] && [ -x "$c" ] && UV="$c"; done
if [ -z "$UV" ]; then
  echo "Instalando uv (gestor de Python; queda en ~/.local/bin)…"
  if command -v curl >/dev/null 2>&1; then curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1
  elif command -v wget >/dev/null 2>&1; then wget -qO- https://astral.sh/uv/install.sh | sh >/dev/null 2>&1; fi
  for c in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do [ -z "$UV" ] && [ -x "$c" ] && UV="$c"; done
fi
echo "Preparando Python y las bibliotecas (la primera vez tarda unos minutos)…"
if [ -n "$UV" ]; then
  "$UV" venv --python 3.12 --allow-existing -q .venv && \
  "$UV" pip install -q --python .venv/bin/python -r requirements.txt || { echo "Falló la instalación de bibliotecas con uv."; exit 1; }
elif command -v python3 >/dev/null 2>&1; then
  python3 -m venv .venv || { echo "Falta el módulo venv (Ubuntu/Mint: sudo apt install python3-venv)."; exit 1; }
  .venv/bin/pip install -q -r requirements.txt || .venv/bin/pip install -q streamlit plotly kaleido openpyxl numpy pandas pillow \
    || { echo "Falló la instalación de bibliotecas."; exit 1; }
else
  echo "No hay internet para instalar uv ni Python 3 en el sistema. Instala Python 3.10+ y repite."; exit 1
fi

# 3. Chrome sin interfaz (solo para exportar PDF y gráficos SVG/PNG)
if ! .venv/bin/python -c "from pfk.report import find_chrome; import sys; sys.exit(0 if find_chrome() else 1)" 2>/dev/null; then
  echo "Descargando el motor para exportar PDF y gráficos…"
  .venv/bin/plotly_get_chrome -y >/dev/null 2>&1 || echo "Aviso: sin motor de exportación; los informes HTML funcionan igual."
fi

# 4. Íconos
PY="$APP/.venv/bin/python"
DESK="$(xdg-user-dir DESKTOP 2>/dev/null)"
for d in "$DESK" "$HOME/Escritorio" "$HOME/Desktop"; do [ -n "$d" ] && [ -d "$d" ] && { DESK="$d"; break; }; done
if [ "$OS" = "Darwin" ]; then
  B="$HOME/Applications/Anthropos.app"
  rm -rf "$B"; mkdir -p "$B/Contents/MacOS" "$B/Contents/Resources"
  cp marca/icono.icns "$B/Contents/Resources/icono.icns"
  printf '#!/bin/bash\nexec "%s" "%s/lanzador.py"\n' "$PY" "$APP" > "$B/Contents/MacOS/anthropos"
  chmod +x "$B/Contents/MacOS/anthropos"
  cat > "$B/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Anthropos</string>
<key>CFBundleDisplayName</key><string>Anthropos</string>
<key>CFBundleIdentifier</key><string>cl.upla.anthropos</string>
<key>CFBundleVersion</key><string>1.0.0</string>
<key>CFBundleExecutable</key><string>anthropos</string>
<key>CFBundleIconFile</key><string>icono</string>
<key>CFBundlePackageType</key><string>APPL</string>
</dict></plist>
PLIST
  [ -d "$DESK" ] && ln -sfn "$B" "$DESK/Anthropos.app"
  echo "Aplicación creada en: $B (y acceso en el Escritorio)"
else
  MENU="$HOME/.local/share/applications"; mkdir -p "$MENU"
  ENTRY="[Desktop Entry]
Type=Application
Name=Anthropos
Comment=Fraccionamiento de Kerr, somatotipo, Phantom, ETM y seguimiento
Exec=\"$PY\" \"$APP/lanzador.py\"
Path=$APP
Icon=$APP/marca/icono_256.png
Terminal=false
Categories=Science;Education;MedicalSoftware;
StartupNotify=false
Actions=stop;

[Desktop Action stop]
Name=Detener el servidor local
Exec=\"$PY\" \"$APP/lanzador.py\" --stop"
  printf '%s\n' "$ENTRY" > "$MENU/anthropos.desktop"
  chmod +x "$MENU/anthropos.desktop"
  if [ -d "$DESK" ]; then
    F="$DESK/Anthropos.desktop"
    printf '%s\n' "$ENTRY" > "$F"; chmod +x "$F"
    gio set "$F" metadata::xfce-exe-checksum "$(sha256sum "$F" | cut -d' ' -f1)" >/dev/null 2>&1 || true
    gio set "$F" metadata::trusted true >/dev/null 2>&1 || true
    echo "Ícono creado en: $DESK"
  fi
  command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$MENU" >/dev/null 2>&1 || true
fi
echo
echo "Listo. Abre «$NAME» desde el ícono del Escritorio o del menú de aplicaciones."
echo "Los datos se guardan en: $APP/datos"
