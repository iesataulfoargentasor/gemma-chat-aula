"""Crea un lanzador, sin modificar los ajustes del equipo."""
import os,shlex,shutil,sys
from pathlib import Path
from aula import load,agent

def generar(folder,platform):
    if platform=='win32':
        dest=folder/'Gemma-Sesion.cmd'
        python='py -3' if shutil.which('py') else 'python'
        dest.write_text(f'@echo off\ncd /d "%~dp0"\n{python} aula.py sesion\npause\n',encoding='ascii')
        return dest
    linux=platform.startswith('linux')
    dest=folder/('Gemma-Sesion.sh' if linux else 'Gemma-Sesion.command')
    paths=[str(Path(shutil.which(x)).absolute().parent) for x in ('node','ngrok','lms') if shutil.which(x)]
    text=('#!/bin/bash\n' if linux else '#!/bin/zsh\n')+'umask 077\ncd '+shlex.quote(str(folder))+' || exit 1\n'
    text+='export PATH='+shlex.quote(':'.join(dict.fromkeys(paths)))+':"$PATH"\n'
    text+=shlex.quote(sys.executable)+' aula.py sesion\n'
    text+=('read -r -p "Pulsa Intro para cerrar. " respuesta\n' if linux else 'read -r "?Pulsa Intro para cerrar. "\n')
    dest.write_text(text,encoding='utf-8')
    dest.chmod(0o700)
    return dest

if __name__=='__main__':
    agent(load())
    if not shutil.which('node'):sys.exit('Comprueba node.')
    dest=generar(Path(__file__).resolve().parent,sys.platform)
    print('Lanzador creado en',dest)
    if sys.platform.startswith('linux'):
        print('Orden para Aplicaciones al inicio')
        print('gnome-terminal -- /bin/bash '+shlex.quote(str(dest)))
    print('Todavía no se ha activado el inicio automático.')
