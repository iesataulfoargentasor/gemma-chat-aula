"""Simulación del contrato de lms y de la API. Sin descargar pesos ni abrir puertos."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'kit'))
import modelos as m

SMALL = 'gemma-3-4b-it-qat'
BIG = 'google/gemma-4-26b-a4b-qat'


def record(key):
    return dict(modelKey=key, quantization={'name':'Q4_0'}, format='gguf',vision=True)


class Perfiles(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        enter = stack.enter_context
        enter(contextlib.redirect_stdout(io.StringIO()))
        self.ram = enter(patch.object(m,'ram',return_value=24))
        self.vram = enter(patch.object(m,'vram',return_value=5.5))
        enter(patch.object(m,'locate',return_value='lms'))
        enter(patch.object(m.shutil,'disk_usage',return_value=Mock(free=80*m.GIB)))
        self.commands = enter(patch.object(m,'cli',side_effect=self.cli))
        self.ports = enter(patch.object(m.check,'listeners',return_value={8080:['127.0.0.1']}))
        self.req = enter(patch.object(m.check,'request',return_value=(200,b'',{})))
        self.lm = enter(patch.object(m.check,'lm',side_effect=self.api))
        self.active = None
        self.disk = []
        self.visits = []
        self.downloads = []
        self.no_big = False
        self.cuda = True
        self.gpu = []
        self.context = None

    def cli(self,*args,**kw):
        if args == ('daemon','status','--json'):
            return '{"status":"running"}'
        if args == ('load','--help'):
            return '--parallel --context-length --estimate-only --gpu'
        if args == ('server','status','--json'):
            return '{"running":true,"port":8080}'
        if args == ('runtime','ls'):
            return 'llama.cpp-win-x86_64-'+('nvidia-cuda12-' if self.cuda else '')+'avx2@2.90.0    ✓    GGUF'
        if args == ('ls','--json'):
            return json.dumps(self.disk)
        if args == ('ps','--json'):
            return json.dumps([dict(identifier=self.active,modelKey=self.active,status='idle',queued=0)]
                              if self.active else [])
        if args[0]=='get':
            self.assertTrue(args[1].startswith('https://huggingface.co/lmstudio-community/'))
            self.assertEqual(args[2:],('--gguf','--yes'))
            key = BIG if '26B' in args[1] else SMALL
            if key==BIG and self.no_big:
                raise m.Problem('Descarga interrumpida.')
            self.downloads.append(key)
            self.disk.append(record(key))
            return ''
        if args[0]=='unload':
            self.assertEqual(args[1],self.active)
            self.active = None
            return ''
        if args[0]=='load':
            self.assertIsNone(self.active)
            ratio = args[args.index('--gpu')+1]
            if args[-1]=='--estimate-only':
                n = (5.6 if ratio=='0.25' else 4.1) if args[1]==BIG else 4.2
                return f'Estimated GPU Memory: {n} GiB\nEstimated Total Memory: {17.5 if args[1]==BIG else 4.8} GiB'
            self.active = args[1]
            self.context = int(args[args.index('--context-length')+1])
            self.gpu.append(ratio)
            self.assertEqual(args[args.index('--parallel')+1],'1')
            return ''
        self.fail(args)

    def api(self,path='models',body=None):
        if path=='models':
            return {'models':[dict(key=self.active,capabilities={'vision':True},loaded_instances=[
                dict(id=self.active,config=dict(context_length=self.context,parallel=1))])] if self.active else []}
        self.assertEqual(path,'chat')
        self.assertFalse(body['store'])
        self.assertEqual(body['model'],self.active)
        self.visits.append((self.active,self.context))
        return dict(output=[dict(type='message',content='Madrid.')])

    def test_instalacion_repeticion_y_cambio(self):
        m.prepare('preparar')
        self.assertEqual(self.downloads,[SMALL,BIG])
        self.assertEqual(self.visits,[(BIG,4096),(SMALL,8192)])
        self.assertEqual(self.gpu,['0.20','max'])
        self.assertEqual(self.active,SMALL)
        m.prepare('preparar')
        m.prepare('26b')
        self.assertEqual(self.active,BIG)
        self.assertEqual(self.downloads,[SMALL,BIG])

    def test_limite_de_ram(self):
        self.ram.return_value = 17
        with self.assertRaisesRegex(m.Problem,'26b'):
            m.prepare('preparar')
        self.assertEqual(self.visits,[(SMALL,8192)])

    def test_recuperar_tras_descarga_parcial(self):
        self.no_big = True
        with self.assertRaisesRegex(m.Problem,'26b'):
            m.prepare('preparar')
        self.assertEqual(self.active,SMALL)
        self.no_big = False
        m.prepare('preparar')
        self.assertEqual(self.downloads,[SMALL,BIG])

    def test_cpu(self):
        self.cuda = False
        self.vram.return_value = 0
        m.prepare('preparar')
        self.assertEqual(self.gpu,['off','off'])
        self.assertEqual(self.visits[-1],(SMALL,4096))

    def test_detectar_variantes(self):
        self.assertIsNone(m.key_for('4b',[record('gemma-3-4b-inventada-qat')]))
        self.assertIsNone(m.key_for('4b',[{**record(SMALL),'format':'safetensors'}]))
        with self.assertRaisesRegex(m.Problem,'proyector'):
            m.key_for('4b',[{**record(SMALL),'vision':False}])

    def test_no_interrumpir(self):
        self.active = 'otro'
        self.disk = [record(SMALL)]
        with self.assertRaisesRegex(m.Problem,'otro modelo'):
            m.prepare('4b')
        self.assertEqual(self.active,'otro')
        self.assertFalse(self.downloads)

    def test_red_y_cors(self):
        self.ports.return_value = {8080:['0.0.0.0']}
        with self.assertRaisesRegex(m.Problem,'Local Network'):
            m.prepare('preparar')
        self.ports.return_value = {8080:['127.0.0.1']}
        self.req.return_value = (200,b'',{'Access-Control-Allow-Origin':'*'})
        with self.assertRaisesRegex(m.Problem,'CORS'):
            m.prepare('preparar')
        self.assertFalse(self.downloads)

    def test_puerto_ocupado(self):
        with patch.object(m,'data',return_value={'running':False}), patch.object(m,'cli') as run:
            with self.assertRaisesRegex(m.Problem,'ocupado'):
                m.server()
            run.assert_not_called()

    def test_iniciar_solo_local(self):
        self.ports.side_effect = [{8080:[]},{8080:['127.0.0.1']}]
        with patch.object(m,'data',return_value={'running':False}), patch.object(m,'cli') as run:
            m.server()
            run.assert_called_once_with('server','start','--bind','127.0.0.1','--port','8080')

    def test_contexto_distinto(self):
        self.active = BIG
        self.context = 512
        with self.assertRaisesRegex(m.Problem,'contexto'):
            m.verify(BIG,4096)
        self.assertFalse(self.visits)
