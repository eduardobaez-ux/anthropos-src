#!/bin/bash
# Doble clic en macOS: instala Anthropos.
cd "$(dirname "$0")" && bash ./instalar_linux_mac.sh "$@"
read -n 1 -s -r -p "Presiona una tecla para cerrar…"
