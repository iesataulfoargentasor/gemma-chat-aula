"""Pruebas de instalación sin red, sin privilegios y sin alterar el sistema."""
import contextlib
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch,Mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'kit'))
import modelos
import sin_red as sr
import usb_gemma as usb


class InstalacionLocal(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.enter = stack.enter_context
        self.temp = Path(self.enter(tempfile.TemporaryDirectory()))
        self.enter(contextlib.redirect_stdout(io.StringIO()))
        self.fetch = self.enter(patch.object(usb,'fetch',side_effect=AssertionError('Acceso a la red')))
        self.enter(patch.object(Path,'home',return_value=self.temp))

    def test_inventario_completo(self):
        self.assertEqual(len(usb.TOOLS),23)
        for key,(n,h,url) in usb.TOOLS.items():
            self.assertRegex(h,r'^[A-F0-9]{64}$')
            self.assertGreater(n,0)
            self.assertTrue(url.startswith('https://'))
        for p in ['win','ubuntu']:
            items = [name for name in usb.TOOLS if name.startswith(p+'/')]
            self.assertEqual(sum('backend-' in i for i in items),2)
            self.assertEqual(sum('vendor-' in i for i in items),1)
            self.assertEqual(sum('cuda12' in i for i in items),2)
        with zipfile.ZipFile(ROOT/'docs/gemma-aula-usb.zip') as archive:
            script = archive.read('Gemma-USB/Gemma-USB-Windows.cmd').decode()
            self.assertIn(usb.TOOLS['win/python.exe'][1],script)
            self.assertLess(script.index('goto python_usb'),script.index('Invoke-WebRequest'))
            for platform in ['ubuntu','win']:
                kit = archive.read('Gemma-USB/kits/gemma-aula-'+platform+'.zip')
                with zipfile.ZipFile(io.BytesIO(kit)) as z:
                    self.assertEqual(z.read('gemma-aula/sin_red.py'),(ROOT/'kit/sin_red.py').read_bytes())

    def test_actualizacion_y_corrupcion(self):
        content = b'instalador'
        tool = 'win/nuevo.exe'
        self.enter(patch.object(usb,'TOOLS',{tool:(len(content),hashlib.sha256(content).hexdigest(),'https://example.invalid')}))
        dest = self.temp/'Herramientas'/tool
        def write(url,dst,n,digest):
            dst.parent.mkdir(parents=True)
            dst.write_bytes(content)
        download = self.enter(patch.object(usb,'download',side_effect=write))
        usb.software(self.temp,get=True)
        usb.software(self.temp,get=True)
        usb.software(self.temp,'win')
        download.assert_called_once()
        dest.write_bytes(b'X'+content[1:])
        with self.assertRaisesRegex(ValueError,'huella'):
            usb.software(self.temp,'win')
        dest.unlink()
        with self.assertRaisesRegex(ValueError,'Falta'):
            usb.software(self.temp,'win')
        download.assert_called_once()

    def test_no_hay_motor(self):
        with patch.object(modelos,'vram',return_value=0),patch.object(modelos,'cli',return_value='') as cli:
            with self.assertRaises(modelos.Problem):
                modelos.runtime(offline=True)
            self.assertTrue(all(c.args==('runtime','ls') for c in cli.call_args_list))

    def test_controlador_antiguo(self):
        with patch.object(modelos,'vram',return_value=4),patch.object(modelos.check,'output',return_value='CUDA Version: 11.6'),patch.object(modelos,'cli',return_value='llama.cpp-linux-x86_64-avx2@2.90.0  ✓ GGUF') as cli:
            self.assertFalse(modelos.runtime(offline=True))
            self.assertTrue(all(c.args==('runtime','ls') for c in cli.call_args_list))

    def test_apt_solo_local(self):
        path = self.temp/'blt.deb'
        path.write_bytes(b'deb')
        self.enter(patch.object(sr,'linux_packages',return_value=[path]))
        self.enter(patch.object(usb,'TOOLS',{'ubuntu/blt.deb':(3,hashlib.sha256(b'deb').hexdigest(),'')}))
        self.enter(patch.object(sr,'output',side_effect=['blt','amd64']))
        run = self.enter(patch.object(subprocess,'run'))
        sr.apt_local({})
        self.assertEqual(len(run.call_args_list),2)
        for c in run.call_args_list:
            args = c.args[0]
            self.assertIn('--no-download',args)
            self.assertIn('Dir::Etc::sourceparts=-',args)
            self.assertNotIn('update',args)
            self.assertIn('--no-remove',args)
        self.assertIn('--simulate',run.call_args_list[0].args[0])
        self.assertEqual(run.call_args_list[1].args[0][0],'sudo')

    def test_no_aceptar_rutas_externas(self):
        file = self.temp/'vendor-prueba.tar.gz'
        with tarfile.open(file,'w:gz') as f:
            entry = tarfile.TarInfo('../externo')
            f.addfile(entry)
        with self.assertRaises(ValueError):
            sr.place_pack(file,self.temp/'motores')

    def test_repetir_y_respetar_ficheros(self):
        file = self.temp/'vendor-prueba.tar.gz'
        with tarfile.open(file,'w:gz') as f:
            entry = tarfile.TarInfo('cublas.dll')
            entry.size = 3
            f.addfile(entry,io.BytesIO(b'abc'))
        root = self.temp/'motores'
        for _ in range(2):
            sr.place_pack(file,root)
        target = root/'vendor'/'prueba'/'cublas.dll'
        target.write_bytes(b'otro')
        with self.assertRaisesRegex(ValueError,'difiere'):
            sr.place_pack(file,root)
        self.assertEqual(target.read_bytes(),b'otro')

    def test_ambos_sistemas_desconectados(self):
        self.enter(patch.object(sr,'KIT',self.temp))
        self.enter(patch.dict(os.environ,{'GEMMA_AULA_USB':str(self.temp)}))
        self.enter(patch.object(usb,'check_source'))
        self.enter(patch.object(sr.shutil,'disk_usage',return_value=Mock(free=80*usb.GIB)))
        self.enter(patch.object(sr.platform,'machine',return_value='x86_64'))
        self.enter(patch.object(sr.os,'getuid',return_value=1000,create=True))
        self.enter(patch.object(sr.sys,'platform','linux'))
        self.enter(patch('builtins.input',return_value='s'))
        self.enter(patch.object(sr,'output',return_value='ngrok version 3.39'))
        self.enter(patch.object(sr,'node_ok',return_value=True))
        for win in (True,False):
            with patch.object(sr,'WIN',win),patch.object(usb,'software',return_value={}) as verify,patch.object(sr,'engines') as engine,patch.object(sr,'windows') as windows,patch.object(sr,'ubuntu') as ubuntu,patch.object(subprocess,'run',return_value=Mock(returncode=0)) as run:
                self.assertEqual(sr.main(),0)
                verify.assert_called_once_with(self.temp.resolve(),'win' if win else 'ubuntu')
                engine.assert_called_once()
                self.assertEqual((windows.call_count,ubuntu.call_count),(int(win),int(not win)))
                self.assertEqual([c.args[0][-2:] for c in run.call_args_list],[['comprobar.py','--equipo'],['modelos.py','usb']])
                self.assertTrue((self.temp/'SIN-RED').is_file())
