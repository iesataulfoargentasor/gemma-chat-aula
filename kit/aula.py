"""Gemma Aula. Python 3.10+ y Node.js 22+. Ejecutar con una cuenta personal normal."""
import os, sys, re, json, shutil, secrets, http.client, time, statistics, subprocess, tempfile
from pathlib import Path
from getpass import getpass
from motor import gestionar as g, empaquetar

KIT=Path(__file__).resolve().parent
HOME=g.ROOT
CONFIG=HOME/'config.json'
OWNER=g.PRIVATE/'token.sha256'
SERVER=HOME/'gemma.mjs'
AGENT=g.PRIVATE/'ngrok.yml'
LOCAL='http://127.0.0.1:8788'
FIX='Escribe en español un texto de 500 palabras sobre cómo organizar una biblioteca escolar. Comienza directamente con el primer párrafo y desarrolla cinco ideas con ejemplos.'
def require(ok,why):
    if not ok: raise ValueError(why)
def write(path,content):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as out:
        out.write(content if isinstance(content,bytes) else content.encode())
    tmp=Path(out.name)
    try: tmp.replace(path)
    finally: tmp.unlink(missing_ok=True)
def load():
    require(CONFIG.is_file(),'Primero ejecuta configurar.')
    g.private(HOME,True)
    g.private(g.PRIVATE,True)
    return json.loads(CONFIG.read_bytes())
def save(cfg):
    cfg['origins']=[LOCAL,'http://localhost:8788']+[x for x in [cfg.get('tunnel'),cfg.get('pages')] if x]
    write(CONFIG,json.dumps(cfg,indent=2))
def local(port,path,body=None,token=None):
    con=http.client.HTTPConnection('127.0.0.1',port,timeout=300)
    headers={'Content-Type':'application/json'}
    if token: headers['Authorization']='Bearer '+token
    try:
        con.request('GET' if body is None else 'POST',path,None if body is None else json.dumps(body),headers)
        r=con.getresponse()
        return r.status,json.loads(r.read()),r.getheader('X-Gemma-Instance')
    finally: con.close()
def lm(path='models',body=None):
    code,data,_=local(8080,'/api/v1/'+path,body,os.getenv('LM_STUDIO_API_TOKEN'))
    require(code==200,'LM Studio devolvió HTTP '+str(code)+'. Comprueba servidor, modelo y autenticación.')
    return data
def choose(many=True):
    items=[x for x in lm()['models'] if x.get('type','llm')=='llm' and re.fullmatch(r'[-A-Za-z0-9._/:+]{1,160}',x['key'])]
    require(items,'Descarga un modelo desde Discover y vuelve a intentarlo.')
    for i,m in enumerate(items,1):
        active=[str(x.get('config',{}).get('context_length','?')) for x in m.get('loaded_instances',[])]
        print(i, m['key'], '· visión' if m.get('capabilities',{}).get('vision') else '· texto', '· máximo',m.get('max_context_length','?'),'· cargado',','.join(active) or 'no')
    s=input('Uno o dos números, principal primero (ej. 2,1) > ' if many else 'Número del modelo cargado > ')
    ids=[int(x.strip()) for x in s.split(',')]
    require(1<=len(ids)<=(2 if many else 1) and len(ids)==len(set(ids)) and all(0<i<=len(items) for i in ids),'Selección incorrecta.')
    return [items[i-1] for i in ids]
def owner():
    key=secrets.token_hex(32)
    write(OWNER,g.fingerprint(key))
    print('Token personal de Gemma. Guárdalo ahora en tu gestor de contraseñas.\n'+key+'\nNo lo entregues ni hagas una captura.')
def setup():
    require(shutil.which('node'),'Instala Node.js y abre otra terminal.')
    selected=choose()
    for path in (HOME,g.PRIVATE):
        path.mkdir(mode=0o700,exist_ok=True)
        g.private(path,True)
    cfg=load() if CONFIG.exists() else {}
    ids=[m['key'] for m in selected]
    # Evitar que se invaliden las conversaciones guardadas al quitar un modelo.
    if list(g.PRIVATE.rglob('*.chat')):
        require(set(cfg.get('models',[]))<=set(ids),'Conserva los modelos del historial. Puedes añadir el segundo sin retirar el anterior.')
    cfg['models']=ids
    write(SERVER,empaquetar.bundle())
    subprocess.run(['node','--check',str(SERVER)],check=True)
    save(cfg)
    if not OWNER.exists(): owner()
    else: print('Se conserva el token personal.')
    print('Configuración lista. Inicia o reinicia el servidor con el comando servir.')
