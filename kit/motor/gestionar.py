"""Administración local de claves individuales. No expone un panel web."""
from pathlib import Path
import contextlib,hashlib,hmac,json,os,re,secrets,stat,subprocess,sys,tempfile,time
from datetime import datetime
os.umask(0o077)
ROOT=Path.home()/'.gemma-aula'
PRIVATE=ROOT/'privado'
REGISTRY=PRIVATE/'usuarios.json'

def check(ok,message):
 if not ok:raise ValueError(message)

def private(p,folder=False):
 info=p.lstat()
 check((stat.S_ISDIR(info.st_mode) if folder else stat.S_ISREG(info.st_mode)) and not p.is_symlink() and (os.name=='nt' or (info.st_uid==os.getuid() and not info.st_mode&0o077)),'Revisa el propietario y los permisos de la carpeta privada de Gemma.')

def alias(name):
 name=' '.join(name.split())
 check(1<=len(name)<=48 and all(ch.isalnum() or ch in " ._-@" for ch in name),'Usa un alias breve con letras, números, espacios, punto, guion o @.')
 return name

def fingerprint(value):
 return hashlib.sha256(b'Bearer '+value.encode('ascii')).hexdigest()

def read():
 private(PRIVATE,True)
 if not REGISTRY.exists() and not REGISTRY.is_symlink():return []
 private(REGISTRY)
 data=json.loads(REGISTRY.read_bytes())
 check(data.get('version')==1 and isinstance(data.get('users'),list),'Formato de usuarios no válido.')
 ids=set();names=set();hashes=set()
 for u in data['users']:
  check(re.fullmatch('[a-f0-9]{32}',u['id']) and u['id'] not in ids,'Registro de usuarios no válido.')
  check(alias(u['alias']).casefold() not in names,'Alias repetido.')
  if u['digest'] is not None:
   check(re.fullmatch('[a-f0-9]{64}',u['digest']) and u['digest'] not in hashes,'Clave no válida.')
   hashes.add(u['digest'])
  ids.add(u['id']);names.add(u['alias'].casefold())
 return data['users']

def store(users):
 with tempfile.NamedTemporaryFile('w',dir=PRIVATE,delete=False,encoding='utf-8') as out:
  tmp=Path(out.name)
  try:
   json.dump({'version':1,'users':users},out,ensure_ascii=False)
   out.flush();os.fsync(out.fileno())
  except BaseException:
   tmp.unlink(missing_ok=True);raise
 try:os.replace(tmp,REGISTRY)
 finally:tmp.unlink(missing_ok=True)

def update(action,name,old=None,new_name=None):
 private(PRIVATE,True)
 with os.fdopen(os.open(PRIVATE/'usuarios.lock',os.O_RDWR|os.O_CREAT|getattr(os,'O_NOFOLLOW',0),0o600),'r+') as lock:
  if os.name=='nt':
   import msvcrt
   msvcrt.locking(lock.fileno(),msvcrt.LK_LOCK,1)
  else:
   import fcntl
   fcntl.flock(lock,fcntl.LOCK_EX)
  users=read();name=alias(name)
  row=next((x for x in users if x['alias'].casefold()==name.casefold()),None)
  if action=='create':
   check(row is None,'El alias ya existe. Usa otro para una persona distinta.')
   uid=secrets.token_hex(16)
   check(not (PRIVATE/'usuarios'/uid).exists() and all(x['id']!=uid for x in users),'Inténtalo de nuevo.')
   row={'id':uid,'alias':name};users.append(row)
  else:
   check(action in ('rotate','revoke','rename') and row is not None and row==old,'El registro ha cambiado. Vuelve a seleccionar a la persona.')
  secret=None
  if action=='rename':
   new_name=alias(new_name)
   check(all(x is row or x['alias'].casefold()!=new_name.casefold() for x in users),'El alias ya existe. Usa otro para una persona distinta.')
   row['alias']=new_name
  elif action=='revoke':
   check(row['digest'] is not None,'La clave ya estaba revocada.')
   row['digest']=None
  else:
   secret=secrets.token_hex(32)
   digest=fingerprint(secret)
   check(not hmac.compare_digest(digest,(PRIVATE/'token.sha256').read_text().strip()) and all(x.get('digest')!=digest for x in users),'Inténtalo de nuevo.')
   row['digest']=digest
  row['updated']=datetime.now().astimezone().isoformat(timespec='microseconds')
  store(users)
  return secret

