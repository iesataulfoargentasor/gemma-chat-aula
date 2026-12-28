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


# Herramientas x64. Tamaño exacto en bytes, SHA-256 y URL de versión fija.
# Ubuntu Desktop 22.04.5 amd64, Python de la distribución. Windows 11 x64.
TOOLS = {
  "ubuntu/backend-llama.cpp-linux-x86_64-avx2-2.90.0.tar.gz": [
    13306529,
    "142B86428DEE8B28CC1343A4FE6FCE44AA911B693E34CDE5EA325C91C93E127A",
    "https://extensions.lmstudio.ai/backend-llama.cpp-linux-x86_64-avx2-2.90.0.tar.gz"
  ],
  "ubuntu/backend-llama.cpp-linux-x86_64-nvidia-cuda12-avx2-2.90.0.tar.gz": [
    192067358,
    "249BFBB180E956B19AE6F6229649A1D725B79E1B52D2BA52A08FEA2FE556606D",
    "https://extensions.lmstudio.ai/backend-llama.cpp-linux-x86_64-nvidia-cuda12-avx2-2.90.0.tar.gz"
  ],
  "ubuntu/blt.deb": [
    4838,
    "ACC26AEBC1458A6C3A8138A7DDFCFBBB3E505C2C2D5374D0A6C79FE8A0396009",
    "https://archive.ubuntu.com/ubuntu/pool/main/b/blt/blt_2.5.3+dfsg-4.1build2_amd64.deb"
  ],
  "ubuntu/curl.deb": [
    194088,
    "BB238DF83A7CE3A57E3754A39EC71DA172E5676EC520ECFBD08D6D6FECFB8F86",
    "https://archive.ubuntu.com/ubuntu/pool/main/c/curl/curl_7.81.0-1ubuntu1.33_amd64.deb"
  ],
  "ubuntu/libcurl4.deb": [
    293778,
    "74A259E6765BE6DDF6B56B81B2850000EDE99DCBAE346A59CCC625D636C6EDD0",
    "https://archive.ubuntu.com/ubuntu/pool/main/c/curl/libcurl4_7.81.0-1ubuntu1.33_amd64.deb"
  ],
  "ubuntu/libtcl8.6.deb": [
    989614,
    "5232B051F9DCD567648AB3061848329EF15CC3A8CB1E66732BE80F102DAD293C",
    "https://archive.ubuntu.com/ubuntu/pool/main/t/tcl8.6/libtcl8.6_8.6.12+dfsg-1build1_amd64.deb"
  ],
  "ubuntu/libtk8.6.deb": [
    783834,
    "FD394FE34BCE405D66079518F122917E434DC269315ED4125DC982D31A03684D",
    "https://archive.ubuntu.com/ubuntu/pool/main/t/tk8.6/libtk8.6_8.6.12-1build1_amd64.deb"
  ],
  "ubuntu/libxft2.deb": [
    41754,
    "2F1F300E21C97023E0A8418D68E5EBA095D2C5872CEAB740F5D70278D94284FD",
    "https://archive.ubuntu.com/ubuntu/pool/main/x/xft/libxft2_2.3.4-1_amd64.deb"
  ],
  "ubuntu/libxss1.deb": [
    8476,
    "9C7DE4BBE5EBBAE7E351AC31683E56320066E569F18F77B2D7A4A5A5454E7C8F",
    "https://archive.ubuntu.com/ubuntu/pool/main/libx/libxss/libxss1_1.2.3-1build2_amd64.deb"
  ],
  "ubuntu/lm-studio.deb": [
    863815320,
    "7E8B0BF37AD0446F4CCDD358E3A08DA3D071C940C3FDB58F7B9A7D2D734391B8",
    "https://installers.lmstudio.ai/linux/x64/0.4.32-3/LM-Studio-0.4.32-3-x64.deb"
  ],
  "ubuntu/ngrok.deb": [
    8805584,
    "42C314CC8F64977496F4100FA0F756E2A8C4BDFF883963DCF3317D17DE460623",
    "https://ngrok-agent.s3.amazonaws.com/pool/main/n/ngrok/ngrok_3.39.17-0_amd64.deb"
  ],
  "ubuntu/node-linux.tar.xz": [
    32331820,
    "E18F625C59096773A08EABC889E41A9B44A265478CA3AD36441B66F8216DDE17",
    "https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz"
  ],
  "ubuntu/python3-tk.deb": [
    109966,
    "15C81265559A1E7C162F4422CE74EC2E2CFE170BEDEBAE25764E859E5468C80A",
    "https://archive.ubuntu.com/ubuntu/pool/main/p/python3-stdlib-extensions/python3-tk_3.10.8-1~22.04_amd64.deb"
  ],
  "ubuntu/tk8.6-blt2.5.deb": [
    642624,
    "F1E9D9955FD9AA89BAB2A58C1F9D7F482A1EB17585E47F94CF8E1080B255B2C8",
    "https://archive.ubuntu.com/ubuntu/pool/main/b/blt/tk8.6-blt2.5_2.5.3+dfsg-4.1build2_amd64.deb"
  ],
  "ubuntu/vendor-linux-llama-cuda12-vendor-v1.tar.gz": [
    596213933,
    "6577E70FD368C750BAFDB90C287F3D30BB5939791114DCA54FA669C0C4F0C42B",
    "https://extensions.lmstudio.ai/vendor-linux-llama-cuda12-vendor-v1.tar.gz"
  ],
  "win/LM-Studio.exe": [
    674773008,
    "5C6A1F4F3E0EB59F00665C698F6D981C7048A304C0C2940A93C2D8DBBCDFC05A",
    "https://installers.lmstudio.ai/win32/x64/0.4.32-3/LM-Studio-0.4.32-3-x64.exe"
  ],
  "win/VC_redist.x64.exe": [
    25635768,
    "CC0FF0EB1DC3F5188AE6300FAEF32BF5BEEBA4BDD6E8E445A9184072096B713B",
    "https://download.visualstudio.microsoft.com/download/pr/ced55bd0-7b56-4221-832d-ba87f2f40e8c/CC0FF0EB1DC3F5188AE6300FAEF32BF5BEEBA4BDD6E8E445A9184072096B713B/VC_redist.x64.exe"
  ],
  "win/backend-llama.cpp-win-x86_64-avx2-2.90.0.tar.gz": [
    9019399,
    "FCABE3757FDDAFE9F659883773A5D50CA6DC093803AFD9BA60D0B7F7AC1EC784",
    "https://extensions.lmstudio.ai/backend-llama.cpp-win-x86_64-avx2-2.90.0.tar.gz"
  ],
  "win/backend-llama.cpp-win-x86_64-nvidia-cuda12-avx2-2.90.0.tar.gz": [
    187789380,
    "D5110B1EE23EDC8F94479F970734F5791C1FB16CD403384071991987D80EDE3D",
    "https://extensions.lmstudio.ai/backend-llama.cpp-win-x86_64-nvidia-cuda12-avx2-2.90.0.tar.gz"
  ],
  "win/ngrok.zip": [
    12326476,
    "B0D75FEDE4C1FA52BFE0B258B7D86ED0A950D3579F5F4BC9D920FEE7A6CB0FF7",
    "https://bin.ngrok.com/a/bUMDy4i8irm/ngrok-v3-3.39.17-windows-amd64.zip"
  ],
  "win/node.exe": [
    91081032,
    "48D1892809AC34D21AED7B21B3FBF6D6A4273B34A6637215E02F2D8FCEFCB38E",
    "https://nodejs.org/dist/v24.24.0/win-x64/node.exe"
  ],
  "win/python.exe": [
    33396784,
    "6151191BC5710E215E92EDD214056313415330105E563C8028B78054539DABAE",
    "https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe"
  ],
  "win/vendor-win-llama-cuda12-vendor-v2.tar.gz": [
    569001724,
    "75C1B2AD55735F6824B3FF182EC1315EAB7533908D953F6C6E43C1B48E26654B",
    "https://extensions.lmstudio.ai/vendor-win-llama-cuda12-vendor-v2.tar.gz"
  ]
}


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
    if url.startswith('https://huggingface.co/'):
        url += f'?download=true&position={start}'
    with fetch(url,headers) as response:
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
                raise ValueError(f'Descarga interrumpida ({type(exc).__name__}). Revisa conexión y espacio. Repite la opción de preparación.') from exc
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


