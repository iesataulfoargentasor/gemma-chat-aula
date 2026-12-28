#!/usr/bin/env bash
# Ejecutar con bash desde una cuenta normal. No requiere sudo.
set -u
cd -- "$(dirname -- "$0")" || exit 1
if [ "$(uname -s)" != Linux ]; then
  echo "Este lanzador es para Ubuntu. Usa el kit de tu sistema."
  exit 1
fi
if [ "$(id -u)" -eq 0 ]; then
  echo "Cierra esta sesión y ejecuta la comprobación sin sudo."
  exit 1
fi
if ! command -v python3 >/dev/null || ! python3 -E -s -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
  echo "[FALLO] Se necesita Python 3.10 o posterior. Consulta el capítulo 2."
  exit 1
fi
if [ ! -f comprobar.py ]; then
  echo "[FALLO] Extrae el ZIP completo y abre la carpeta gemma-aula."
  exit 1
fi
# El manual admite copias personales. No se modifica la configuración de la sesión.
if ! command -v node >/dev/null && [ -x "$HOME/node-aula/bin/node" ]; then
  export PATH="$HOME/node-aula/bin:$PATH"
fi
if ! command -v ngrok >/dev/null && [ -x "$HOME/ngrok-aula/ngrok" ]; then
  export PATH="$HOME/ngrok-aula:$PATH"
fi
exec python3 -E -s -B -X utf8 comprobar.py "$@"
