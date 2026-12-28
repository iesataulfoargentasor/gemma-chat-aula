"""Comprobación de Gemma Aula. Solo biblioteca estándar de Python 3.10+."""
import argparse
import base64
import collections
import contextlib
import datetime
import getpass
import http.client
import json
import os
import platform
import queue
import re
import secrets
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import warnings
from pathlib import Path

KIT = Path(__file__).resolve().parent
WIN = sys.platform == 'win32'
LINUX = sys.platform.startswith('linux')
LOCAL = '127.0.0.1'
REPORT = []
COUNTS = collections.Counter()
SHOW = 'Consulta el capítulo 2 y abre otra terminal.'
MODELS = '/v1/models'
BENCH = ('Escribe en español un texto de 500 palabras sobre cómo organizar una biblioteca escolar. '
         'Comienza directamente con el primer párrafo y desarrolla cinco ideas con ejemplos.')


def line(msg):
    REPORT.append(msg)
    print(msg, flush=True)


def result(status, label, detail):
    COUNTS[status] += 1
    line(f'[{status}] {label} · {detail}')


class Problem(Exception):
    """Solo mensajes preparados. Nunca registrar cuerpos HTTP ni excepciones externas."""


def need(test, message):
    if not test:
        raise Problem(message)


def attempt(label, func, hint, status='FALLO'):
    try:
        info = func()
    except Problem as e:
        result(status, label, str(e))
    except (TimeoutError, subprocess.TimeoutExpired):
        result(status, label, 'Se agotó el tiempo. ' + hint)
    except Exception as e:
        result(status, label, type(e).__name__ + '. ' + hint)
    else:
        result('OK', label, info)
        return True
    return False


def output(*args):
    p = subprocess.run(args, cwd=KIT, timeout=12, capture_output=True,
                       encoding='utf-8', errors='replace', stdin=subprocess.DEVNULL)
    need(p.returncode == 0, 'No se pudo ejecutar la consulta. ' + SHOW)
    return p.stdout.strip()


def node():
    v = output('node', '--version')
    m = re.fullmatch(r'v(\d+)\.\d+\.\d+', v)
    need(m and int(m[1]) >= 22, 'Requiere Node.js 22 o superior. Revisa la versión y PATH.')
    return v


def graphics():
    need(shutil.which('nvidia-smi'), 'No se encontró nvidia-smi. Revisa el controlador con el docente. Puedes usar CPU.')
    raw = output('nvidia-smi', '--query-gpu=name,driver_version,memory.total,memory.used',
                 '--format=csv,noheader,nounits').splitlines()[0]
    name, driver, total, used = [s.strip() for s in raw.split(',')]
    need(re.fullmatch(r'[\w .()+/-]+', name) and re.fullmatch(r'[\d.]+', driver),
         'Comprueba la salida de nvidia-smi.')
    return f'{name}, controlador {driver}, VRAM en uso {int(used)}/{int(total)} MiB. No confirma el uso de CUDA.'


def equipment():
    if WIN:
        build = sys.getwindowsversion().build
        system, expected = f'Windows, compilación {build}', build >= 22000 and sys.getwindowsversion().major == 10
    elif LINUX:
        details = platform.freedesktop_os_release()
        system = details.get('PRETTY_NAME', 'Linux')
        expected = system.startswith('Ubuntu 22.04.5')
    else:
        system, expected = platform.system(), False
    result('OK' if expected else 'AVISO', 'Sistema', system + ' · ' + platform.machine() +
           ('' if expected else ' · Fuera del perfil de referencia del aula.'))
    disk = shutil.disk_usage(Path.home()).free / (2**30)
    line(f'    Python {platform.python_version()} · {os.cpu_count()} procesadores lógicos · {disk:.1f} GiB libres en la carpeta personal.')
    if WIN:
        import ctypes
        # MEMORYSTATUSEX tiene dos DWORD y siete DWORDLONG.
        mem = (ctypes.c_ulonglong * 8)()
        mem[0] = ctypes.sizeof(mem)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
            line(f'    RAM física {mem[1]/2**30:.1f} GiB · disponible {mem[2]/2**30:.1f} GiB.')
    elif LINUX:
        vals = dict(re.findall(r'^(MemTotal|MemAvailable):\s+(\d+)', Path('/proc/meminfo').read_text(), re.M))
        line('    RAM física %.1f GiB · disponible %.1f GiB.' %
             (int(vals['MemTotal'])/2**20, int(vals['MemAvailable'])/2**20))
    return 'Consulta de recursos completada. Contrasta el espacio con la descarga elegida.'