def model_test():
    m=choose(False)[0]
    inst=m.get('loaded_instances',[])
    require(len(inst)==1,'Carga una sola instancia de ese modelo en LM Studio.')
    print('Contexto cargado',inst[0].get('config',{}).get('context_length'))
    speeds=[]
    for i in range(4):
        body=dict(model=inst[0]['id'],input=FIX if i else 'Responde solo listo.',max_output_tokens=128 if i else 15,store=False,stream=False,temperature=0.3,integrations=[])
        if 'off' in (m.get('capabilities',{}).get('reasoning') or {}).get('allowed_options',[]):body['reasoning']='off'
        t=time.monotonic()
        r=lm('chat',body)
        s=r['stats']
        print('Calentamiento' if not i else 'Prueba '+str(i),'·',round(s['tokens_per_second'],2),'tokens/s · salida',s['total_output_tokens'],'· primer token',s.get('time_to_first_token_seconds','?'),'s · total',round(time.monotonic()-t,2),'s')
        if i:speeds.append(s['tokens_per_second'])
    print('Mediana',round(statistics.median(speeds),2),'tokens/s')
def verify():
    cfg=load()
    key=getpass('Token de Gemma (no se ve al pegar) > ').strip()
    require(re.fullmatch('[a-f0-9]{64}',key),'Usa el token de Gemma.')
    for token,expected in [(None,401),(secrets.token_hex(32),401),(key,200)]:
        code,data,instance=local(8788,'/v1/models',token=token)
        print('HTTP',code)
        require(code==expected and instance,'Revisa el proceso que escucha en 8788 y el token.')
    require([m['id'] for m in data['data']]==cfg['models'],'Reinicia la pasarela.')
    for model in cfg['models']:
        body=dict(model=model,messages=[dict(role='user',content='Di hola en español.')],max_tokens=512)
        code,answer,_=local(8788,'/v1/chat/completions',body,key)
        require(code==200,model+' · HTTP '+str(code)+' · comprueba la carga en LM Studio.')
        text=answer['choices'][0]['message']['content']
        require(text and text.strip(),'Salida vacía. Revisa el razonamiento o la carga del modelo.')
        print(model,'· HTTP 200 ·',text.strip()[:120])
def configure_public():
    cfg=load()
    host=input('Dominio de desarrollo ngrok, sin ruta > ').strip().lower().removeprefix('https://').rstrip('/')
    require(re.fullmatch(r'[a-z0-9][-a-z0-9]{0,62}\.ngrok(?:-free)?\.(?:dev|app)',host),'Copia solo el dominio asignado por ngrok.')
    user=input('Usuario GitHub (vacío si aún no publicas en Pages) > ').strip().lower()
    require(not user or re.fullmatch('[a-z0-9][-a-z0-9]{0,38}',user),'Escribe el identificador de GitHub sin @.')
    token=getpass('Authtoken de ngrok (Enter conserva el existente del kit) > ').strip()
    if token:
        require(re.fullmatch(r'[\w.\-]{15,256}',token) and not re.fullmatch('[a-f0-9]{64}',token),'Usa el authtoken de ngrok, no el token de Gemma.')
        write(AGENT,'version: "3"\nagent:\n  web_addr: false\n  inspect_db_size: -1\n  authtoken: '+json.dumps(token)+'\n')
    require(AGENT.is_file(),'Falta el authtoken.')
    cfg.update(tunnel='https://'+host,pages='https://'+user+'.github.io' if user else '')
    save(cfg)
    print('Reinicia servir. La dirección será',cfg['tunnel'])
