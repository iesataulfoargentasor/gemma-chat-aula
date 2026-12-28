"""Instalación local en Windows 11 y Ubuntu Desktop 22.04.5 x64. No resuelve paquetes en línea."""
from pathlib import Path
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

import usb_gemma as usb
from usb_gemma import require

KIT = Path(__file__).resolve().parent
WIN = sys.platform == 'win32'


def output(*args):
    try:
        p = subprocess.run(args,capture_output=True,encoding='utf-8',errors='replace',timeout=15)
        return p.stdout.strip() if p.returncode==0 else ''
    except (OSError,subprocess.TimeoutExpired):
        return ''


def node_ok():
    m = re.fullmatch(r'v(\d+)\.\d+\.\d+',output('node','--version'))
    return m and int(m[1])>=22


def write_once(path, stream, executable=False):
    """No sustituir binarios de otra instalación."""
    path.parent.mkdir(parents=True,exist_ok=True)
    require(not path.is_symlink(),'Revisa el enlace '+str(path))
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp)/path.name
        with staged.open('xb') as out:
            shutil.copyfileobj(stream,out,usb.BLOCK)
        if path.exists():
            require(path.is_file() and same(staged,path),'Hay otra versión en '+str(path)+'. Se conserva.')
        else:
            if executable:
                staged.chmod(0o755)
            staged.rename(path)


def same(a,b):
    if a.stat().st_size != b.stat().st_size:
        return False
    with a.open('rb') as left,b.open('rb') as right:
        for buf in iter(lambda:left.read(usb.BLOCK),b''):
            if buf!=right.read(len(buf)):
                return False
    return True


def unpack_flat(archive, dest):
    """Los motores fijados tienen una sola carpeta plana. Solo enlaces locales simples."""
    links = []
    with tarfile.open(archive,mode='r|gz') as tar:
        for member in tar:
            name = member.name
            require(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.+-]*',name),'Entrada inesperada en el motor.')
            if member.issym():
                require(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.+-]*',member.linkname),
                        'Enlace externo en el motor.')
                links.append((name,member.linkname))
                continue
            require(member.isfile(),'Tipo inesperado en el motor.')
            path = dest/name
            with tar.extractfile(member) as f,path.open('xb') as out:
                shutil.copyfileobj(f,out,1024*1024)
            if member.mode & 0o111:
                path.chmod(0o755)
    for name,target in links:
        require((dest/target).is_file() and not (dest/target).is_symlink(),'Enlace sin destino.')
        (dest/name).symlink_to(target)


def place_pack(archive,root):
    vendor = archive.name.startswith('vendor-')
    prefix = 'vendor-' if vendor else 'backend-'
    name = archive.name[len(prefix):-len('.tar.gz')]
    parent = root/'vendor' if vendor else root
    parent.mkdir(parents=True,exist_ok=True)
    dest = parent/name
    require(not dest.is_symlink(),'El destino del motor es un enlace. Revisa '+str(dest))
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        folder = Path(tmp)/'paquete'
        folder.mkdir()
        unpack_flat(archive,folder)
        if not vendor:
            info = json.loads((folder/'backend-manifest.json').read_bytes())
            require(info['name']+'-'+info['version']==name and info['engine']=='llama.cpp',
                    'El motor no coincide con su manifiesto.')
            for lib in info.get('vendor_lib_package_names',[]):
                require((root/'vendor'/lib).is_dir(),'Faltan bibliotecas de NVIDIA · '+lib)
            require((folder/info['engine_protocol_server']['executable_relative_path']).is_file(),
                    'Falta llama-server en el paquete.')
        if dest.exists():
            for src in folder.iterdir():
                dst = dest/src.name
                if src.is_symlink():
                    valid = dst.is_symlink() and os.readlink(src)==os.readlink(dst)
                else:
                    valid = dst.is_file() and not dst.is_symlink() and same(src,dst)
                require(valid,'El motor existente difiere del USB. Se conserva. Revisa '+str(dst))
        else:
            folder.rename(dest)
    print('[OK]',name,flush=True)


