"""Pruebas del diagnóstico. No acceden a la red, modelos ni perfiles personales."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'kit'))
import comprobar as c


class Diagnostico(unittest.TestCase):
    def setUp(self):
        c.COUNTS.clear()
        c.REPORT.clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.enter(patch.object(Path, 'home', return_value=self.home))
        self.enter(contextlib.redirect_stdout(io.StringIO()))

    def enter(self, context):
        obj=context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        return obj

    def test_puertos(self):
        for win, rows in [(True, '127.0.0.1:8080\n0.0.0.0:8788\n:::8788'),
                          (False, 'LISTEN 0 2 127.0.0.1:8080 0.0.0.0:*\nLISTEN 0 2 [::]:8788 [::]:*')]:
            c.COUNTS.clear()
            with patch.object(c,'WIN',win),patch.object(c,'LINUX',not win),patch.object(c,'output',return_value=rows):
                bindings=c.listeners()
                self.assertEqual(bindings[8080],['127.0.0.1'])
                self.assertIn('::',bindings[8788])
                self.assertEqual(c.COUNTS['FALLO'],1)

    def test_no_modelo(self):
        for item in ([],[{'key':'gemma-3-4b','loaded_instances':[],'capabilities':{}}]):
            with patch.object(c,'model_list',return_value=item),patch.object(c,'bridge') as bridge:
                c.live_models(argparse.Namespace(medir=False),True)
                bridge.assert_not_called()
        self.assertEqual(c.COUNTS['PENDIENTE'],2)

    def test_error_respuesta(self):
        data={'model':'gemma','choices':[{'message':{'content':'Respuesta inesperada'}}]}
        with patch.object(c,'request',return_value=(200,json.dumps(data),{})):
            with self.assertRaises(c.Problem):
                c.answer(8788,'clave-ficticia','gemma')

    def test_sin_credenciales_externas(self):
        with self.assertRaises(c.Problem):
            c.request('equipo.invalid','/',token='no-transmitir')

    def test_tunel_y_pages(self):
        config=self.home/'.gemma-aula'
        config.mkdir()
        (config/'config.json').write_text(json.dumps({'tunnel':'https://ejemplo.ngrok-free.dev','pages':'https://ejemplo.github.io'}))
        args=argparse.Namespace(internet=True,servicio=False,repo='gemma-chat')
        h={'X-Gemma-Instance':'a'*32}
        allow=dict(h,**{'Access-Control-Allow-Origin':'https://ejemplo.github.io',
                         'Access-Control-Allow-Methods':'GET,POST,OPTIONS',
                         'Access-Control-Allow-Headers':'Authorization,Content-Type,ngrok-skip-browser-warning'})
        mock=[(401,b'',h)]*3+[(204,b'',allow),(200,b'chat.js',{}),(200,b'https://ejemplo.ngrok-free.dev/v1/',{})]
        with patch.object(c,'request',side_effect=mock) as req:
            c.deployed(args)
            for call in req.call_args_list[2:]:
                self.assertNotIn('token',call.kwargs)
        with patch.object(c,'request',side_effect=mock[:2]+[(401,b'',{'X-Gemma-Instance':'b'*32})]):
            with self.assertRaises(c.Problem):
                c.deployed(args)

    def test_informe(self):
        for method in ('equipment','node','graphics','tk','simulation','launcher'):
            self.enter(patch.object(c,method,return_value='prueba'))
        self.enter(patch.object(c,'tools'))
        self.enter(patch.object(c,'listeners',return_value={}))
        self.enter(patch.object(c,'model_list',side_effect=ConnectionRefusedError))
        self.enter(patch.object(c.sys,'argv',['comprobar.py','--id','PC-03']))
        self.assertEqual(c.main(),2)
        with patch.object(c.sys,'argv',['comprobar.py','--equipo']):
            self.assertEqual(c.main(),0)
        with patch.object(c,'tk',side_effect=RuntimeError('NO-GUARDAR')):
            self.assertEqual(c.main(),1)
        reports=list((self.home/'Gemma-Informes').glob('*.txt'))
        self.assertEqual(len(reports),3)
        for file in reports:
            self.assertNotIn('NO-GUARDAR',file.read_text(encoding='utf-8-sig'))

    def test_paquetes(self):
        for os,script in [('win','Comprobar-Windows.cmd'),('ubuntu','Comprobar-Ubuntu.sh')]:
            with zipfile.ZipFile(ROOT/'docs'/f'gemma-aula-{os}.zip') as kit:
                self.assertIsNone(kit.testzip())
                self.assertEqual([s for s in kit.namelist() if '/Comprobar-' in s],['gemma-aula/'+script])
                self.assertIn(script,kit.read('gemma-aula/LEEME.txt').decode())
                self.assertEqual(kit.read('gemma-aula/comprobar.py'),(ROOT/'kit'/'comprobar.py').read_bytes())
                self.assertIn('gemma-aula/muestra-prueba.jpg',kit.namelist())
                body=kit.read('gemma-aula/'+script)
                if os=='win':
                    self.assertNotIn(b'\n',body.replace(b'\r\n',b''))
                else:
                    self.assertNotIn(b'\r',body)
                    if c.shutil.which('bash'):
                        subprocess.run(['bash','-n'],input=body,check=True)


if __name__=='__main__':
    unittest.main()
