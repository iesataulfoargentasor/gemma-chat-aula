// Historial de Gemma Chat. Solo se llama después de validar la autorización.
// Un único escritor en el proceso de la pasarela. No depende del token para descifrar.
import { createCipheriv, createDecipheriv } from 'node:crypto';
import { mkdirSync, lstatSync, writeFileSync, readdirSync, renameSync, unlinkSync, existsSync } from 'node:fs';
function makeHistory(privateDir,user){
const directory=privateDir+'/conversaciones';
const keyPath=privateDir+'/historial.key';
const validId=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const pathOf=id=>directory+'/'+id+'.chat';
const indexChats=new Map();
let generating=null;
let historyKey;
function readChat(id){
  const path=pathOf(id);
  ensurePrivate(path);
  const bytes=readFileSync(path);
  const dec=createDecipheriv('aes-256-gcm',historyKey,bytes.subarray(0,12));
  dec.setAAD(Buffer.from(id));
  dec.setAuthTag(bytes.subarray(12,28));
  const chat=JSON.parse(Buffer.concat([dec.update(bytes.subarray(28)),dec.final()]));
  if(chat.id!==id || !chat.items.length || !models.includes(chat.model))throw Error('Conversación no válida');
  return chat;
}
function last(chat){return chat.items.at(-1)}
function summary(chat){
  return {id:chat.id,revision:chat.revision,updated:chat.updated,model:chat.model,
    pending:!!last(chat).pending,title:Array.from(chat.items[0].content.trim()).slice(0,85).join('')};
}
function saveChat(chat){
  const next={...chat,revision:chat.revision+1,updated:Date.now()};
  const iv=randomBytes(12);
  const enc=createCipheriv('aes-256-gcm',historyKey,iv);
  enc.setAAD(Buffer.from(next.id));
  const data=Buffer.concat([enc.update(JSON.stringify(next),'utf8'),enc.final()]);
  const path=pathOf(next.id),tmp=path+'.'+randomBytes(8).toString('hex')+'.tmp';
  try{
    writeFileSync(tmp,Buffer.concat([iv,enc.getAuthTag(),data]),{flag:'wx',mode:0o600,flush:true});
    renameSync(tmp,path);
  }finally{if(existsSync(tmp))unlinkSync(tmp)}
  Object.assign(chat,next);
  indexChats.set(chat.id,summary(chat));
}
function initHistory(){
  if(historyKey)return;
  ensurePrivate(privateDir,true);
  mkdirSync(directory,{recursive:true,mode:0o700});
  ensurePrivate(directory,true);
  const names=readdirSync(directory).filter(n=>n.endsWith('.chat'));
  if(!existsSync(keyPath)){
    if(names.length)throw Error('Falta la clave del historial');
    writeFileSync(keyPath,randomBytes(32),{flag:'wx',mode:0o600,flush:true});
  }
  ensurePrivate(keyPath);
  historyKey=readFileSync(keyPath);
  if(historyKey.length!==32){historyKey=null;throw Error('Clave no válida')}
  try{
    indexChats.clear();
    for(const name of names){
      const id=name.slice(0,-5);
      if(!validId.test(id))continue;
      const chat=readChat(id);
      if(last(chat).pending){
        const tail=last(chat);
        tail.pending=false;
        if(!tail.content)tail.error='El servicio se reinició antes de terminar. Puedes reintentarlo.';
        saveChat(chat);
      }else indexChats.set(id,summary(chat));
    }
  }catch(e){indexChats.clear();historyKey=null;throw e}
}
function readable(chat){
  const tail=last(chat);
  return {...chat,items:tail.pending?[...chat.items.slice(0,-1),{role:'assistant',pending:true,content:'',model:chat.model}]:chat.items};
}
async function fromChat(req,res){
  initHistory();
  if(req.url==='/v1/conversations' && req.method==='GET'){
    return send(res,200,{attachments:1,chats:[...indexChats.values()].sort((a,b)=>b.updated-a.updated)});
  }
  const id=req.url.slice('/v1/conversations/'.length);
  if(!validId.test(id))return send(res,404,'Ruta no disponible.');
  if(req.method==='GET'){
    if(!indexChats.has(id))return send(res,404,'Conversación no disponible.');
    return send(res,200,readable(readChat(id)));
  }
  if(req.method!=='POST'||req.headers['content-type']?.split(';')[0].trim().toLowerCase()!=='application/json')return send(res,400,'Petición no válida.');
  let size=0,parts=[];
  for await(const part of req){
    if((size+=part.length)>postLimit)return send(res,413,'Mensaje demasiado largo.');
    parts.push(part);
  }
  if(!authorized(req,user))return send(res,401,'Acceso no válido.');
  let op;
  try{op=JSON.parse(Buffer.concat(parts).toString('utf8'))}catch{return send(res,400,'JSON no válido.')}
  if(!op||!Number.isSafeInteger(op.revision)||op.revision<0)return send(res,400,'Versión no válida.');
  const current=indexChats.get(id);
  if(!current && (op.revision!==0||op.action!=='send'))return send(res,404,'Conversación no disponible.');
  if(current && current.revision!==op.revision)return send(res,409,'Conversación modificada.');
  if(op.action==='stop'){
    if(generating?.id!==id)return send(res,409,'La respuesta ya ha terminado.');
    generating.cancel.abort();
    return send(res,200,{stopped:true});
  }
  if(op.action==='delete'){
    if(current.pending)return send(res,409,'Espera a que termine.');
    unlinkSync(pathOf(id));
    indexChats.delete(id);
    return send(res,200,{deleted:true});
  }
  if(!models.includes(op.model)||!['send','retry'].includes(op.action))return send(res,400,'Datos de conversación no válidos.');
  if(op.action==='send' && (typeof op.text!=='string'||!op.text.trim()||op.text.length>120000))return send(res,400,'Mensaje no válido.');
  if(current?.pending)return send(res,409,'Hay una respuesta pendiente.');
  const now=Date.now();
  while(recent.length&&recent[0]<=now-60000)recent.shift();
  if(busy||recent.length>=12)return send(res,429,'Servidor ocupado.');
  const chat=current?readChat(id):{id,items:[],revision:0,created:now};
  if(op.action==='send'){
    const files=checkedFiles(op.files===undefined?[]:op.files);
    if(!files)return send(res,422,'Revisa el formato o el tamaño de los adjuntos.');
    chat.items.push({role:'user',content:op.text.trim(),...(files.length?{files}:{})},{role:'assistant',content:'',model:op.model});
  }
  const tail=last(chat);
  const messages=chat.items.slice(0,-1).filter((x,i,items)=>!x.error && !items[i+1]?.error)
    .map(modelMessage);
  const photos=chat.items.flatMap(x=>x.files||[]).flatMap(f=>f.images);
  const imageBytes=photos.reduce((n,s)=>n+s.length,0);
  if(photos.length>8)return send(res,413,'Máximo de ocho imágenes por conversación.');
  const body=JSON.stringify({model:op.model,messages,temperature:0.4,max_tokens:4096,stream:false});
  if(chat.items.length>256||Buffer.byteLength(body)>Math.min(chatLimit,ceiling+imageBytes)||Buffer.byteLength(JSON.stringify(chat))>chatLimit)return send(res,413,'Conversación demasiado larga.');
  const previous=chat.model;
  chat.model=op.model;
  tail.pending=true;
  saveChat(chat);
  busy=true;
  recent.push(now);
  const cancel=new AbortController();
  generating={id,cancel};
  let expired=false;
  const timer=setTimeout(()=>{expired=true;cancel.abort()},300000);
  // El cierre de una pestaña no interrumpe el guardado. Solo el botón Detener lo hace.
  try{
    let notice='';
    try{
      const answer=await fetch(base+'/v1/chat/completions',{method:'POST',headers,body,redirect:'error',signal:cancel.signal});
      if(!answer.ok){await answer.body?.cancel();throw Error()}
      const result=await answer.json();
      const text=result?.choices?.[0]?.message?.content;
      if(cancel.signal.aborted||result.model!==op.model||typeof text!=='string'||!text.trim())throw Error();
      tail.content=text.trim();
      tail.model=op.model;
      delete tail.error;
    } catch {
      const problem=expired?'Se agotó el tiempo de respuesta.':cancel.signal.aborted?'Respuesta detenida.':'LM Studio no devolvió una respuesta. Puedes reintentarlo.';
      if(tail.content){chat.model=previous;notice=problem+' Se conserva la respuesta anterior.'}
      else {tail.error=problem;tail.model=op.model}
    }
    tail.pending=false;
    saveChat(chat);
    if(!authorized(req,user))return send(res,401,'Acceso no válido.');
    return send(res,200,{...chat,notice});
  }finally{clearTimeout(timer);busy=false;generating=null}
}

return fromChat;
}
