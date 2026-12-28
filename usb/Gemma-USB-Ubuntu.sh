#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
if ! python3 -I -B -c 'import sys;sys.exit(sys.version_info < (3,10))'; then
  echo 'Necesitas Python 3.10 de Ubuntu. Consulta el capítulo 2.'
  exit 1
fi
exec python3 -I -B -X utf8 usb_gemma.py