def engines(paths):
    root = Path.home()/'.lmstudio'/'extensions'/'backends'
    for prefix in ('vendor-','backend-'):
        for name,path in paths.items():
            if name.startswith(prefix):
                place_pack(path,root)


def linux_packages(paths):
    def installed(pkg):
        return output('dpkg-query','-W','-f=${Status}',pkg)=='install ok installed'
    selected = []
    for name,path in paths.items():
        if not name.endswith('.deb'):
            continue
        pkg = name[:-4]
        if pkg in ('libcurl4','curl'):
            continue
        if not installed(pkg) or (pkg=='ngrok' and not output('ngrok','version').startswith('ngrok version 3.')):
            selected.append(path)
    if not installed('curl'):
        selected.append(paths['curl.deb'])
        version = output('dpkg-deb','-f',str(paths['libcurl4.deb']),'Version')
        current = output('dpkg-query','-W','-f=${Version}','libcurl4')
        if current!=version:
            require(not current or subprocess.run(['dpkg','--compare-versions',current,'lt',version]).returncode==0,
                    'libcurl4 es más reciente que el paquete del USB. No se degradará el sistema.')
            selected.append(paths['libcurl4.deb'])
    return selected


def apt_local(paths):
    selected = linux_packages(paths)
    if not selected:
        return
    with tempfile.TemporaryDirectory(dir='/tmp',prefix='gemma-deb-') as tmp:
        local = Path(tmp)
        local.chmod(0o711)
        files = []
        for src in selected:
            dst = local/src.name
            shutil.copyfile(src,dst)
            dst.chmod(0o644)
            size,digest,_ = usb.TOOLS['ubuntu/'+src.name]
            usb.validate(dst,size,digest)
            require(output('dpkg-deb','-f',str(dst),'Package')==src.stem and
                    output('dpkg-deb','-f',str(dst),'Architecture') in ('amd64','all'),
                    'Paquete incorrecto · '+src.name)
            files.append(str(dst))
        # APT solo ve el estado de dpkg y los .deb verificados. No se actualizan listas.
        sources = local/'sin-fuentes.list'
        sources.touch(mode=0o644)
        args = ['apt-get','--no-download','--no-remove','--no-install-recommends',
                '-o','Dir::Etc::sourcelist='+str(sources),'-o','Dir::Etc::sourceparts=-',
                '-o','Dir::Cache::pkgcache=','-o','Dir::Cache::srcpkgcache=']
        subprocess.run(args+['--simulate','install',*files],check=True)
        subprocess.run(['sudo',*args,'-y','install',*files],check=True)


def ubuntu(paths):
    apt_local(paths)
    if not node_ok():
        folder = Path.home()/'node-aula'/'bin'
        with tarfile.open(paths['node-linux.tar.xz'],'r:xz') as tar:
            with tar.extractfile('node-v24.24.0-linux-x64/bin/node') as binary:
                write_once(folder/'node',binary,True)
        os.environ['PATH'] = str(folder)+os.pathsep+os.environ['PATH']
        line = '[ ! -x "$HOME/node-aula/bin/node" ] || export PATH="$HOME/node-aula/bin:$PATH" # Gemma Aula'
        rc = Path.home()/'.bashrc'
        if not rc.exists() or line not in rc.read_text(errors='replace').splitlines():
            with rc.open('a') as f:
                f.write('\n'+line+'\n')
    require(shutil.which('lm-studio') or Path('/opt/LM-Studio/lm-studio').is_file(),
            'No se localiza el ejecutable de LM Studio.')


def win_path(folder):
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,'Environment',0,winreg.KEY_READ|winreg.KEY_WRITE) as key:
        try:
            old,kind = winreg.QueryValueEx(key,'Path')
        except FileNotFoundError:
            old,kind = '',winreg.REG_EXPAND_SZ
        if str(folder).lower() not in [p.lower() for p in old.split(';')]:
            winreg.SetValueEx(key,'Path',0,kind,str(folder)+';'+old)
    os.environ['PATH'] = str(folder)+';'+os.environ['PATH']
    import ctypes
    ctypes.windll.user32.SendMessageTimeoutW(0xffff,0x1a,0,'Environment',2,1500,None)


