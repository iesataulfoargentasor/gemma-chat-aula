"""Perfiles reproducibles para los Victus. No edita preferencias privadas de LM Studio."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

import comprobar as check
from comprobar import line, need, Problem

# Cada repositorio contiene una única cuantización y su proyector de visión.
REPOS = {
    '4b': ('gemma-3-4B-it-qat-GGUF', 3_214_763_008, 8192),
    '26b': ('gemma-4-26B-A4B-it-QAT-GGUF', 15_634_191_104, 4096),
}
GIB = 1024**3
LMS = None


def cli(*args, timeout=60, progress=False):
    p = subprocess.run([LMS, *args], stdin=subprocess.DEVNULL,
                       stdout=None if progress else subprocess.PIPE,
                       stderr=None if progress else subprocess.STDOUT,
                       timeout=timeout, encoding='utf-8', errors='replace')
    need(p.returncode == 0, 'No se completó lms ' + ' '.join(args[:2]) +
         '. Revisa LM Studio, los motores y la conexión.')
    return re.sub(r'\x1b\[[0-9;]*m', '', p.stdout or '').strip()


def data(*args):
    raw = cli(*args, '--json')
    # No interpretar avisos de la CLI como datos del inventario.
    for row in reversed(raw.splitlines()):
        if row.startswith(('[{', '{', '[]')):
            try:
                return json.loads(row)
            except ValueError:
                pass
    return json.loads(raw)


def locate():
    name = 'lms.exe' if check.WIN else 'lms'
    path = Path.home()/'.lmstudio'/'bin'/name
    return str(path) if path.is_file() else shutil.which(name)


def start_app(offline=False):
    global LMS
    LMS = locate()
    if offline and LMS:
        try:
            if data('daemon','status').get('status')!='running':
                LMS = None
        except Problem:
            LMS = None
    if not LMS:
        line('Primer inicio. Completa la bienvenida de LM Studio y omite otros modelos. Espero hasta 5 minutos.')
        if check.WIN:
            paths = [Path(os.environ['LOCALAPPDATA'])/'Programs', Path(os.environ['ProgramFiles']),
                     Path(os.environ['LOCALAPPDATA'])]
            apps = [p/'LM Studio'/'LM Studio.exe' for p in paths]
        else:
            apps = [Path(shutil.which('lm-studio') or '/opt/LM Studio/lm-studio'),
                    Path('/opt/LM-Studio/lm-studio')]
        app = next((p for p in apps if p.is_file()), None)
        if app:
            subprocess.Popen([str(app)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             stdin=subprocess.DEVNULL)
        else:
            line('Abre tú LM Studio desde el menú de aplicaciones sin cerrar esta ventana.')
        for _ in range(150):
            LMS = locate()
            if LMS:
                if not offline:
                    break
                try:
                    if data('daemon','status').get('status')=='running':
                        break
                except Problem:
                    pass
            time.sleep(2)
        need(LMS, 'No aparece lms. Abre LM Studio, termina la bienvenida y repite.')
    try:
        running = data('daemon','status').get('status') == 'running'
    except Problem:
        running = False
    if not running:
        need(not offline,'Abre LM Studio, completa la bienvenida y repite. No se descargará llmster.')
        cli('daemon','up',timeout=120)
    help_text = cli('load','--help')
    need(all(flag in help_text for flag in ('--parallel','--context-length','--estimate-only','--gpu')),
         'Actualiza LM Studio y su herramienta lms antes de continuar.')


def server():
    status = data('server','status')
    hosts = check.listeners()[8080]
    if status['running']:
        need(status.get('port') == 8080, 'LM Studio usa otro puerto. Detén su servidor en Developer y repite.')
    else:
        need(not hosts, 'El puerto 8080 está ocupado. Revisa qué aplicación lo usa.')
        cli('server','start','--bind','127.0.0.1','--port','8080')
        hosts = check.listeners()[8080]
    need('127.0.0.1' in hosts and set(hosts) <= {'127.0.0.1','::1'},
         'Revisa Developer. Desactiva Serve on Local Network y usa 127.0.0.1:8080.')
    _, _, headers = check.request(8080,'/api/v1/models',origin='https://aula.invalid')
    need(not headers.get('Access-Control-Allow-Origin'), 'Desactiva CORS en Developer y repite.')
    check.lm()
    line('[OK] API local de LM Studio en 127.0.0.1:8080.')


def ram():
    if check.WIN:
        import ctypes
        mem = (ctypes.c_ulonglong*8)()
        mem[0] = ctypes.sizeof(mem)
        need(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)),
             'No se pudo consultar la RAM.')
        return mem[2]/GIB
    values = Path('/proc/meminfo').read_text()
    return int(re.search(r'MemAvailable:\s+(\d+)', values)[1])/2**20


def vram():
    try:
        row = check.output('nvidia-smi','--query-gpu=memory.free',
                           '--format=csv,noheader,nounits').splitlines()[0]
        return int(row.strip())/1024
    except (OSError, ValueError, IndexError, Problem, subprocess.TimeoutExpired):
        return 0


def engines():
    rows = []
    for row in cli('runtime','ls').splitlines():
        bits = row.split()
        if bits and bits[0].startswith('llama.cpp-') and '@' in bits[0]:
            rows.append((bits[0].split('@')[0], '✓' in row or '✔' in row))
    return rows


def runtime(offline=False):
    # Se solicitan solo motores estables que lms considera compatibles.
    has_cuda = bool(vram())
    if has_cuda and offline:
        try:
            supported = re.search(r'CUDA Version:\s*(\d+)\.(\d+)',check.output('nvidia-smi'))
            if supported and tuple(map(int,supported.groups())) < (12,4):
                line('[AVISO] El controlador no anuncia CUDA 12.4. Se utilizará CPU.')
                has_cuda = False
        except (Problem,OSError,subprocess.TimeoutExpired):
            has_cuda = False
    for backend in (('cuda','cpu') if has_cuda else ('cpu',)):
        try:
            def matches():
                return [(alias,selected) for alias,selected in engines()
                        if (('cuda12' if offline else 'cuda') in alias if backend == 'cuda' else alias.endswith('x86_64-avx2'))]
            if not matches() and not offline:
                cli('runtime','get','llama.cpp:'+backend,'--channel','stable','-y',
                    timeout=1800,progress=True)
            available = matches()
            need(available,'Falta el motor compatible.')
            if not any(active for _,active in available):
                cli('runtime','select',available[0][0],'--latest')
            need(any(active for _,active in matches()), 'No se pudo seleccionar el motor.')
            line('[OK] Motor seleccionado en LM Studio · llama.cpp ' + backend.upper())
            return backend == 'cuda'
        except (Problem,subprocess.TimeoutExpired):
            if backend == 'cuda':
                line('[AVISO] CUDA no está disponible. Se intentará con CPU.')
    raise Problem('Revisa Runtimes de LM Studio. Instala y selecciona llama.cpp para tu equipo.')


def key_for(size, inventory):
    family = 'gemma34b' if size == '4b' else 'gemma426ba4b'
    keys = []
    for m in inventory:
        key = m.get('modelKey','')
        name = re.sub('[^a-z0-9]','',key.lower().split('/')[-1])
        if (not re.fullmatch(family+r'(?:it)?qat(?:q40)?(?:gguf)?',name) or m.get('format','').lower() != 'gguf'
                or (m.get('quantization') or {}).get('name','').lower() != 'q4_0'):
            continue
        need(re.fullmatch(r'[A-Za-z0-9][-A-Za-z0-9._/:+]{0,159}',key),
             'El nombre del modelo no es compatible con el kit.')
        need(m.get('vision'), 'Falta el proyector de visión de '+key+'. Completa el GGUF en Discover.')
        keys.append(key)
    need(len(keys)<=1,'Hay varias copias del mismo Gemma QAT. Revisa My Models antes de repetir.')
    return keys[0] if keys else None


def inventory():
    models = data('ls')
    return {size:key_for(size,models) for size in REPOS}


def download(size):
    repo, total, _ = REPOS[size]
    need(shutil.disk_usage(Path.home()).free > total+5*GIB,
         'Espacio insuficiente para '+size+'. Deja al menos 5 GiB libres además de la descarga.')
    line('Descargando desde lmstudio-community · '+repo+' · %.2f GB'%(total/1e9))
    cli('get','https://huggingface.co/lmstudio-community/'+repo,'--gguf','--yes',
        timeout=6*3600,progress=True)
    for _ in range(10):
        key = inventory()[size]
        if key:
            return key
        time.sleep(2)
    raise Problem('No aparece '+repo+' con Q4_0. Comprueba la variante en My Models y repite.')


def release(keys):
    loaded = data('ps')
    if not loaded:
        return
    need(len(loaded)==1, 'Hay varias instancias en memoria. Retíralas manualmente y repite.')
    m = loaded[0]
    key = m.get('identifier')
    need(key and key in keys.values() and m.get('modelKey') == key
         and m.get('status')=='idle' and m.get('queued')==0,
         'Hay otro modelo, una petición en curso o un identificador personalizado. No se ha retirado.')
    line('Retirando de memoria '+key+' para dejar sitio. Los archivos siguen en disco.')
    cli('unload',key,timeout=120)
    need(not data('ps'), 'Quedan modelos en memoria. Revisa la pestaña Developer.')


def estimate(text, resource):
    match = re.search(r'Estimated '+resource+r' Memory:\s*([\d.]+)\s*(MiB|GiB)',text,re.I)
    if match:
        return float(match[1])/(1024 if match[2].lower()=='mib' else 1)
    return None


def profiles(size, free):
    context = REPOS[size][2]
    # Se reserva margen para el escritorio y el proyector. Los porcentajes son
    # de capas, no de memoria. El estimador decide qué intentos son viables.
    ratios = ('max','0.75','0.5','0.25') if size=='4b' else ('0.25','0.20','0.15','0.10','0.05')
    if free > 1:
        for ratio in ratios:
            yield context,ratio
        if size=='4b':
            yield 4096,'0.5'
    yield 4096,'off'


def load(size,key,cuda):
    free = vram() if cuda else 0
    available = ram()
    line(f'{key} · RAM disponible {available:.1f} GiB · VRAM considerada {free:.1f} GiB.')
    for context,ratio in profiles(size,free):
        args = ('load',key,'--context-length',str(context),'--parallel','1','--gpu',ratio)
        try:
            text = cli(*args,'--estimate-only',timeout=90)
        except Problem:
            continue
        gpu = estimate(text,'GPU')
        total = estimate(text,'Total')
        if ratio!='off' and (not gpu or gpu > free-0.8):
            continue
        # Reserva para el sistema. No contar la VRAM como RAM disponible.
        if available < max(18 if size=='26b' else 6,(total or 0)+1.5):
            continue
        line(f'Cargando · contexto {context} · GPU {ratio} · una petición simultánea.')
        try:
            cli(*args,timeout=420)
        except Problem:
            need(not data('ps'), 'Revisa la instancia que quedó en memoria antes de repetir.')
            line('[AVISO] Falló la carga. Probando un reparto más conservador.')
            continue
        if ratio=='off':
            line('[AVISO] Carga por CPU. Comprueba el controlador, CUDA y la VRAM libre.')
        return context
    raise Problem('No se pudo cargar '+size+'. Cierra otras aplicaciones y revisa la RAM, el motor y sus límites.')


def verify(key,context):
    model = next((m for m in check.model_list() if m['key']==key),None)
    need(model and model.get('capabilities',{}).get('vision'), 'Revisa el modelo y su proyector de visión.')
    instances = model['loaded_instances']
    need(len(instances)==1 and instances[0]['id']==key, 'La instancia activa no coincide con '+key+'.')
    cfg = instances[0]['config']
    parallel = cfg.get('parallel')
    if parallel is None:
        parallel = next((p.get('parallel') for p in data('ps') if p.get('identifier')==key),None)
    need(cfg.get('context_length')==context and parallel==1,
         'El contexto o el paralelismo real no coincide con el perfil.')
    body = dict(model=key,input='Responde en español solo con el nombre de la capital de España.',
                temperature=0,max_output_tokens=128,stream=False,store=False,integrations=[])
    if 'off' in (model.get('capabilities',{}).get('reasoning') or {}).get('allowed_options',[]):
        body['reasoning']='off'
    response = check.lm('chat',body)
    answer = ' '.join(o.get('content','') for o in response['output'] if o.get('type')=='message')
    need(re.search(r'\bmadrid\b',answer,re.I),'Respuesta de prueba inesperada. Comprueba el chat en español.')
    line(f'[OK] {key} respondió Madrid · {context} tokens · paralelo 1 · visión anunciada.')


def usb_library(base):
    """Pregunta a lms por su biblioteca real sin mover los originales del USB."""
    import usb_gemma as usb
    try:
        folder = usb.check_source(base)
    except ValueError as exc:
        raise Problem(str(exc)) from exc
    sample = folder/next(usb.entries())[0]
    probe = 'gemma-aula-prueba-'+usb.uuid.uuid4().hex[:12]
    text = cli('import',str(sample),'--user-repo','lmstudio-community/'+probe,'--copy','--dry-run','-y')
    for row in text.splitlines():
        if row.startswith('Would copy the file to '):
            dest = Path(row[len('Would copy the file to '):].strip().strip('"'))
            if (dest.is_absolute() and dest.name==sample.name and dest.parent.name==probe
                    and dest.parent.parent.name=='lmstudio-community'):
                library = dest.parents[2].resolve()
                existing = next(p for p in (library,*library.parents) if p.is_dir())
                need(os.stat(base).st_dev != os.stat(existing).st_dev,
                     'La biblioteca debe estar en el disco del portátil. Comprueba la carpeta de modelos de LM Studio.')
                return library
    raise Problem('No se pudo identificar la biblioteca con lms import --dry-run. Actualiza LM Studio y repite.')


def from_usb():
    import usb_gemma as usb
    root = os.getenv('GEMMA_AULA_USB') or input('Ruta de la carpeta Gemma-USB > ').strip().strip('"')
    need(root,'Falta la carpeta Gemma-USB.')
    base = Path(root).expanduser().resolve()
    library = usb_library(base)
    line('Copiando desde USB a la biblioteca local de LM Studio. No se descargarán pesos de Internet.')
    try:
        usb.copy_models(base,library)
    except ValueError as exc:
        raise Problem(str(exc)) from exc
    line('[OK] Dos GGUF y sus proyectores comprobados por SHA-256.')
    for _ in range(20):
        try:
            keys = inventory()
            if all(keys.values()):
                return keys
        except Problem:
            pass  # El índice puede estar incorporando todavía el proyector.
        time.sleep(2)
    raise Problem('Archivos copiados. Reinicia LM Studio y repite la opción 2 para actualizar My Models. No se descargan pesos.')


def prepare(action):
    offline = action=='usb' or (Path(__file__).parent/'SIN-RED').exists()
    if offline and action=='preparar':
        action='usb'
    start_app(offline=offline)
    server()
    keys = from_usb() if action=='usb' else inventory()
    tasks = ['26b','4b'] if action in ('preparar','usb') else [action]
    if action not in ('preparar','usb'):
        need(keys[action], 'Falta el modelo. Ejecuta el instalador completo.')
    failed = []
    if action=='preparar':
        for size in ('4b','26b'):
            if keys[size]:
                line('[OK] Ya está en disco · '+keys[size])
                continue
            try:
                keys[size] = download(size)
            except (Problem,subprocess.TimeoutExpired) as exc:
                line('[FALLO] '+size+' · '+(str(exc) if isinstance(exc,Problem) else 'Tiempo de descarga agotado.'))
                failed.append(size)
    need(any(keys.values()), 'No se encontró ningún Gemma compatible. Revisa Discover.')
    release(keys)
    cuda = runtime(offline=offline)
    for i,size in enumerate(s for s in tasks if keys[s]):
        if i:
            release(keys)
        try:
            ctx = load(size,keys[size],cuda)
            verify(keys[size],ctx)
        except (Problem,OSError,subprocess.TimeoutExpired) as exc:
            line('[FALLO] '+size+' · '+(str(exc) if isinstance(exc,Problem) else type(exc).__name__))
            failed.append(size)
    need(not failed,'Revisa el perfil de '+', '.join(failed)+'. Los modelos descargados se conservan.')
    line('[OK] Modelo activo · '+keys[tasks[-1]]+' · servidor local preparado.')


def main():
    parser = argparse.ArgumentParser(description='Prepara los dos Gemma o cambia el modelo en memoria.')
    parser.add_argument('accion',choices=['preparar','usb','4b','26b'])
    args = parser.parse_args()
    if not (check.WIN or check.LINUX) or (check.LINUX and os.getuid()==0):
        parser.error('Usa Windows 11 o Ubuntu 22.04.5 desde una cuenta normal.')
    os.umask(0o077)
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    rc = 0
    try:
        prepare(args.accion)
    except KeyboardInterrupt:
        line('Operación interrumpida. Puedes repetirla cuando termine cualquier descarga pendiente.')
        rc = 2
    except Problem as exc:
        line('[FALLO] '+str(exc))
        rc = 1
    except (OSError,ValueError,TypeError,KeyError,AttributeError,EOFError,subprocess.TimeoutExpired) as exc:
        line('[FALLO] '+type(exc).__name__+'. Revisa la versión de LM Studio, lms y la conexión local.')
        rc = 1
    try:
        folder = Path.home()/'Gemma-Informes'
        folder.mkdir(exist_ok=True,mode=0o700)
        with (folder/f'Perfiles-{stamp}.txt').open('x',encoding='utf-8-sig') as file:
            file.write('\n'.join(check.REPORT)+'\n')
        print('Informe en',file.name)
    except OSError:
        print('[AVISO] No se pudo guardar el informe de perfiles.')
    return rc


if __name__ == '__main__':
    sys.exit(main())
