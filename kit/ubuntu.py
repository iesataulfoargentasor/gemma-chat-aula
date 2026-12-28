"""Diagnóstico local y de solo lectura para el capítulo 2. No abre conexiones."""
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

def consultar(*args):
    try:
        p = subprocess.run(args, timeout=8, capture_output=True, text=True, errors='replace')
        return p.stdout.strip() if p.returncode == 0 else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''

def diagnostico():
    if not sys.platform.startswith('linux'):
        print('Esta comprobación es para Linux. Puedes ejecutar ensayo.py en los tres sistemas.')
        return
    try:
        print(platform.freedesktop_os_release().get('PRETTY_NAME','Linux'), platform.machine())
    except (OSError, AttributeError):
        print('Linux',platform.machine())
    print('Espacio libre en tu carpeta personal:',shutil.disk_usage(Path.home()).free//2**30,'GiB')
    py = sys.version_info >= (3,10)
    print('Python',platform.python_version(),'·', 'OK' if py else 'se requiere 3.10 o posterior')
    node = consultar('node','--version')
    major = node.lstrip('v').split('.')[0]
    js = major.isdecimal() and int(major)>=22
    print('Node.js',node or 'no encontrado','·','OK' if js else 'revisa PATH y usa una versión LTS 22 o superior')
    try:
        import tkinter
        print('Tk',tkinter.TkVersion,'· comprueba la ventana con python3 -m tkinter')
    except ImportError:
        print('Falta python3-tk para abrir el administrador.')
    if not os.getenv('DISPLAY') and not os.getenv('WAYLAND_DISPLAY'):
        print('Abre una sesión gráfica para usar el administrador.')
    print('Gráficas reconocidas por el sistema')
    gpu=[l for l in consultar('lspci').splitlines() if any(t in l.lower() for t in ('vga compatible','3d controller','display controller'))]
    print('\n'.join(gpu) or 'Consulta Configuración → Acerca de.')
    query=consultar('nvidia-smi','--query-gpu=name,memory.total,memory.used,utilization.gpu,driver_version','--format=csv')
    print(query or 'No se pudo consultar la GPU NVIDIA. Revisa Ayuda con tu docente. Puedes seguir con CPU.')
    for tool in ('ngrok','lms'):
        print(tool,'·','disponible' if shutil.which(tool) else 'opcional para el ensayo local')
    print('Siguiente paso ·', 'python3 ensayo.py' if py and js else 'revisa Python y Node.js en el capítulo 2.')

if __name__=='__main__':
    diagnostico()