def software(base, platform=None, *, get=False):
    paths = {}
    pending = []
    remaining = 0
    for rel,(size,digest,url) in TOOLS.items():
        if platform and not rel.startswith(platform+'/'):
            continue
        dest = safe(base,Path('Herramientas')/rel)
        if dest.exists() or not get:
            validate(dest,size,digest)
        else:
            part = partial(dest)
            remaining += max(0,size-(part.stat().st_size if part.exists() else 0))
            pending.append((url,dest,size,digest))
        paths[rel] = dest
    if pending:
        require(shutil.disk_usage(base).free >= remaining+256*1024**2,
                f'Se necesitan {remaining/1e9:.2f} GB y un margen para las herramientas.')
        for args in pending:
            download(*args)
    print(f'[OK] {len(paths)} archivos de programas y motores verificados.')
    return paths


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
    print('[OK] Modelos y proyectores verificados.')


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
    if (base/'LEEME.txt').is_file():
        shutil.copyfile(safe(base,'LEEME.txt'),kit/'LEEME-USB.txt')
    (kit/'SIN-RED').touch()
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
    print('1  Preparar el USB completo con Internet (22,2 GB). Reutiliza archivos verificados.')
    print('2  Instalar SIN INTERNET en este portátil. Solo Windows 11 o Ubuntu 22.04.5 x64.')
    print('3  Verificar el USB sin descargar ni instalar.')
    print('4  Añadir o reparar solo las herramientas y motores de ambos sistemas (3,31 GB).')
    option = input('Elige 1, 2, 3 o 4. Intro para salir > ').strip()
    if option in ('1','4'):
        print('Confirma que esta carpeta está en el USB. No se formatea el dispositivo.')
        print('https://gemma.ai/resources/terms/ · https://www.apache.org/licenses/LICENSE-2.0')
        print('Revisa las licencias según LEEME.txt. Uso local en equipos autorizados.')
        if input('¿Aceptas las condiciones y quieres preparar la carpeta indicada? [s/N] ').strip().lower()!='s':
            return 2
        software(BASE,get=True)
        if option=='1':
            prepare(BASE)
        print('[OK] Descargas terminadas. Usa la opción 3 antes de ir al aula.')
    elif option=='2':
        return install(BASE)
    elif option=='3':
        software(BASE)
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