def public_files():
    cfg=load()
    require(cfg.get('pages') and cfg.get('tunnel'),'Ejecuta vincular con tu usuario GitHub.')
    host=cfg['tunnel']
    web=KIT/'motor/web'
    out=KIT/'publica'
    require(not out.exists(),'Renombra la carpeta publica anterior antes de generar otra.')
    out.mkdir()
    for name in ['pdf.min.mjs','pdf.worker.min.mjs','zip.min.mjs','pdf-license.txt','zip-license.txt','adjuntos.js','gemma.svg','valle.svg','valle-movil.svg']:
        shutil.copyfile(web/name,out/name)
    def read(name):return (web/name).read_text(encoding='utf-8')
    write(out/'chat.css',read('chat.css').replace('/valle','./valle'))
    script=read('chat.js').replace("fetch('/v1/'+path,opts)","fetch('"+host+"/v1/'+path,opts)").replace("logo.src='/gemma.svg'","logo.src='./gemma.svg'")
    require(script.count(host)==1,'Revisa el destino de las peticiones.')
    write(out/'chat.js',script)
    options=''.join('<option value="'+m+'">'+m+'</option>' for m in cfg['models'])
    html=read('index.html').replace('<!--MODELOS-->',options).replace('href="/','href="./').replace('src="/','src="./')
    policy="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; worker-src 'self'; connect-src "+host+"; object-src 'none'; base-uri 'none'; form-action 'none'"
    html=html.replace('<title>',"""<meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content=\""""+policy+'"><title>')
    write(out/'index.html',html)
    print('Sube solo los',len(list(out.iterdir())),'archivos de',out)
    print('Página prevista',cfg['pages']+'/gemma-chat/')
def agent(cfg):
    require(cfg.get('tunnel') and AGENT.exists(),'Primero ejecuta vincular.')
    g.private(AGENT)
    binary=shutil.which('ngrok')
    require(binary,'Instala ngrok y comprueba ngrok version.')
    return [binary,'http','http://127.0.0.1:8788','--url='+cfg['tunnel'],'--config='+str(AGENT),'--inspect=false']
def run(public=False,auto=False):
    cfg=load()
    if auto:
        binary=shutil.which('lms') or str(Path.home()/'.lmstudio/bin'/('lms.exe' if os.name=='nt' else 'lms'))
        try: lm()
        except OSError:
            subprocess.run([binary,'daemon','up'],check=True)
            subprocess.run([binary,'server','start','--bind','127.0.0.1','--port','8080'],check=True)
    present={m['key'] for m in lm()['models']}
    require(set(cfg['models'])<=present,'Falta un modelo. Comprueba los nombres en LM Studio.')
    cmd=agent(cfg) if public else None
    proc=subprocess.Popen(['node',str(SERVER)],stdout=subprocess.PIPE,text=True)
    tunnel=None
    try:
        ident=proc.stdout.readline().strip()
        require(re.fullmatch('[a-f0-9]{32}',ident),'¿Puerto 8788 en uso? Cierra la pasarela anterior.')
        status,_,instance=local(8788,'/v1/models')
        require(status==401 and ident==instance,'No se ha podido validar la protección de la API.')
        print('Servicio local',LOCAL,'· Sin token HTTP 401 · Ctrl+C para detener',flush=True)
        if public:
            print('Conectando a',cfg['tunnel'],'· comprueba que ngrok indica online.',flush=True)
            tunnel=subprocess.Popen(cmd)
        while proc.poll() is None and (not tunnel or tunnel.poll() is None):time.sleep(.4)
        raise ValueError('Se ha detenido un componente. Revisa los mensajes anteriores.')
    finally:
        for obj in [tunnel,proc]:
            if obj and obj.poll() is None:
                obj.terminate()
                try:obj.wait(timeout=6)
                except subprocess.TimeoutExpired:obj.kill();obj.wait()
def main():
    require(os.name=='nt' or os.getuid()!=0,'Usa una sesión sin privilegios.')
    op=sys.argv[1] if len(sys.argv)>1 else ''
    if op=='configurar':setup()
    elif op=='servir':run()
    elif op=='probar':verify()
    elif op=='medir':model_test()
    elif op=='vincular':configure_public()
    elif op=='internet':run(True)
    elif op=='sesion':run(True,True)
    elif op=='pages':public_files()
    elif op=='renovar':
        load()
        if input('Cambiar tu token personal conservando el historial. Escribe RENOVAR > ')=='RENOVAR':owner()
    elif op=='admin':
        load()
        from panel import start
        start()
    else: print('Uso: aula.py configurar | servir | probar | medir | vincular | internet | pages | admin | renovar | sesion')
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:print('\nDetenido.')
    except ConnectionRefusedError:sys.exit('Sin conexión. Revisa LM Studio en 8080 y, para probar, la pasarela en 8788.')
    except (OSError,ValueError,subprocess.CalledProcessError,ImportError) as e:sys.exit('Revisa el paso. '+str(e))
