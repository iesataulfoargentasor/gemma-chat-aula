"""Pruebas sin Internet, sin privilegios y sin instalar software."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class Kits(unittest.TestCase):
    def test_plataformas(self):
        for osname, file in [('win','Instalar-Windows.cmd'), ('ubuntu','Instalar-Ubuntu.sh'), ('mac',None)]:
            with zipfile.ZipFile(ROOT/'docs'/f'gemma-aula-{osname}.zip') as z:
                self.assertEqual([Path(n).name for n in z.namelist() if '/Instalar-' in n], [file] if file else [])
                self.assertEqual('gemma-aula/modelos.py' in z.namelist(), bool(file))
                if not file:
                    continue
                path = 'gemma-aula/'+file
                self.assertIn(file,z.read('gemma-aula/LEEME.txt').decode())
                body = z.read(path)
                self.assertEqual(body.replace(b'\r\n',b'\n'),(ROOT/'kit'/file).read_text().encode())
                if osname == 'win':
                    self.assertNotIn(b'\n',body.replace(b'\r\n',b''))
                else:
                    self.assertTrue(z.getinfo(path).external_attr >> 16 & 0o111)

    def test_cmd(self):
        src = (ROOT/'kit/Instalar-Windows.cmd').read_text('ascii')
        labels = set(re.findall(r'^:(\w+)',src,re.M))
        for target in re.findall(r'(?:goto |call :)(\w+)',src):
            self.assertIn(target,labels)
        self.assertIn('modelos.py" %accion%',src)
        self.assertIn('--solo-herramientas',src)
        self.assertIn('Comprobar-Windows.cmd" --equipo',src)
        self.assertIn('install --id %1 --source %2 --exact',src)
        self.assertLess(src.index('=="--plan" ('),src.index('call :instalar'))
        self.assertEqual(len(re.findall('call :instalar ',src)),4)


@unittest.skipUnless(os.name=='posix' and shutil.which('bash'),'Requiere Bash')
class Ubuntu(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = self.home = Path(tmp.name)
        (home/'motor').mkdir()
        for name in ['aula.py','ensayo.py','comprobar.py','modelos.py']:
            (home/name).touch()
        (home/'Comprobar-Ubuntu.sh').write_text('echo "$@" >> "$HOME/diagnostico"\nexit "$DIAG"\n')
        # Sustituir únicamente la identificación de plataforma y los comandos externos.
        # PATH privado, sin acceso a sudo, red o gestores de paquetes reales.
        src = (ROOT/'kit/Instalar-Ubuntu.sh').read_text().replace('/etc/os-release','"$HOME/os"')
        src = src.replace('/proc/sys/kernel/osrelease','"$HOME/os"').replace('/tmp/gemma-aula.', '"$HOME"/gemma-aula.')
        (home/'os').write_text('ID=ubuntu\nVERSION_ID=22.04\n')
        (home/'instalar').write_text(src)
        for prog in ['bash','dirname','grep','mktemp','chmod','rm']:
            (home/prog).symlink_to(shutil.which(prog))
        mocks = {
            'python3':'echo "$*" >> "$HOME/modelos"',
            'id':'echo 1000', 'uname':'echo x86_64',
            'dpkg-query':'if [[ -f $HOME/listo ]]; then echo "install ok installed"; fi',
            'sudo':'echo "$@" >> "$HOME/apt"; if [[ $* == *lm-studio.deb* ]]; then : > "$HOME/listo"; fi',
            'curl':'echo "$*" >> "$HOME/red"; while [[ $1 != -o ]]; do shift; done; : > "$2"',
            'dpkg-deb':'if [[ $3 == Architecture ]]; then echo amd64; else p=${2##*/}; echo "${p%.deb}"; fi',
            'ngrok':'if [[ -f $HOME/listo ]]; then echo "ngrok version 3.39"; fi',
            'node':'echo v12.0.0',
            'sha512sum':'read -r clave archivo; [[ ${#clave} == 128 && $BAD == 0 ]]',
            'sha256sum':'read -r clave archivo; [[ ${#clave} == 64 && $BAD == 0 ]]',
            'tar':'''/bin/mkdir "$4/bin"; printf '#!/bin/bash\\necho v24.24.0\\n' > "$4/bin/node"; chmod +x "$4/bin/node"''',
            'mv':'/bin/mv "$3" "$4"'
        }
        for prog, code in mocks.items():
            (home/prog).write_text('#!/bin/bash\n'+code+'\n')
            (home/prog).chmod(0o700)

    def ejecutar(self, flag='--si', rc=0, bad=0, diag=0):
        proc = subprocess.run(['bash','instalar',flag],cwd=self.home,env={
            'PATH':str(self.home),'HOME':str(self.home),'BAD':str(bad),'DIAG':str(diag)
        },capture_output=True, input='s\n' if flag in ('--solo-herramientas','--usb') else 'n\n',text=True,timeout=10)
        self.assertEqual(proc.returncode,rc,proc.stdout+proc.stderr)
        return proc.stdout+proc.stderr

    def test_plan_y_cancelacion(self):
        self.assertIn('[INSTALAR]',self.ejecutar('--plan'))
        self.ejecutar('',2)
        for f in ('red','apt','.bashrc','diagnostico','modelos'):
            self.assertFalse((self.home/f).exists())

    def test_usb(self):
        self.ejecutar('--usb')
        self.assertIn('sin_red.py',(self.home/'modelos').read_text())
        self.assertFalse((self.home/'red').exists())
        self.assertFalse((self.home/'apt').exists())
        self.assertNotIn('preparar',(self.home/'modelos').read_text())

    def test_solo_herramientas(self):
        self.ejecutar('--solo-herramientas')
        self.assertTrue((self.home/'diagnostico').exists())
        self.assertFalse((self.home/'modelos').exists())

    def test_huella(self):
        self.assertIn('Huella incorrecta',self.ejecutar(bad=1,rc=1))
        self.assertFalse((self.home/'listo').exists())
        self.assertFalse((self.home/'diagnostico').exists())

    def test_repetir(self):
        self.ejecutar()
        apt = (self.home/'apt').read_text()
        self.assertIn('--no-remove',apt)
        self.ejecutar()
        self.assertEqual((self.home/'apt').read_text(),apt)
        self.assertEqual(len((self.home/'red').read_text().splitlines()),3)
        self.assertEqual((self.home/'.bashrc').read_text().count('Gemma Aula'),1)
        self.assertEqual((self.home/'diagnostico').read_text().splitlines(),['--equipo']*2)
        self.assertEqual((self.home/'modelos').read_text().count('modelos.py preparar'),2)
        self.ejecutar(rc=1,diag=1)
        self.assertEqual((self.home/'modelos').read_text().count('modelos.py preparar'),2)

    def test_conservar_directorio(self):
        (self.home/'node-aula').mkdir()
        self.ejecutar(rc=1)
        self.assertFalse((self.home/'apt').exists())
