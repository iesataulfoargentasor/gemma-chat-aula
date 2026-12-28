"""USB de aula · Python 3.9+ para preparar, 3.10+ para los portátiles.
Los pesos solo se descargan en la opción preparar. Nunca se ejecutan desde el USB.
"""
from pathlib import Path
import hashlib
import http.client
from html.parser import HTMLParser
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
import zipfile

BASE = Path(__file__).resolve().parent
KITS = {}  # El generador incorpora aquí las huellas de los dos ZIP internos.
GIB = 1024**3
BLOCK = 4*1024**2
# Revisión, nombre, bytes y SHA-256 publicados por el repositorio de cada modelo.
# Primero los proyectores para que LM Studio descubra el GGUF con visión.
MODELS = {
    'gemma-3-4B-it-qat-GGUF': ('34701dc3de023d018ac5cc78e8b1af773cdf9936', (
        ('mmproj-model-f16.gguf',851251104,'8C0FB064B019A6972856AAAE2C7E4792858AF3CA4561BE2DBF649123BA6C40CB'),
        ('gemma-3-4B-it-QAT-Q4_0.gguf',2363511904,'89C167FC6DBE8E6A2E668B87B5789171A3E378E1914CB1580FB5317DB82BE46A'))),
    'gemma-4-26B-A4B-it-QAT-GGUF': ('0100791afcfc646ad7243c5443d53870e63f0976', (
        ('mmproj-gemma-4-26B-A4B-it-QAT-BF16.gguf',1194827840,'06429FA96309E7CF25D627F09F10EEE06BD74858F723E06AD09FB66D101597FD'),
        ('gemma-4-26B-A4B-it-QAT-Q4_0.gguf',14439363264,'A586DAC572E606B1F2AD0011F7465AA1DFFDB0F6516C5B5809FAB35857865389'))),
}
NOTICE = ('Gemma is provided under and subject to the Gemma Terms of Use found at gemma.ai/resources/terms\n'
          'El uso de Gemma 3 está sujeto a las restricciones de la sección 3.2 de sus condiciones.\n'
          'Consulta también https://ai.google.dev/gemma/prohibited_use_policy y la ficha de cada variante.\n'
          'Gemma 4 · Apache License 2.0. Copias de lmstudio-community sin modificaciones del kit.\n')
DOCS = ['Notice.txt','Gemma-Terms.txt','Apache-2.0.txt']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def entries():
    for repo,(revision,files) in MODELS.items():
        for name,size,digest in files:
            url = f'https://huggingface.co/lmstudio-community/{repo}/resolve/{revision}/{name}'
            yield Path('lmstudio-community')/repo/name, size, digest, url


def validate(path, size, expected):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size==size,
            f'Falta el fichero o el tamaño no coincide · {path}')
    print('Verificando SHA-256 ·',path.name,flush=True)
    hasher = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(BLOCK),b''):
            hasher.update(chunk)
    require(hasher.hexdigest().upper()==expected.upper(),
            f'La huella no coincide · {path}. Aparta solo este archivo y repite. No se ha sustituido.')


def safe(root, rel):
    root = root.resolve()
    target = root/rel
    require(root in target.resolve().parents and not target.is_symlink(),
            f'La ruta sale de la carpeta esperada o es un enlace · {rel}')
    return target


def partial(path):
    part = path.with_name(path.name+'.part')
    require(not part.is_symlink() and (not part.exists() or part.is_file()),'Revisa '+str(part))
    return part


def publish(part, dest):
    require(not dest.exists() and not dest.is_symlink(), 'El destino ya existe · '+str(dest))
    part.rename(dest)


def filesystem(path):
    if os.name=='nt':
        import ctypes
        buf = ctypes.create_unicode_buffer(256)
        if ctypes.windll.kernel32.GetVolumeInformationW(str(path.anchor),None,0,None,None,None,buf,256):
            return buf.value.lower()
    elif sys.platform=='darwin':
        import plistlib
        while not os.path.ismount(path):
            path = path.parent
        out = subprocess.check_output(['diskutil','info','-plist',str(path)],stderr=subprocess.DEVNULL)
        return plistlib.loads(out).get('FilesystemType','').lower()
    else:
        return subprocess.check_output(['stat','-f','-c','%T',str(path)],text=True).strip().lower()
    return ''


