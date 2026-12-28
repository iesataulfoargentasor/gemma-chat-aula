"""Pruebas del flujo USB con un disco temporal y cuatro archivos diminutos."""
import contextlib
import hashlib
import io
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'kit'))
import usb_gemma as usb
import modelos as m


class USB(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.enter = stack.enter_context
        self.enter(contextlib.redirect_stdout(io.StringIO()))
        self.home = Path(self.enter(tempfile.TemporaryDirectory()))
        with zipfile.ZipFile(ROOT/'docs/gemma-aula-usb.zip') as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(len(archive.namelist()),6)
            archive.extractall(self.home)
        self.base = self.home/'Gemma-USB'
        self.folder = self.base/'Modelos'
        self.folder.mkdir()
        for name in usb.DOCS:
            (self.folder/name).write_text('Aviso de prueba')
        self.enter(patch.object(Path,'home',return_value=self.home))
        hashes = runpy.run_path(str(self.base/'usb_gemma.py'))['KITS']
        self.assertEqual(len(hashes),2)
        self.enter(patch.object(usb,'KITS',hashes))
        self.enter(patch.object(usb,'filesystem',return_value='exfat'))
        self.space = self.enter(patch.object(usb.shutil,'disk_usage',return_value=Mock(free=60*usb.GIB)))
        self.content = {}
        models = {}
        for repo,(rev,files) in usb.MODELS.items():
            tiny = []
            for name,size,digest in files:
                self.assertEqual(len(digest),64)
                data = b'GGUF'+name.encode()*25
                self.content[name]=data
                tiny.append((name,len(data),hashlib.sha256(data).hexdigest()))
            models[repo]=(rev,tiny)
        self.enter(patch.object(usb,'MODELS',models))
        self.net = self.enter(patch.object(usb,'fetch',side_effect=self.serve))
        self.rel = next(usb.entries())[0]

    def serve(self,url,headers):
        data = self.content[url.split('?')[0].split('/')[-1]]
        offset = int(url.split('position=')[-1])
        self.assertEqual(headers,{'Range':f'bytes={offset}-'} if offset else {})
        resp = io.BytesIO(data[offset:])
        resp.status = 206 if offset else 200
        resp.headers = {'Content-Length':str(len(data)-offset),
                        'Content-Range':f'bytes {offset}-{len(data)-1}/{len(data)}'}
        return resp

    def test_seis_portatiles(self):
        usb.prepare(self.base)
        usb.prepare(self.base)
        self.assertEqual(self.net.call_count,4)
        usb.check_source(self.base,True)
        for pc in range(6):
            platform = 'win' if pc%2 else 'ubuntu'
            kit = usb.extract(self.base,platform)
            self.assertTrue((kit/'modelos.py').exists())
            self.assertTrue((kit/'Notice.txt').exists())
            self.assertEqual((kit/'Instalar-Windows.cmd').exists(),platform=='win')
            target = self.home/f'Puesto {pc}'/'modelos'
            usb.copy_models(self.base,target)
            usb.copy_models(self.base,target)
            for rel,_,_,_ in usb.entries():
                self.assertEqual((target/rel).read_bytes(),self.content[rel.name])
        self.assertEqual(self.net.call_count,4)

    def test_reanuda_dos_fases(self):
        part = usb.partial(self.folder/self.rel)
        part.parent.mkdir(parents=True)
        part.write_bytes(self.content[self.rel.name][:100])
        usb.prepare(self.base)
        self.assertEqual(self.net.call_args_list[0].args[1],{'Range':'bytes=100-'})
        target = self.home/'Disco local'
        part = usb.partial(target/self.rel)
        part.parent.mkdir(parents=True)
        part.write_bytes(self.content[self.rel.name][:37])
        usb.copy_models(self.base,target)
        self.assertFalse(part.exists())
        self.assertEqual((target/self.rel).read_bytes(),self.content[self.rel.name])

    def test_servidor_ignora_range(self):
        part = self.home/'prueba.part'
        part.write_bytes(b'123')
        self.net.side_effect = None
        self.net.return_value = io.BytesIO(b'123456')
        self.net.return_value.status = 200
        with self.assertRaisesRegex(ValueError,'no reanudó'):
            usb.receive('https://ejemplo.invalid',part,6)
        self.assertEqual(part.read_bytes(),b'123')

    def test_usb_corrupto(self):
        usb.prepare(self.base)
        path = self.folder/self.rel
        path.write_bytes(b'x'*path.stat().st_size)
        self.net.reset_mock()
        with self.assertRaisesRegex(ValueError,'huella'):
            usb.copy_models(self.base,self.home/'local')
        self.assertFalse((self.home/'local'/self.rel).exists())
        self.net.assert_not_called()

    def test_no_pisar_destino(self):
        usb.prepare(self.base)
        target = self.home/'local'
        path = target/self.rel
        path.parent.mkdir(parents=True)
        path.write_bytes(b'existente')
        with self.assertRaises(ValueError):
            usb.copy_models(self.base,target)
        self.assertEqual(path.read_bytes(),b'existente')

    def test_fat_y_espacio(self):
        with patch.object(usb,'filesystem',return_value='fat32'),self.assertRaisesRegex(ValueError,'FAT32'):
            usb.prepare(self.base)
        self.space.return_value.free = 20
        with self.assertRaisesRegex(ValueError,'espacio'):
            usb.prepare(self.base)
        self.net.assert_not_called()

    def test_no_descargar_modelos_en_usb(self):
        keys = {'4b':'pequeno','26b':'grande'}
        for name in ('start_app','server','release','runtime','load','verify'):
            self.enter(patch.object(m,name))
        with patch.object(m,'from_usb',return_value=keys),patch.object(m,'download') as get:
            m.prepare('usb')
            get.assert_not_called()
            self.assertEqual([x.args[0] for x in m.verify.call_args_list],['grande','pequeno'])
        with patch.object(m,'from_usb',side_effect=m.Problem('USB incompleto')),patch.object(m,'download') as get:
            with self.assertRaisesRegex(m.Problem,'incompleto'):
                m.prepare('usb')
            get.assert_not_called()

    def test_menu(self):
        usb.prepare(self.base)
        for system in ('linux','win32'):
            with patch.object(usb.sys,'platform',system),patch.object(usb.subprocess,'call',return_value=0) as call:
                self.assertEqual(usb.install(self.base),0)
                self.assertEqual(call.call_args.args[0][-1],'--usb')
                self.assertEqual(call.call_args.kwargs['env']['GEMMA_AULA_USB'],str(self.base))
                self.assertNotIn(self.base,call.call_args.kwargs['cwd'].parents)
        self.assertNotIn(b'\n',(self.base/'Gemma-USB-Windows.cmd').read_bytes().replace(b'\r\n',b''))
        (self.base/'kits/gemma-aula-win.zip').write_bytes(b'error')
        with self.assertRaisesRegex(ValueError,'huella'):
            usb.extract(self.base,'win')

    def test_biblioteca_separada(self):
        usb.prepare(self.base)
        def plan(*args):
            self.assertIn('--dry-run',args)
            self.assertIn('--copy',args)
            return 'Would copy the file to '+str(self.home/args[3]/self.rel.name)
        with patch.object(m,'cli',side_effect=plan),self.assertRaisesRegex(m.Problem,'disco del portátil'):
            m.usb_library(self.base)
