// Cada solicitud se resuelve en el Mac. La web nunca selecciona la identidad.
const registryPath='privado/usuarios.json';
const guestRoot='privado/usuarios';
const histories=new Map();
const ownerId='personal';
function ensurePrivate(path,folder=false){
  const info=lstatSync(path);
  if(!(folder?info.isDirectory():info.isFile()) || info.isSymbolicLink() || (process.platform!=='win32' && (info.uid!==process.getuid() || (info.mode & 0o077))))throw Error('Permisos incorrectos');
}
function identify(req){
  const authorization=req.headers.authorization;
  if(typeof authorization!=='string'||!/^Bearer [0-9a-f]{64}$/.test(authorization))return null;
  const given=createHash('sha256').update(authorization).digest();
  const expected=fingerprint();
  if(expected.length!==32)return null;
  if(timingSafeEqual(expected,given))return ownerId;
  if(!existsSync(registryPath))return null;
  ensurePrivate(registryPath);
  const registry=JSON.parse(readFileSync(registryPath,'utf8'));
  if(registry.version!==1||!Array.isArray(registry.users))return null;
  const ids=new Set();
  let selected=null;
  for(const entry of registry.users){
    if(typeof entry.id!=='string'||!/^[0-9a-f]{32}$/.test(entry.id)||ids.has(entry.id))return null;
    ids.add(entry.id);
    if(entry.digest===null)continue;
    if(typeof entry.digest!=='string'||!/^[0-9a-f]{64}$/.test(entry.digest))return null;
    if(timingSafeEqual(given,Buffer.from(entry.digest,'hex'))){
      if(selected!==null)return null;
      selected=entry.id;
    }
  }
  return selected;
}
function authorized(req,user){
  try{return !!user && identify(req)===user}catch{return false}
}
function accountHistory(user){
  if(histories.has(user))return histories.get(user);
  ensurePrivate('privado',true);
  let privateDir='privado';
  if(user!==ownerId){
    if(typeof user!=='string'||!/^[0-9a-f]{32}$/.test(user))throw Error('Identidad no válida');
    for(const dir of [guestRoot,guestRoot+'/'+user]){
      mkdirSync(dir,{recursive:true,mode:0o700});
      ensurePrivate(dir,true);
      privateDir=dir;
    }
  }
  const route=makeHistory(privateDir,user);
  histories.set(user,route);
  return route;
}