def windows(paths):
    import winreg
    local = Path(os.environ['LOCALAPPDATA'])
    bin_dir = local/'Gemma-Aula'/'bin'
    vc = r'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64'
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,vc) as key:
            present = winreg.QueryValueEx(key,'Installed')[0]==1
    except FileNotFoundError:
        present = False
    if not present:
        cmd = "$p=Start-Process -FilePath $env:GEMMA_VC -ArgumentList '/install /passive /norestart' -Verb RunAs -Wait -PassThru -ErrorAction Stop; exit $p.ExitCode"
        code = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],
                              env={**os.environ,'GEMMA_VC':str(paths['VC_redist.x64.exe'])}).returncode
        require(code in (0,1638,3010),'Revisa la instalación de Visual C++ · '+str(code))
        if code==3010:
            print('[AVISO] Windows solicita reiniciar al terminar.')
    changed = False
    if not node_ok():
        with paths['node.exe'].open('rb') as src:
            write_once(bin_dir/'node.exe',src)
        changed = True
    if not output('ngrok','version').startswith('ngrok version 3.'):
        with zipfile.ZipFile(paths['ngrok.zip']) as z, z.open('ngrok.exe') as src:
            write_once(bin_dir/'ngrok.exe',src)
        changed = True
    if changed:
        win_path(bin_dir)
    installed = [p/'LM Studio'/'LM Studio.exe' for p in (local/'Programs',local,Path(os.environ['ProgramFiles']))]
    if not any(p.is_file() for p in installed):
        subprocess.run([str(paths['LM-Studio.exe']),'/S','/currentuser'],check=True)
    require(any(p.is_file() for p in installed),'Verifica que se instaló LM Studio en la cuenta actual.')


def main():
    require(WIN or sys.platform=='linux','Usa Windows 11 o Ubuntu Desktop 22.04.5.')
    require(sys.version_info>=(3,10) and sys.maxsize>2**32 and platform.machine().lower() in ('amd64','x86_64'),
            'Utiliza Python 3.10+ y sistema x64.')
    if not WIN:
        require(os.getuid()!=0,'Ejecuta sin sudo. APT solicitará la contraseña cuando corresponda.')
    value = os.getenv('GEMMA_AULA_USB') or input('Ruta de Gemma-USB > ').strip().strip('"')
    require(value,'Falta la carpeta Gemma-USB.')
    base = Path(value).expanduser().resolve()
    usb.check_source(base)
    require(shutil.disk_usage(Path.home()).free > 7*usb.GIB,'Libera espacio en el portátil.')
    print('Instalación sin Internet. Se comprobarán los paquetes locales y los motores CPU y CUDA.')
    print('Se usará el usuario actual. Cierra LM Studio antes de confirmar. Consulta las condiciones en LEEME.txt.')
    if input('¿Tienes permiso y aceptas las condiciones de uso e instalación? [s/N] ').strip().lower()!='s':
        return 2
    files = usb.software(base,'win' if WIN else 'ubuntu')
    paths = {p.name:p for p in files.values()}
    engines(paths)
    (windows if WIN else ubuntu)(paths)
    require(node_ok() and output('ngrok','version').startswith('ngrok version 3.'),
            'Revisa las rutas de Node.js y ngrok antes de continuar.')
    (KIT/'SIN-RED').touch()
    print('Completa la bienvenida de LM Studio si aparece. Omite las descargas sugeridas.',flush=True)
    os.environ['GEMMA_AULA_USB'] = str(base)
    for args in (['comprobar.py','--equipo'],['modelos.py','usb']):
        code = subprocess.run([sys.executable,'-E','-s','-B','-X','utf8',*args],cwd=KIT).returncode
        if code:
            return code
    print('Instalación local terminada. Consulta Gemma-Informes y abre otra terminal.')
    return 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,EOFError,KeyError,subprocess.SubprocessError,tarfile.TarError,zipfile.BadZipFile) as exc:
        sys.exit('[FALLO] '+str(exc)+' · Revisa el USB y las dependencias del sistema. No se buscarán en Internet.')
    except KeyboardInterrupt:
        sys.exit('Instalación cancelada.')
