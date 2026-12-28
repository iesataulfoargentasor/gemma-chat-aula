"""Crea un lanzador, sin modificar los ajustes del equipo."""
import os,shlex,shutil,sys
from pathlib import Path
from aula import load,agent
folder=Path(__file__).resolve().parent
agent(load())
if not shutil.which('node'):sys.exit('Comprueba node.')
if os.name=='nt':
    dest=folder/'Gemma-Sesion.cmd'
    python='py -3' if shutil.which('py') else 'python'
    dest.write_text(f'@echo off\ncd /d "%~dp0"\n{python} aula.py sesion\npause\n',encoding='ascii')
else:
    dest=folder/'Gemma-Sesion.command'
    paths=[str(Path(shutil.which(x)).parent) for x in ('node','ngrok','lms') if shutil.which(x)]
    text='#!/bin/zsh\numask 077\ncd '+shlex.quote(str(folder))+' || exit 1\n'
    text+='export PATH='+shlex.quote(':'.join(paths))+':"$PATH"\n'
    text+=shlex.quote(sys.executable)+' aula.py sesion\nread -r "?Pulsa Intro para cerrar. "\n'
    dest.write_text(text,encoding='utf-8')
    dest.chmod(0o700)
print('Lanzador creado en',dest)
print('Todavía no se ha activado el inicio automático.')
