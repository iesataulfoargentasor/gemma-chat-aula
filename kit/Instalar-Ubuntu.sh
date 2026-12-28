#!/usr/bin/env bash
# Ubuntu Desktop 22.04 LTS amd64. Ejecutar desde la cuenta de la práctica.
set -Eeuo pipefail
fallo() { printf '[FALLO] %s\n' "$*" >&2; exit 1; }
trap 'echo "[FALLO] Paso interrumpido en la línea $LINENO. Revisa el mensaje anterior y repite el instalador." >&2' ERR
modo=${1:-}
[[ $# -le 1 && ( -z $modo || $modo == --plan || $modo == --si || $modo == --solo-herramientas || $modo == --usb ) ]] ||
  fallo "Uso: bash Instalar-Ubuntu.sh [--plan | --si | --solo-herramientas | --usb]"
cd -- "$(dirname -- "$0")"
[[ -f modelos.py && -f comprobar.py && -f Comprobar-Ubuntu.sh && -f aula.py && -f ensayo.py && -d motor ]] ||
  fallo "Extrae el ZIP completo en tu carpeta personal."
[[ $(id -u) != 0 ]] || fallo "Ejecuta sin sudo desde la cuenta que usará el kit."
[[ -r /etc/os-release ]] || fallo "Se necesita Ubuntu 22.04.5."
# shellcheck source=/dev/null
. /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 22.04 && $(uname -m) == x86_64 ]] ||
  fallo "Usa Ubuntu 22.04 LTS de 64 bits en el portátil del aula."
if grep -qi microsoft /proc/sys/kernel/osrelease; then fallo "En Windows utiliza Instalar-Windows.cmd fuera de WSL."; fi

if [[ -f SIN-RED && $modo != --usb ]]; then
  fallo "Esta copia procede del USB. Usa el menú del USB o ejecuta python3 modelos.py 4b."
fi
if [[ $modo == --usb ]]; then
  exec python3 -E -s -B -X utf8 sin_red.py
fi

# Huellas de la descarga Linux x64 de LM Studio, del índice Packages de ngrok
# y de nodejs.org/dist/v24.24.0/SHASUMS256.txt. No se usa un enlace latest.
lm_url=https://installers.lmstudio.ai/linux/x64/0.4.32-3/LM-Studio-0.4.32-3-x64.deb
lm_hash=ECA0AE718B921AA46067F7B3CC76A10AE02158491CF86D82C89BF18A3DB3E5AD75D1698D54DD963CFBE3FFB1D1567C0E001A1EFA7B3C51EE8AD0C20E1C02E045
ng_url=https://ngrok-agent.s3.amazonaws.com/pool/main/n/ngrok/ngrok_3.39.17-0_amd64.deb
ng_hash=42C314CC8F64977496F4100FA0F756E2A8C4BDFF883963DCF3317D17DE460623
node_url=https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz
node_hash=E18F625C59096773A08EABC889E41A9B44A265478CA3AD36441B66F8216DDE17

instalado() { [[ $(dpkg-query -W -f='${Status}' "$1" 2>/dev/null) == "install ok installed" ]]; }
node_ok() { [[ $("$1" --version 2>/dev/null) =~ ^v([0-9]+)\. ]] && (( BASH_REMATCH[1] >= 22 )); }
ngrok_ok() { [[ $(ngrok version 2>/dev/null) == "ngrok version 3."* ]]; }
paquetes=()
for pkg in python3 python3-tk curl ca-certificates pciutils iproute2 procps lsb-release xz-utils gnome-terminal; do
  if ! instalado "$pkg"; then paquetes+=("$pkg"); fi
done
echo "Gemma Aula · Ubuntu 22.04 · Preparación del puesto"
echo "Paquetes pendientes de Ubuntu: ${paquetes[*]:-ninguno}"
lm=0; ng=0; node=0
if instalado lm-studio || command -v lm-studio >/dev/null || [[ -x /opt/LM\ Studio/lm-studio ]]; then
  echo "[OK] LM Studio instalado."
else
  lm=1; echo "[INSTALAR] LM Studio 0.4.32 (.deb, unos 864 MB)."
fi
if ngrok_ok; then echo "[OK] ngrok 3."
else ng=1; echo "[INSTALAR] ngrok 3.39.17."; fi
if node_ok node; then echo "[OK] Node.js $(node --version)."
elif node_ok "$HOME/node-aula/bin/node"; then
  node=1; echo "[ACTIVAR] Node.js personal."
else
  node=2; echo "[INSTALAR] Node.js 24.24.0 en ~/node-aula."
  [[ ! -e $HOME/node-aula && ! -L $HOME/node-aula ]] ||
    fallo "Ya existe ~/node-aula sin un Node compatible. Revisa su contenido y cambia su nombre antes de repetir."