def tk():
    code = ('import tkinter as t; from tkinter import ttk; import panel; '
            'r=t.Tk(); r.withdraw(); ttk.Treeview(r); r.update_idletasks(); r.destroy()')
    p = subprocess.run([sys.executable, '-E', '-s', '-B', '-c', code],
                       cwd=KIT, capture_output=True, timeout=15)
    need(p.returncode == 0, 'Abre una sesión gráfica. Revisa ' +
         ('python3-tk y el capítulo 2.' if LINUX else 'Python con Tcl/Tk.'))
    return 'Se creó y cerró una ventana de prueba del entorno gráfico.'


def tools():
    for binary in ('ngrok', 'lms'):
        fallback = Path.home()/'.lmstudio'/'bin'/('lms.exe' if WIN else 'lms')
        path = shutil.which(binary)
        if binary == 'lms' and not path and fallback.is_file():
            path = str(fallback)
        if not path:
            result('AVISO', binary, 'No encontrado. Solo para ' +
                   ('el túnel del capítulo 9.' if binary == 'ngrok' else 'el inicio automático del capítulo 11.'))
        elif binary == 'ngrok':
            def version():
                m = re.search(r'\b3\.\d+(?:\.\d+)?', output(path, 'version'))
                need(m, 'Comprueba que ngrok sea de la versión 3.')
                return m[0] + ' · No se abre ningún túnel.'
            attempt('ngrok', version, 'Revisa el capítulo 9.', 'AVISO')
        else:
            result('OK', 'lms', 'Ejecutable localizado. No se inicia el servidor.')


def listeners():
    ports = {8080: [], 8788: []}
    if WIN:
        cmd = ("$ErrorActionPreference='Stop'; Get-NetTCPConnection -State Listen | "
               "Where-Object { $_.LocalPort -in 8080,8788 } | "
               "ForEach-Object { Write-Output ($_.LocalAddress + ':' + $_.LocalPort) }")
        rows = output('powershell.exe', '-NoLogo', '-NoProfile', '-NonInteractive', '-Command', cmd).splitlines()
    elif LINUX:
        rows = [s.split()[3] for s in output('ss','-H','-ltn').splitlines() if len(s.split()) >= 5]
    else:
        raise Problem('Revisa manualmente los puertos con las instrucciones de tu sistema.')
    for address in rows:
        host, _, port = address.strip().rpartition(':')
        if port in ('8080','8788'):
            ports[int(port)].append(host.strip('[]'))
    for port, hosts in ports.items():
        if hosts:
            safe = all(h in (LOCAL,'::1') for h in hosts)
            result('OK' if safe else 'FALLO', f'Puerto {port}',
                   'Solo escucha en el propio equipo.' if safe else
                   'Escucha fuera de la dirección local. Detén el servicio y revisa la red antes de continuar.')
        else:
            line(f'    Puerto {port} sin escucha en este momento.')
    return ports


