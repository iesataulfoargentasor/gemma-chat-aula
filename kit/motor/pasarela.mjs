// API local restringida a Gemma. Solo lee la huella de la clave externa.
import { createHash, timingSafeEqual, randomBytes } from 'node:crypto';
import { readFileSync } from 'node:fs';
import http from 'node:http';
import { fileURLToPath } from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
process.umask(0o077);
function fingerprint(){return Buffer.from(readFileSync('privado/token.sha256','utf8'),'hex')}
if(fingerprint().length!==32)throw Error('Falta la huella del token.');
const identity=randomBytes(16).toString('hex');
const {models,origins} = JSON.parse(readFileSync('config.json','utf8'));
const base = 'http://127.0.0.1:8080';
const headers = {'Content-Type':'application/json'};
if (process.env.LM_STUDIO_API_TOKEN) headers.Authorization = 'Bearer ' + process.env.LM_STUDIO_API_TOKEN;
const allowed = new Set(['model','messages','max_tokens','max_completion_tokens','temperature','top_p','stream']);
const ceiling = 512 * 1024;
const recent = [];
let busy = false;

function send(res, status, data) {
  if (res.destroyed || res.writableEnded) return;
  if (res.headersSent) { res.destroy(); return; }
  res.writeHead(status, {'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});
  res.end(JSON.stringify(typeof data === 'string' ? {error:{message:data,code:status}} : data));
}
function textMessage(m) {
  return m && ['user','system','assistant'].includes(m.role) &&
    typeof m.content === 'string' && Object.keys(m).every(k=>k==='role'||k==='content');
}
function clean(p) {
  if (!p || typeof p !== 'object' || Object.keys(p).some(k=>!allowed.has(k))) return null;
  if (p.model !== undefined && !models.includes(p.model)) return null;
  if (!Array.isArray(p.messages) || !p.messages.length || p.messages.length>256 ||
      !p.messages.every(textMessage) || !p.messages.some(m=>m.role==='user')) return null;
  if (p.max_tokens !== undefined && p.max_completion_tokens !== undefined) return null;
  const n = p.max_completion_tokens ?? p.max_tokens ?? 1024;
  if (!Number.isInteger(n) || n<1 || n>4096) return null;
  if (p.temperature!==undefined && (!Number.isFinite(p.temperature)||p.temperature<0||p.temperature>2)) return null;
  if (p.top_p!==undefined && (!Number.isFinite(p.top_p)||p.top_p<=0||p.top_p>1)) return null;
  if (p.stream!==undefined && typeof p.stream!=='boolean') return null;
  return {model:p.model ?? models[0], messages:p.messages.map(({role,content})=>({role,content})),
    temperature:p.temperature ?? 0.3, top_p:p.top_p, max_tokens:n, stream:p.stream ?? false};
}
/*ACCOUNTS_MODULE*/
/*ATTACHMENTS_MODULE*/
/*HISTORY_MODULE*/
const assets=new Map(Object.entries(/*PUBLIC_FILES*/{}));
function page(req,res){
  if(req.method!=='GET' && req.method!=='HEAD')return false;
  const file=assets.get(req.url.split('?',1)[0]);
  if(!file)return false;
  let [mime,body]=file;
  if(mime==='text/html')body=body.replace('<!--MODELOS-->',models.map(id=>'<option value="'+id+'">'+id+'</option>').join(''));
  res.writeHead(200,{
    'Content-Type':mime+'; charset=utf-8','Cache-Control':'no-store',
    'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY',
    'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; worker-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'",
    'Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin',
    'Permissions-Policy':'camera=(), microphone=(), geolocation=()'
  });
  res.end(req.method==='HEAD'?undefined:body);return true;
}
async function handle(req,res) {
  if(page(req,res))return;

  res.setHeader('X-Gemma-Instance',identity);
  const historyRoute=req.url==='/v1/conversations'||req.url.startsWith('/v1/conversations/');
  if(req.headers.origin && !origins.includes(req.headers.origin)){
    return send(res,403,'Origen no autorizado.');
  }
  res.setHeader('Access-Control-Allow-Origin',(req.headers.origin||'null'));
  res.setHeader('Vary','Origin');
  res.setHeader('Access-Control-Allow-Methods','GET,POST,OPTIONS');
  res.setHeader('Access-Control-Allow-Headers','Authorization,Content-Type,ngrok-skip-browser-warning');
  res.setHeader('X-Content-Type-Options','nosniff');
  if (req.method==='OPTIONS') {res.writeHead(204);res.end();return}
  let user;
  try{user=identify(req)}catch{user=null}
  if(!user){
    res.setHeader('WWW-Authenticate','Bearer');
    return send(res,401,'Token ausente o incorrecto.');
  }
  if(historyRoute){
    try{return await accountHistory(user)(req,res)}catch{return send(res,503,'No se pudo acceder al historial del Mac.')}
  }
  if (req.method==='GET' && req.url==='/v1/models') {
    return send(res,200,{object:'list',data:models.map(id=>({id,object:'model',owned_by:'local',created:0}))});
  }
  if (req.method!=='POST' || req.url!=='/v1/chat/completions') return send(res,404,'Ruta no disponible.');
  if (req.headers['content-type']?.split(';')[0].trim().toLowerCase()!=='application/json') return send(res,415,'Envía JSON.');
  if (Number(req.headers['content-length'])>ceiling) return send(res,413,'Petición demasiado grande.');
  const chunks=[];
  let size=0;
  for await (const chunk of req) {
    size+=chunk.length;
    if (size>ceiling) return send(res,413,'Petición demasiado grande.');
    chunks.push(chunk);
  }
  if(!authorized(req,user))return send(res,401,'Acceso no válido.');
  let body;
  try { body=clean(JSON.parse(Buffer.concat(chunks).toString('utf8'))); }
  catch { return send(res,400,'JSON no válido.'); }
  if (!body) return send(res,400,'Modelo o parámetros no permitidos.');
  if(body.stream) return send(res,400,'Usa stream=false en este túnel HTTPS.');
  const now=Date.now();
  while (recent.length && recent[0]<=now-60000) recent.shift();
  if (busy || recent.length>=12) {
    res.setHeader('Retry-After',busy?'5':'60');
    return send(res,429,'Servidor ocupado o límite de peticiones alcanzado.');
  }
  recent.push(now);
  busy=true;
  const cancel = new AbortController();
  const timer = setTimeout(()=>cancel.abort(),300000);
  res.once('close',()=>cancel.abort());
  try {
    const upstream=await fetch(base+'/v1/chat/completions',{method:'POST',headers,
      body:JSON.stringify(body),redirect:'error',signal:cancel.signal});
    if (!upstream.ok) {
      await upstream.body?.cancel();
      return send(res,502,'LM Studio rechazó la consulta. Comprueba el modelo y la autenticación local.');
    }
    const result=await upstream.json();
    if(!authorized(req,user))return send(res,401,'Acceso no válido.');
    send(res,200,result);
  } catch {
    send(res,cancel.signal.aborted?504:502,'LM Studio no ha podido responder.');
  } finally { clearTimeout(timer); busy=false; }
}
const server=http.createServer({requestTimeout:30000,headersTimeout:12000,maxHeaderSize:8192},(req,res)=>{
  handle(req,res).catch(()=>send(res,400,'Petición rechazada.'));
});
server.on('error',err=>{console.error('No se pudo iniciar la API.',err.code);process.exit(1);});

server.listen(8788,'127.0.0.1',()=>console.log(identity));
