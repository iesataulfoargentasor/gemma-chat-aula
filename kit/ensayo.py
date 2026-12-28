"""Prueba de integración aislada. No abre un túnel ni usa cuentas o modelos reales."""
import contextlib, io, json, os, re, secrets, shutil, subprocess, tempfile, threading, uuid
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
import aula as app
from motor import gestionar as g

class Modelo(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        req=json.loads(self.rfile.read(int(self.headers['content-length'])))
        answer={'model':req['model'],'choices':[{'message':{'content':'Respuesta simulada'}}]}
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers()
        self.wfile.write(json.dumps(answer).encode())

def run(folder):
    app.KIT=folder
    app.HOME=g.ROOT=folder/'datos'
    g.PRIVATE=g.ROOT/'privado'
    g.REGISTRY=g.PRIVATE/'usuarios.json'
    app.OWNER=g.PRIVATE/'token.sha256'
    app.AGENT=g.PRIVATE/'ngrok.yml'
    app.SERVER=app.HOME/'gemma.mjs'
    app.CONFIG=app.HOME/'config.json'
    shutil.copytree(Path(__file__).parent/'motor',folder/'motor')
    keys=['modelo-a','modelo-b']
    stub={'models':[dict(key=k,type='llm') for k in keys]}
    log=io.StringIO()
    fake=secrets.token_urlsafe(27)
    with patch.object(app,'lm',return_value=stub),patch('builtins.input',side_effect=['1,2','ejemplo.ngrok-free.dev','estudiante']),patch.object(app,'getpass',return_value=fake),contextlib.redirect_stdout(log):
        app.setup()
        app.configure_public()
        app.public_files()
    owner=re.search(r'[a-f0-9]{64}',log.getvalue())[0]
    assert g.fingerprint(owner)==app.OWNER.read_text()
    for path in (folder/'publica').iterdir():
        data=path.read_bytes()
        assert owner.encode() not in data and fake.encode() not in data
    assert b'connect-src https://ejemplo.ngrok-free.dev' in (folder/'publica/index.html').read_bytes()
    print('1. Configuración de dos modelos y carpeta pública sin claves de prueba.')
    server=ThreadingHTTPServer(('127.0.0.1',0),Modelo)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        # Puertos de prueba, sin tocar el servicio que pudiera estar activo.
        code=app.SERVER.read_bytes().replace(b'http://127.0.0.1:8080',('http://127.0.0.1:'+str(server.server_port)).encode())
        code=code.replace(b'server.listen(8788,',b'server.listen(0,').replace(b'console.log(identity)',b'console.log(server.address().port)')
        app.SERVER.write_bytes(code)
        proc=subprocess.Popen(['node',str(app.SERVER)],stdout=subprocess.PIPE,text=True)
        try:
            port=int(proc.stdout.readline())
            def call(key,path='/v1/models',body=None,expected=200):
                code,data,_=app.local(port,path,body,key)
                assert code==expected,(code,expected)
                return data
            call(None,expected=401);call(secrets.token_hex(32),expected=401)
            assert [m['id'] for m in call(owner)['data']]==keys
            print('2. Sin clave 401, clave incorrecta 401 y titular 200.')
            a=g.update('create','Azul'); b=g.update('create','Verde')
            path='/v1/conversations/'+str(uuid.uuid4())
            message=dict(action='send',revision=0,model=keys[0],text='Mensaje de prueba',files=[dict(name='nota.txt',images=[],text='dato privado de ejemplo')])
            saved=call(a,path,message)
            assert saved['items'][1]['content']=='Respuesta simulada'
            assert call(a,path)['items'][0]['files']==message['files']
            call(b,path,expected=404);call(owner,path,expected=404)
            call(b,path,dict(action='delete',revision=saved['revision']),404)
            assert b'dato privado de ejemplo' not in next(g.PRIVATE.rglob('*.chat')).read_bytes()
            print('3. Adjunto recuperado. Otra cuenta no puede leer ni borrar el chat.')
            new=g.update('rotate','Azul',g.read()[0])
            call(a,expected=401);call(new,path)
            g.update('revoke','Azul',g.read()[0])
            call(new,expected=401);call(b)
            print('4. Renovación y revocación correctas. Ensayo superado.')
        finally:
            proc.terminate();proc.wait()
    finally:server.shutdown();server.server_close()
if __name__=='__main__':
    if not __debug__:raise SystemExit('Ejecuta sin la opción -O.')
    with tempfile.TemporaryDirectory() as tmp:run(Path(tmp))