def request(target, path, body=None, token=None, timeout=8, origin=None, method=None):
    external = isinstance(target, str)
    if external:
        need(token is None, 'El diagnóstico nunca envía claves por Internet.')
        conn = http.client.HTTPSConnection(target, timeout=timeout)
    else:
        conn = http.client.HTTPConnection(LOCAL, target, timeout=timeout)
    headers = {'Content-Type':'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    if external:
        headers['ngrok-skip-browser-warning'] = '1'
    if origin:
        headers['Origin'] = origin
    if method == 'OPTIONS':
        headers.update({'Access-Control-Request-Method':'POST',
                        'Access-Control-Request-Headers':'authorization,content-type,ngrok-skip-browser-warning'})
    try:
        conn.request(method or ('POST' if body is not None else 'GET'), path,
                     None if body is None else json.dumps(body), headers)
        resp = conn.getresponse()
        data = resp.read(4*1024*1024)
        return resp.status, data, resp.headers
    finally:
        conn.close()


def lm(path='models', body=None):
    code, data, _ = request(8080, '/api/v1/'+path, body, os.getenv('LM_STUDIO_API_TOKEN'),
                         timeout=180 if body else 8)
    need(code != 401, 'Falta la clave interna de LM Studio. Sigue Ayuda sin desactivar la autenticación.')
    need(code == 200, f'HTTP {code}. Comprueba la API nativa de LM Studio y el puerto 8080.')
    return json.loads(data)


def model_list():
    models = lm()['models']
    need(isinstance(models,list),'Comprueba la API de LM Studio.')
    return [m for m in models if m.get('type','llm')=='llm' and
            re.fullmatch(r'[-A-Za-z0-9._/:+]{1,160}',m.get('key','')) and 'gemma' in m['key'].lower()]


def alias(m):
    key = m['key'].lower()
    if re.search(r'gemma[-_ ]?3[-_ ]?4b', key):
        return 'Gemma 3 4B'
    if re.search(r'gemma[-_ ]?4[-_ ]?26b', key):
        return 'Gemma 4 26B'
    return 'Otro Gemma'


def benchmark(model):
    instance = model['loaded_instances'][0]['id']
    speeds = []
    for i in range(4):
        body = dict(model=instance, input=BENCH if i else 'Di listo.', temperature=0.3,
                    max_output_tokens=128 if i else 15, store=False, stream=False, integrations=[])
        if 'off' in (model.get('capabilities',{}).get('reasoning') or {}).get('allowed_options',[]):
            body['reasoning']='off'
        response = lm('chat', body)
        if i:
            speed = float(response['stats']['tokens_per_second'])
            need(0 < speed < 1e6,'Estadística no disponible.')
            speeds.append(speed)
    return 'Tres rondas ' + ', '.join(f'{v:.2f}' for v in speeds) + f' · Mediana {statistics.median(speeds):.2f} tokens/s.'


def simulation():
    # PYTHONOPTIMIZE no debe anular los controles assert de ensayo.py.
    p = subprocess.run([sys.executable,'-E','-s','-B','-X','utf8','ensayo.py'],cwd=KIT,
                       timeout=90, capture_output=True)
    need(p.returncode == 0 and b'Ensayo superado' in p.stdout,
         'Repite ensayo.py en la carpeta extraída. Revisa Python, Node y los permisos.')
    return 'Dos modelos simulados, 401/401/200, aislamiento, adjunto, renovación, revocación y copia para Pages.'


def launcher():
    import lanzador
    with tempfile.TemporaryDirectory() as tmp:
        path = lanzador.generar(Path(tmp), sys.platform)
        suffix = '.cmd' if WIN else ('.sh' if LINUX else '.command')
        need(path.suffix == suffix and 'aula.py sesion' in path.read_text(encoding='utf-8'),
             'Revisa lanzador.py y la carpeta de la práctica.')
        if LINUX:
            output('bash','-n',str(path))
    return 'Lanzador ' + suffix + ' generado en una carpeta temporal. No se activa al iniciar sesión.'


@contextlib.contextmanager
def bridge(folder, keys):
    """Una pasarela del kit con estado efímero y puerto aleatorio de retorno local."""
    from motor import empaquetar, gestionar
    private = folder/'privado'
    private.mkdir(mode=0o700, exist_ok=True)
    token = secrets.token_hex(32)
    (private/'token.sha256').write_text(gestionar.fingerprint(token),encoding='ascii')
    (folder/'config.json').write_text(json.dumps({'models':keys,'origins':['http://127.0.0.1:8788']}),encoding='utf-8')
    data = empaquetar.bundle()
    old = b"server.listen(8788,'127.0.0.1',()=>console.log(identity))"
    need(data.count(old)==1, 'Cambió la pasarela. Actualiza el kit completo.')
    (folder/'prueba.mjs').write_bytes(data.replace(old,b"server.listen(0,'127.0.0.1',()=>console.log(server.address().port))"))
    proc = subprocess.Popen(['node',str(folder/'prueba.mjs')],cwd=folder,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        ready = queue.Queue()
        threading.Thread(target=lambda: ready.put(proc.stdout.readline()),daemon=True).start()
        port = int(ready.get(timeout=15))
        need(port not in (8080,8788), 'Puerto temporal inesperado. Repite la prueba.')
        yield port, token
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=6)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        proc.stdout.close()


def access(port,token,expected=None):
    inst = None
    for secret,status in [(None,401),(secrets.token_hex(32),401),(token,200)]:
        code,data,headers = request(port, MODELS, token=secret)
        current = headers.get('X-Gemma-Instance')
        need(current and code==status and (not inst or current==inst),
             f'Se esperaba HTTP {status} y se recibió {code}. Revisa la pasarela y el token de Gemma.')
        inst = current
    keys = [m['id'] for m in json.loads(data)['data']]
    need(keys and (not expected or keys==expected), 'La lista de modelos no coincide.')
    return keys


def answer(port,token,key):
    msg = 'Responde en español solo con el nombre de la capital de España.'
    body=dict(model=key,messages=[{'role':'user','content':msg}],max_tokens=256,temperature=0,stream=False)
    start=time.monotonic()
    code,data,_=request(port,'/v1/chat/completions',body,token,timeout=185)
    need(code==200, f'HTTP {code}. Revisa el modelo cargado y su identificador en LM Studio.')
    res=json.loads(data)
    need(res.get('model')==key and 'madrid' in res['choices'][0]['message']['content'].lower(),
         'La respuesta o el identificador no coincide con lo pedido. Prueba la misma pregunta en Chat.')
    return f'Respuesta con Madrid en {time.monotonic()-start:.1f} s.'


def vision(port, token, key):
    picture = 'data:image/jpeg;base64,'+base64.b64encode((KIT/'muestra-prueba.jpg').read_bytes()).decode('ascii')
    files = [dict(name='muestra.jpg',text='',images=[picture]),
             dict(name='notas.txt',text=(KIT/'notas.txt').read_text(encoding='utf-8'),images=[])]
    path='/v1/conversations/'+str(uuid.uuid4())
    body=dict(model=key,action='send',revision=0,files=files,
              text='Indica solo el color de la figura central y el número del pedido. Responde en español.')
    code,data,_=request(port,path,body,token,timeout=240)
    need(code==200,f'Adjuntos HTTP {code}. Comprueba que admite imágenes.')
    chat=json.loads(data)
    msg=chat['items'][-1]
    need(not msg.get('error') and re.search(r'\bazul\b',msg['content'],re.I) and re.search(r'\b6832\b',msg['content']),
         'No se recuperaron azul y 6832. Revisa el soporte de visión y repite el capítulo 8.')
    code,data,_=request(port,path,token=token)
    need(code==200 and json.loads(data)['items'][0]['files']==files,'No se recuperaron los adjuntos temporales.')
    return 'Imagen y texto reconocidos (azul, 6832). Adjuntos recuperados del historial temporal.'


def live_models(options, node_ok):
    try:
        items = model_list()
    except ConnectionRefusedError:
        result('PENDIENTE','LM Studio','Inicia el servidor en 127.0.0.1:8080 y carga Gemma. Capítulos 3 y 4.')
        return
    except Problem as e:
        result('FALLO','LM Studio',str(e))
        return
    except Exception:
        result('FALLO','LM Studio','No se obtuvo el inventario local. Revisa el puerto 8080 y la API nativa.')
        return
    result('OK','API de LM Studio',f'{len(items)} entradas de Gemma en el inventario.')
    active = [m for m in items if m.get('loaded_instances')]
    if len(items) > len(active):
        line(f'    {len(items)-len(active)} modelos descargados sin cargar, excluidos de la prueba real.')
    if not active:
        result('PENDIENTE','Inferencia','Carga una instancia de Gemma 3 4B o Gemma 4 26B y repite. No se cargan modelos automáticamente.')
        return
    keys = [m['key'] for m in active]
    if not node_ok:
        result('PENDIENTE','Prueba con el modelo','Instala Node.js 22 o superior y repite.')
        return
    with tempfile.TemporaryDirectory() as tmp, bridge(Path(tmp),keys) as (port,token):
        access(port,token,keys)
        status,html,_ = request(port,'/')
        need(status==200 and b'chat.js' in html and b'adjuntos.js' in html,'La web temporal no contiene los recursos del chat.')
        result('OK','Pasarela temporal','Web disponible y respuestas HTTP 401, 401 y 200.')
        photos = 0
        for i,m in enumerate(active,1):
            title = f'Modelo {i} · '+alias(m)
            instances = m['loaded_instances']
            if len(instances)!=1 or instances[0].get('id')!=m['key']:
                result('PENDIENTE',title,'Hay varias instancias o un identificador personalizado. Deja una instancia con el nombre predeterminado.')
                continue
            ctx = instances[0].get('config',{}).get('context_length')
            maximum = m.get('max_context_length')
            fmt = lambda x: str(x) if type(x)==int else 'sin dato'
            line(f'    {title} · contexto cargado {fmt(ctx)} · máximo {fmt(maximum)}. Generando…')
            if alias(m)=='Otro Gemma':
                result('AVISO',title,'Variante diferente a las dos de referencia.')
            if not attempt(title+' · texto',lambda:answer(port,token,m['key']),'Comprueba Chat y el identificador de LM Studio.'):
                continue
            if (m.get('capabilities') or {}).get('vision'):
                photos += 1
                line('    Analizando los adjuntos de ejemplo…')
                attempt(title+' · visión',lambda:vision(port,token,m['key']),'Comprueba la visión en LM Studio.')
            if options.medir:
                line('    Calentamiento y tres generaciones de hasta 128 tokens…')
                attempt(title+' · velocidad',lambda:benchmark(m),'Revisa las estadísticas de la API nativa.')
        if not photos:
            result('PENDIENTE','Imagen y documento','Carga un Gemma con visión y repite la prueba del capítulo 8.')


def deployed(options):
    cfg = json.loads((Path.home()/'.gemma-aula'/'config.json').read_bytes())
    status,_,headers = request(8788,MODELS)
    ident = headers.get('X-Gemma-Instance','')
    need(status==401 and re.fullmatch('[a-f0-9]{32}',ident),
         'La pasarela en 8788 debe devolver 401 sin token. Consulta el capítulo 6.')
    status,_,headers=request(8788,MODELS,token=secrets.token_hex(32))
    need(status==401 and headers.get('X-Gemma-Instance')==ident,'La pasarela no rechazó la clave aleatoria o cambió de instancia.')
    result('OK','Servicio instalado','Rechaza las peticiones sin clave y con una clave aleatoria.')
    if options.servicio:
        def personal():
            need(sys.stdin.isatty(),'Utiliza una consola interactiva para proteger la entrada de la clave.')
            with warnings.catch_warnings():
                warnings.simplefilter('error', getpass.GetPassWarning)
                token=getpass.getpass('Token de Gemma de este equipo (oculto, solo se usa en local) > ').strip()
            need(re.fullmatch('[0-9a-f]{64}',token),'Formato incorrecto. Usa el token del chat, no el de ngrok.')
            keys=access(8788,token,cfg['models'])
            return f'HTTP 200 con el token correcto. Lista de {len(keys)} modelos coincidente.'
        attempt('Token de la instalación',personal,'Repite con el token de Gemma.')
    if not options.internet:
        return
    tunnel=cfg.get('tunnel','')
    need(re.fullmatch(r'https://[a-z0-9][-a-z0-9]{0,62}\.ngrok(?:-free)?\.(?:dev|app)',tunnel),
         'Falta el dominio de ngrok del kit. Consulta el capítulo 9.')
    target=tunnel[8:]
    status,_,h=request(target,MODELS,timeout=18)
    need(status==401 and h.get('X-Gemma-Instance')==ident,'El dominio no devuelve el mismo 401 y la misma instancia local. Revisa el túnel.')
    result('OK','HTTPS de ngrok','El dominio configurado responde 401 desde la misma pasarela local. Sin enviar claves.')
    origin=cfg.get('pages','')
    if not origin:
        result('PENDIENTE','GitHub Pages','Falta el origen en la configuración. Capítulo 10.')
        return
    need(re.fullmatch(r'https://[a-z0-9][-a-z0-9]{0,38}\.github\.io',origin),'Comprueba el usuario de Pages.')
    status,_,h=request(target,'/v1/chat/completions',origin=origin,method='OPTIONS',timeout=18)
    allow=h.get('Access-Control-Allow-Headers','').lower()
    need(status==204 and h.get('Access-Control-Allow-Origin')==origin and h.get('X-Gemma-Instance')==ident
         and 'authorization' in allow and 'POST' in h.get('Access-Control-Allow-Methods',''),
         'El origen de Pages no está autorizado. Revisa vincular y reinicia el túnel.')
    site='/'+options.repo+'/'
    status,html,_=request(origin[8:],site,timeout=18)
    need(status==200 and b'chat.js' in html, 'Página no encontrada. Si cambiaste el nombre, usa --repo NOMBRE.')
    status,js,_=request(origin[8:],site+'chat.js',timeout=18)
    need(status==200 and (tunnel+'/v1/').encode() in js, 'La interfaz publicada no apunta al dominio configurado. Regenera publica.')
    result('OK','GitHub Pages','Página, destino de chat.js y permiso CORS verificados desde este portátil.')


def main():
    parser=argparse.ArgumentParser(description='Comprueba Gemma Aula sin instalar programas ni modificar el servicio.')
    parser.add_argument('--equipo', action='store_true',help='Solo preparación y simulación sin inferencia.')
    parser.add_argument('--medir',action='store_true',help='Añade el rendimiento de cada Gemma cargado.')
    parser.add_argument('--servicio',action='store_true',help='Valida el token en la pasarela instalada, solo en 127.0.0.1.')
    parser.add_argument('--internet',action='store_true',help='Consulta el túnel existente y Pages sin enviar claves.')
    parser.add_argument('--repo',default='gemma-chat',help='Nombre del repositorio de la interfaz del alumno.')
    parser.add_argument('--id',default='',help='Código del equipo, por ejemplo PC-03. Sin datos personales.')
    args=parser.parse_args()
    if args.equipo and (args.medir or args.servicio or args.internet):
        parser.error('--equipo solo se combina con --id.')
    if not re.fullmatch(r'[A-Za-z0-9_-]{0,20}',args.id) or not re.fullmatch(r'[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,99}',args.repo):
        parser.error('Usa un código o nombre sencillo sin espacios ni rutas.')
    if sys.version_info<(3,10) or (not WIN and os.getuid()==0):
        parser.error('Utiliza Python 3.10 o posterior desde una cuenta normal sin sudo.')
    REPORT.clear()
    COUNTS.clear()
    start=datetime.datetime.now().astimezone()
    tag=args.id or 'aula'
    os.umask(0o077)
    line(f'GEMMA AULA · {tag} · {start.isoformat(timespec="seconds")}')
    line('Alcance · '+('equipo y simulación' if args.equipo else 'equipo, simulación y modelos cargados')+
         (' + velocidad' if args.medir else '')+(' + servicio' if args.servicio else '')+(' + HTTPS y Pages' if args.internet else ''))
    line('\n01–02 · Entorno')
    attempt('Recursos',equipment,SHOW,'AVISO')
    js=attempt('Node.js',node,'Instala la versión LTS 22 o superior. Revisa PATH.')
    attempt('Ventana Tk',tk,'Revisa el instalador de Python y la sesión gráfica.')
    attempt('NVIDIA',graphics,'Sin datos de NVIDIA. Puedes usar CPU. Revisa el controlador con el docente.','AVISO')
    tools()
    line('\n06–11 · Ensayo aislado, sin publicar ni tocar el historial del alumno')
    if js:
        attempt('Ensayo del kit',simulation,SHOW)
    else:
        result('PENDIENTE','Ensayo del kit','Se requiere Node.js.')
    attempt('Inicio automático',launcher,'Revisa el capítulo 11 y el kit completo.')
    if not args.equipo:
        line('\n03–08 · Prueba real en el equipo, sin cambiar el contexto')
        try:
            bindings=listeners()
        except Exception:
            bindings={}
            result('AVISO','Puertos','No se pudo verificar el alcance. Comprueba los puertos manualmente en el capítulo 4.')
        def safe(port):
            return all(h in (LOCAL,'::1') for h in bindings.get(port,[]))
        if safe(8080):
            try:
                live_models(args,js)
            except Exception as exc:
                result('FALLO','Integración con Gemma',str(exc) if isinstance(exc,Problem) else
                       type(exc).__name__+'. Revisa la carga del modelo, Node y los permisos del kit.')
        else:
            result('PENDIENTE','Inferencia','Corrige antes el puerto 8080.')
        if args.servicio or args.internet:
            line('\n06 y 09–10 · Instalación existente')
            if safe(8788):
                try:
                    deployed(args)
                except Exception as exc:
                    result('FALLO','Servicio instalado',str(exc) if isinstance(exc,Problem) else
                           type(exc).__name__+'. Revisa la configuración y si servir o internet están en marcha.')
            else:
                result('PENDIENTE','Servicio instalado','Corrige antes el puerto 8788.')
    line('\n12 · Revisión manual en clase')
    line('Verifica el uso efectivo de GPU, la calidad en español, los PDF en el navegador y el panel con Azul y Verde.')
    line('Con permiso, prueba el móvil con datos, los dos accesos y el reinicio. Retira los accesos temporales.')
    line('Solo se evalúan las pruebas indicadas arriba. Las opcionales no solicitadas quedan sin evaluar.')
    rc = 1 if COUNTS['FALLO'] else (2 if COUNTS['PENDIENTE'] else 0)
    label = ('FALLOS' if rc==1 else 'INCOMPLETO' if rc==2 else
             'PRUEBAS SOLICITADAS SUPERADAS'+(' CON AVISOS' if COUNTS['AVISO'] else ''))
    line('\n'+label+' · '+' · '.join(f'{k} {COUNTS[k]}' for k in ('OK','AVISO','PENDIENTE','FALLO')))
    name=f'Gemma-{tag}-{start:%Y%m%d-%H%M%S}-{secrets.token_hex(2)}.txt'
    for folder in (Path.home()/'Gemma-Informes', KIT/'informes'):
        try:
            folder.mkdir(mode=0o700,exist_ok=True)
            with (folder/name).open('x',encoding='utf-8-sig') as out:
                out.write('\n'.join(REPORT)+'\n')
            print('\nInforme guardado en',folder/name)
            return rc
        except OSError:
            continue
    print('No se pudo guardar el informe. Comprueba los permisos y conserva el resumen de pantalla.')
    return 1


if __name__=='__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit('Comprobación cancelada.')