fi
if (( node )); then echo "Se añadirá la ruta personal al final de ~/.bashrc para las próximas terminales Bash."; fi
if [[ $modo != --solo-herramientas ]]; then
  echo "Gemma 3 4B y Gemma 4 26B QAT con visión, hasta 18,85 GB. Se reutilizan las copias compatibles."
  echo "https://ai.google.dev/gemma/terms · Motor llama.cpp y servidor solo en 127.0.0.1:8080."
  echo "Se alternarán los Gemma inactivos en memoria. Termina tus consultas antes de continuar."
fi
echo "Sin tokens, túneles ni cambios de controlador."
if [[ $modo == --plan ]]; then exit 0; fi
if [[ $modo != --si ]]; then
  read -r -p "¿Tienes permiso y aceptas las condiciones de los programas y modelos indicados? [s/N] " respuesta || exit 2
  [[ $respuesta == [sS] ]] || exit 2
fi

tmp=$(mktemp -d /tmp/gemma-aula.XXXXXXXX)
stage=''
limpiar() {
  rm -rf -- "$tmp"
  if [[ -n $stage ]]; then rm -rf -- "$stage"; fi
}
trap limpiar EXIT
descargar() {
  local url=$1 archivo=$2 huella=$3 suma=sha256sum
  if [[ ${#huella} == 128 ]]; then suma=sha512sum; fi
  echo "Descargando ${url##*/}"
  curl --proto '=https' --proto-redir '=https' -fL --retry 3 --connect-timeout 20 --max-time 3600 -o "$archivo" "$url"
  printf '%s  %s\n' "$huella" "$archivo" | "$suma" --check - ||
    fallo "Huella incorrecta. No uses esta descarga. Consulta al docente."
}
debs=()
preparar_deb() {
  local paquete=$1 archivo="$tmp/$1.deb"
  descargar "$2" "$archivo" "$3"
  [[ $(dpkg-deb -f "$archivo" Package) == "$paquete" && $(dpkg-deb -f "$archivo" Architecture) == amd64 ]] ||
    fallo "Paquete inesperado para $paquete."
  debs+=("$archivo")
}
if (( ${#paquetes[@]} || lm || ng )); then
  sudo -v
  sudo apt-get update
  if (( ${#paquetes[@]} )); then sudo apt-get install -y --no-remove "${paquetes[@]}"; fi
fi
if (( lm )); then preparar_deb lm-studio "$lm_url" "$lm_hash"; fi
if (( ng )); then preparar_deb ngrok "$ng_url" "$ng_hash"; fi
if (( ${#debs[@]} )); then
  chmod 711 "$tmp"
  chmod 644 "${debs[@]}"
  sudo apt-get install -y --no-remove "${debs[@]}"
fi
if (( node == 2 )); then
  descargar "$node_url" "$tmp/node.tar.xz" "$node_hash"
  stage=$(mktemp -d "$HOME/.node-aula.XXXXXXXX")
  tar -xJf "$tmp/node.tar.xz" -C "$stage" --strip-components=1 --no-same-owner
  node_ok "$stage/bin/node" || fallo "No se pudo ejecutar Node.js."
  mv -Tn -- "$stage" "$HOME/node-aula"
  [[ ! -d $stage ]] || fallo "Ha aparecido otra carpeta node-aula. Revisa su contenido."
  stage=''
fi
if (( node )); then
  # shellcheck disable=SC2016
  linea='[ ! -x "$HOME/node-aula/bin/node" ] || export PATH="$HOME/node-aula/bin:$PATH" # Gemma Aula'
  if ! grep -Fxq "$linea" "$HOME/.bashrc" 2>/dev/null; then
    printf '\n%s\n' "$linea" >> "$HOME/.bashrc"
  fi
  export PATH="$HOME/node-aula/bin:$PATH"
fi
hash -r
rc=0
if (( lm )) && ! instalado lm-studio; then echo "[FALLO] LM Studio no figura instalado."; rc=1; fi
bash Comprobar-Ubuntu.sh --equipo || rc=$?
if (( rc )); then fallo "Revisa los errores del diagnóstico y repite el instalador."; fi
if [[ $modo != --solo-herramientas ]]; then
  accion=preparar
  python3 -E -s -B -X utf8 modelos.py "$accion" || fallo "Revisa la fase de modelos. Repite con python3 modelos.py $accion."
fi
ngrok_ok || fallo "Revisa la ruta de ngrok con type -a ngrok. Consulta el capítulo 9."
echo "Preparación terminada. Abre otra terminal para la práctica."
echo "Revisa los avisos de Gemma-Informes y continúa en el capítulo 3."