class HTTPS(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require(newurl.startswith('https://'),'Se ha rechazado una redirección sin HTTPS.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def fetch(url, headers=None):
    req = urllib.request.Request(url,headers={'User-Agent':'Gemma-Aula-USB/1.0',**(headers or {})})
    return urllib.request.build_opener(HTTPS()).open(req,timeout=90)


def receive(url, part, size):
    start = part.stat().st_size if part.exists() else 0
    require(start<=size, 'El parcial es demasiado grande. Aparta '+str(part))
    if start==size:
        return
    headers = {'Range':f'bytes={start}-'} if start else {}
    with fetch(url+f'?download=true&position={start}',headers) as response:
        if response.status==206:
            require(response.headers.get('Content-Range')==f'bytes {start}-{size-1}/{size}',
                    'El servidor devolvió un tramo inesperado. Se conserva el parcial.')
        else:
            require(response.status==200 and start==0,
                    'El servidor no reanudó la descarga. No se han mezclado los datos. Repite más tarde.')
        require(int(response.headers.get('Content-Length',size-start))==size-start,
                'Tamaño de descarga inesperado. Revisa la conexión.')
        with part.open('ab' if start else 'xb') as out:
            transfer(response,out,start,size)


def transfer(source, out, pos, size):
    last = -1
    while pos < size:
        chunk = source.read(min(BLOCK,size-pos))
        if not chunk:
            raise OSError('Transferencia interrumpida. Puedes repetirla.')
        out.write(chunk)
        pos += len(chunk)
        if pos*20//size > last:
            last = pos*20//size
            print(f'  {pos*100//size}% · {pos/1e9:.2f} de {size/1e9:.2f} GB',flush=True)
    out.flush()
    os.fsync(out.fileno())


def download(url, dest, size, digest):
    if dest.exists():
        validate(dest,size,digest)
        return
    dest.parent.mkdir(parents=True,exist_ok=True)
    part = partial(dest)
    print('Descarga ·',dest.name,flush=True)
    for attempt in range(4):
        try:
            receive(url,part,size)
            break
        except (OSError,http.client.HTTPException) as exc:
            if attempt==3:
                raise ValueError(f'Descarga interrumpida ({type(exc).__name__}). Revisa conexión y espacio. Repite la opción 1.') from exc
            print('Conexión interrumpida. Reintentando…',flush=True)
            time.sleep(2**(attempt+1))
    validate(part,size,digest)
    publish(part,dest)


class Agreement(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.text = []

    def handle_starttag(self,tag,attrs):
        if tag=='article':
            self.active = True
        if self.active and tag in ('p','li','h1','h2','h3','h4','br'):
            self.text.append('\n')
        if self.active and tag=='a':
            href = dict(attrs).get('href','')
            if href.startswith('https://'):
                self.text.append(' '+href+' ')

    def handle_endtag(self,tag):
        if tag=='article':
            self.active = False

    def handle_data(self,data):
        if self.active:
            self.text.append(data)


def terms(folder):
    for name,url in zip(DOCS,('','https://gemma.ai/resources/terms/',
                              'https://www.apache.org/licenses/LICENSE-2.0.txt')):
        path = safe(folder,name)
        if path.is_file() and path.stat().st_size:
            continue
        text = NOTICE
        if url:
            with fetch(url) as response:
                text = response.read(2*1024*1024).decode('utf-8')
            if name=='Gemma-Terms.txt':
                parser = Agreement()
                parser.feed(text)
                text = ''.join(parser.text)
                require('Distribution and Redistribution' in text and '3.2' in text and len(text)>5000,
                        'No se pudo guardar la copia de las condiciones de Gemma. Revisa la página oficial.')
            else:
                require('Apache License' in text and len(text)>9000,'No se pudo obtener Apache 2.0.')
            text = url+'\n'+text
        with path.open('x',encoding='utf-8') as out:
            out.write(text)


def prepare(base):
    try:
        fmt = filesystem(base)
    except (OSError,subprocess.SubprocessError):
        fmt = ''
    require(fmt not in ('msdos','msdosfs','fat','fat32','vfat'),
            'FAT32 no admite el archivo de 14,44 GB. Usa otro USB en exFAT. No se ha formateado nada.')
    folder = safe(base,'Modelos')
    remaining = 0
    for rel,size,_,_ in entries():
        dest = safe(folder,rel)
        if not dest.exists():
            part = partial(dest)
            remaining += max(0,size-(part.stat().st_size if part.exists() else 0))
    require(shutil.disk_usage(base).free >= remaining+256*1024**2,
            f'Falta espacio. Se necesitan {remaining/1e9:.2f} GB más un pequeño margen.')
    folder.mkdir(exist_ok=True)
    terms(folder)
    for rel,size,digest,url in entries():
        download(url,safe(folder,rel),size,digest)
    print('[OK] USB preparado. Expúlsalo de forma segura antes de retirarlo.')


def check_source(base, full=False):
    folder = safe(base,'Modelos')
    for name in DOCS:
        path = safe(folder,name)
        require(path.is_file() and 0<path.stat().st_size<2*1024**2,'Faltan los avisos. Repite la preparación del USB.')
    for rel,size,digest,_ in entries():
        src = safe(folder,rel)
        require(src.is_file() and src.stat().st_size==size,'USB incompleto. Repite la preparación · '+rel.name)
        if full:
            validate(src,size,digest)
    return folder


def copy_models(base, target):
    folder = check_source(base)
    target = target.resolve()
    require(target!=base and base not in target.parents,'La biblioteca de LM Studio debe quedar fuera del USB.')
    target.mkdir(parents=True,exist_ok=True)
    jobs = []
    remaining = 0
    for rel,size,digest,_ in entries():
        src = safe(folder,rel)
        dest = safe(target,rel)
        require(src.resolve()!=dest.resolve(),'El destino coincide con el origen.')
        if dest.exists():
            validate(dest,size,digest)
            continue
        part = partial(dest)
        pos = part.stat().st_size if part.exists() else 0
        require(pos<=size,'Revisa el parcial local · '+str(part))
        remaining += size-pos
        jobs.append((src,dest,size,digest,pos))
    require(shutil.disk_usage(target).free >= remaining+5*GIB,
            f'Libera espacio en la biblioteca local. Faltan por copiar {remaining/1e9:.2f} GB y se reservan 5 GiB.')
    for src,dest,size,digest,pos in jobs:
        dest.parent.mkdir(parents=True,exist_ok=True)
        part = partial(dest)
        print('Copiando al portátil ·',dest.name,flush=True)
        with src.open('rb') as source, part.open('ab' if part.exists() else 'xb') as out:
            source.seek(pos)
            transfer(source,out,pos,size)
        validate(part,size,digest)
        publish(part,dest)
    print('[OK] Los dos modelos y los dos proyectores están verificados en el portátil.')


def extract(base,platform):
    name = f'gemma-aula-{platform}.zip'
    path = safe(base,Path('kits')/name)
    require(name in KITS and path.is_file(),'Extrae el ZIP universal completo en el USB.')
    validate(path,path.stat().st_size,KITS[name])
    folder = Path(tempfile.mkdtemp(prefix='Gemma-Aula-USB-',dir=Path.home()))
    with zipfile.ZipFile(path) as kit:
        kit.extractall(folder)
    kit = folder/'gemma-aula'
    for name in DOCS:
        shutil.copyfile(safe(base/'Modelos',name),kit/name)
    return kit


def install(base):
    require(sys.platform in ('win32','linux'),'Esta opción se usa en Windows 11 o Ubuntu 22.04.5.')
    check_source(base)
    win = sys.platform=='win32'
    folder = extract(base,'win' if win else 'ubuntu')
    print('Kit local de la práctica ·',folder,flush=True)
    cmd = ['cmd.exe','/d','/c','Instalar-Windows.cmd','--usb'] if win else ['bash','Instalar-Ubuntu.sh','--usb']
    return subprocess.call(cmd,cwd=folder,env={**os.environ,'GEMMA_AULA_USB':str(base)})


def main():
    require(KITS,'Abre el menú en el ZIP universal gemma-aula-usb.zip, dentro de Gemma-USB.')
    require(os.name=='nt' or os.getuid()!=0,'Usa una cuenta normal sin sudo.')
    print('GEMMA AULA · USB compartido\nCarpeta seleccionada ·',BASE)
    print('1  Preparar o reanudar las descargas en esta carpeta (18,85 GB).')
    print('2  Instalar en este portátil desde el USB. Los programas y motores pueden necesitar Internet.')
    print('3  Verificar el USB sin descargar ni instalar.')
    option = input('Elige 1, 2 o 3. Intro para salir > ').strip()
    if option=='1':
        print('Confirma que esta carpeta está en el USB. No se formatea el dispositivo.')
        print('https://gemma.ai/resources/terms/ · https://www.apache.org/licenses/LICENSE-2.0')
        if input('¿Aceptas las condiciones y quieres preparar la carpeta indicada? [s/N] ').strip().lower()!='s':
            return 2
        prepare(BASE)
    elif option=='2':
        return install(BASE)
    elif option=='3':
        check_source(BASE,True)
        for name,digest in KITS.items():
            path = safe(BASE,Path('kits')/name)
            validate(path,path.stat().st_size,digest)
        print('[OK] USB verificado.')
    elif option:
        return 2
    return 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,EOFError,subprocess.SubprocessError,zipfile.BadZipFile,http.client.HTTPException) as error:
        sys.exit('[FALLO] '+str(error))
    except KeyboardInterrupt:
        sys.exit('Interrumpido. Vuelve a ejecutar el menú para continuar.')
