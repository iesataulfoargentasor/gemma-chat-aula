'use strict';
const $=id=>document.getElementById(id);
const paths={
 clip:'M20 11 11 20a6 6 0 0 1-8-8L13 2a4 4 0 0 1 6 6L9 18a2 2 0 0 1-3-3L15 6',x:'M6 6l12 12M6 18 18 6',
 key:'M13 14a7 7 0 1 0-3-3L2 19v3h4l2-2v-2h2zm4-8h.1',
 eye:'M2 12Q12 -3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 hidden:'M3 3l18 18M10 5q7-1 12 7l-3 4M6 6l-4 6q6 10 14 6M10 10q-2 4 4 4',
 arrow:'M3 12h18m-8-8 8 8-8 8',lock:'M6 10h12q2 0 2 2v8q0 2-2 2H6q-2 0-2-2v-8q0-2 2-2Zm1 0V7a5 5 0 0 1 10 0v3m-5 5v2',
 left:'M12 5l-7 7 7 7M19 5l-7 7 7 7',plus:'M12 3v18M3 12h18',
 menu:'M3 5h18M3 12h18M3 19h12',out:'M10 3H4v18h6M9 12h12m-5-5 5 5-5 5',
 down:'M5 9l7 7 7-7',moon:'M20.8 14.2A9.2 9.2 0 0 1 9.8 3.1a9.3 9.3 0 1 0 11 11.1Z',
 sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5M19 19l1.5 1.5M4 20l1.5-1.5M19 5l1.5-1.5',
 book:'M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15',
 pen:'M3 21l5-1L21 7q1-1 0-2l-2-2q-1-1-2 0L4 16ZM14 6l4 4',
 code:'M7 6l-6 6 6 6M17 6l6 6-6 6M14 3l-4 18',send:'M3 3l18 9-18 9 3-9ZM6 12h14',stop:'M6 6h12v12H6z',
 chat:'M3 4h18v13H9l-6 4Z',trash:'M3 6h18M9 6V3h6v3m-10 0 1 15h12l1-15m-9 4v7m4-7v7',
 copy:'M8 8h13v13H8zM4 15H3V3h12v1',again:'M4 11a8 8 0 1 1 2 7M4 4v7h7'
};
function icon(id){
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 for(const [key,val] of Object.entries({viewBox:'0 0 24 24',fill:id==='stop'?'currentColor':'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))svg.setAttribute(key,val);
 const path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d',paths[id]);svg.append(path);return svg
}
for(const i of document.querySelectorAll('[data-i]'))i.replaceWith(icon(i.dataset.i));
const make=(tag,cls='',text='')=>{const el=document.createElement(tag);el.className=cls;el.textContent=text;return el};
const action=(name,label,run)=>{const b=make('button');b.title=label;b.setAttribute('aria-label',label);b.append(icon(name));b.onclick=run;return b};
const mobile=matchMedia('(max-width:760px)');
let key='',chats=[],active=null,job=null,epoch=0;
const model=$('models'),input=$('prompt');
const label=id=>Array.from(model.options).find(o=>o.value===id).text;
const errors={422:'No se pudo validar el adjunto. Prueba con otro archivo.',404:'El chat ya no está disponible.',409:'El chat ha cambiado en otro dispositivo. Revisa la conversación antes de enviar de nuevo.',503:'No se pudo guardar o consultar el historial del Mac. Actualiza antes de continuar.',401:'El token no es válido. Comprueba que has copiado la clave de Gemma.',413:'Se ha superado el límite de texto o imágenes. Reduce los adjuntos o abre otro chat.',429:'El Mac está ocupado. Espera un momento y vuelve a intentarlo.',502:'LM Studio no ha podido responder. Comprueba el modelo e inténtalo de nuevo.',504:'Se ha agotado el tiempo de respuesta.'};
async function request(path,token,control,body){
 const opts={method:body?'POST':'GET',headers:{Authorization:'Bearer '+token,'ngrok-skip-browser-warning':'1',Accept:'application/json'},cache:'no-store',credentials:'omit',redirect:'error',signal:control.signal};
 if(body){opts.headers['Content-Type']='application/json';opts.body=JSON.stringify(body)}
 const r=await fetch('/v1/'+path,opts);
 if(!r.ok)throw Object.assign(new Error(errors[r.status]||'El servicio no está disponible. Inténtalo de nuevo.'),{status:r.status});
 return r.json()
}
function conceal(){ $('token').type='password';$('show').replaceChildren(icon('eye'));$('show').setAttribute('aria-label','Mostrar token') }
$('show').onclick=()=>{
 if($('token').type==='text')return conceal();
 $('token').type='text';$('show').replaceChildren(icon('hidden'));$('show').setAttribute('aria-label','Ocultar token')
};
$('enter').onsubmit=async e=>{
 e.preventDefault();const token=$('token').value.trim();conceal();
 if(!/^[a-f0-9]{64}$/.test(token)){$('feedback').textContent=errors[401];return}
 const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),24000),serial=epoch;
 $('feedback').textContent='';$('go').disabled=true;$('go').firstElementChild.textContent='Conectando…';
 try{
  const result=await request('conversations',token,ctrl);
  if(serial!==epoch)return;
  if(!Array.isArray(result.chats))throw new Error();
  chats=result.chats;attachments.enable(result.attachments===1);
  key=token;$('token').value='';$('login').hidden=true;$('app').hidden=false;selectChat(null)
 }catch(err){$('feedback').textContent=err.status?err.message:'No se pudo conectar con Gemma. Comprueba la conexión y el estado del Mac.'}
 finally{clearTimeout(timer);$('go').disabled=false;$('go').firstElementChild.textContent='Entrar al chat'}
};
function drawer(on){
 $('app').classList.toggle('drawer',on&&mobile.matches);
 $('main').inert=on&&mobile.matches;
 if(!mobile.matches)$('app').classList.toggle('collapse',!on);
 if(on){$('close').focus();focusRefresh()}
}
function shut(){if(mobile.matches)drawer(false)}
$('open').onclick=()=>drawer(true);$('close').onclick=$('veil').onclick=()=>drawer(false);
mobile.addEventListener('change',()=>{$('app').className='';$('main').inert=false});
document.addEventListener('keydown',e=>{if(e.key==='Escape')shut()});
function theme(dark){document.body.classList.toggle('dark',dark);$('theme').replaceChildren(icon(dark?'sun':'moon'));$('theme').setAttribute('aria-label',dark?'Modo claro':'Modo oscuro')}
$('theme').onclick=()=>theme(!document.body.classList.contains('dark'));
function logout(msg=''){
 ++epoch;++refreshCount;++selection;clearTimeout(pollTimer);clearTimeout(refreshTimer);drafts.clear();attachments.enable(false);attachments.reset();info();key='';job?.ctrl.abort();job=null;chats=[];active=null;input.value='';$('token').value='';conceal();
 $('app').hidden=true;$('login').hidden=false;$('feedback').textContent=msg;$('thread').replaceChildren();$('history').replaceChildren();
 $('app').className='';$('main').inert=false;model.selectedIndex=0;theme(false);controls()
}
$('logout').onclick=()=>logout();window.addEventListener('pagehide',()=>logout());
function resize(){input.style.height='auto';input.style.height=input.scrollHeight+'px'}
input.oninput=resize;
let selection=0, refreshCount=0, refreshTimer=0, pollTimer=0;
const drafts=new Map();
const historyPath=id=>'conversations'+(id?'/'+id:'');
function info(message=''){
 $('notice').textContent=message;
 $('notice').hidden=!message;
}
function failure(err){
 if(err.status===401){logout(errors[401]);return}
 info(err.status?err.message:'No se pudo contactar con el Mac. Actualiza el historial antes de volver a enviar.')
}
async function load(id,body){
 const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),24000);
 try{return await request(historyPath(id),key,ctrl,body)}
 finally{clearTimeout(timer)}
}
function remember(chat){
 const meta={id:chat.id,revision:chat.revision,updated:chat.updated,model:chat.model,
  title:Array.from(chat.items[0].content).slice(0,85).join(''),pending:!!chat.items.at(-1).pending};
 chats=[meta,...chats.filter(c=>c.id!==chat.id)].sort((a,b)=>b.updated-a.updated);
 historyList()
}
function historyList(){
 $('history').replaceChildren();
 for(const chat of chats){
  const row=make('div',chat.id===active?.id?'row active':'row');
  const name=chat.title;
  const open=action('chat',name,()=>openChat(chat.id));
  const when=new Date(chat.updated).toLocaleString('es-ES',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});
  const title=make('span','chatTitle',name);
  title.append(make('small','',chat.pending?'Generando respuesta…':when));
  open.append(title);
  const del=action('trash','Eliminar conversación',async()=>{
   if(!confirm('¿Eliminar esta conversación del Mac y de todos tus dispositivos? No se podrá recuperar.'))return;
   const session=epoch;
   del.disabled=true;
   try{
    await load(chat.id,{action:'delete',revision:chat.revision});
    if(session!==epoch)return;
    ++refreshCount;++selection;
    chats=chats.filter(x=>x.id!==chat.id);
    if(active?.id===chat.id)selectChat(null);
    drafts.delete(chat.id);
    historyList();info('Conversación eliminada del Mac.')
   }catch(err){
    if(session!==epoch)return;
    del.disabled=false;failure(err);
    if([404,409].includes(err.status))refresh()
   }
  });
  del.disabled=chat.pending||!!job;
  del.className='icon';row.append(open,del);$('history').append(row)
 }
}
function selectChat(chat){
 ++selection;
 drafts.set(active?.id||'',{text:input.value,files:attachments.files});
 active=chat;const draft=drafts.get(chat?.id||'');input.value=draft?.text||'';attachments.restore(draft?.files);if(chat)model.value=chat.model;
 info();shut();historyList();render();resize();if(!mobile.matches)input.focus();
 watch()
}
async function openChat(id){
 const n=++selection,session=epoch;
 if(job?.chat.id===id)return selectChat(job.chat);
 try{
  const chat=await load(id);
  if(session!==epoch||n!==selection)return;
  selectChat(chat);remember(chat)
 }catch(err){
  if(session!==epoch||n!==selection)return;
  shut();failure(err);if(err.status===404)refresh()
 }
}
function watch(){
 clearTimeout(pollTimer);
 if(key&&!job&&document.visibilityState==='visible'&&chats.some(c=>c.pending)){
  pollTimer=setTimeout(()=>refresh(),6500)
 }
}
async function refresh(manual=false){
 if(!key||job)return;
 const count=++refreshCount,session=epoch;
 $('refresh').disabled=true;
 try{
  const list=await load('');
  if(count!==refreshCount||session!==epoch||job)return;
  chats=list.chats;historyList();
  if(manual)info();
  if(active){
   const meta=chats.find(c=>c.id===active.id);
   if(!meta){const gone=active.id;selectChat(null);drafts.delete(gone);info('Se eliminó este chat desde otro dispositivo.')}
   else if(meta.revision!==active.revision){
    const id=active.id,n=selection;
    const chat=await load(id);
    if(count!==refreshCount||n!==selection||session!==epoch||job)return;
    active=chat;model.value=chat.model;historyList();render();watch()
   }
  }
 }catch(err){if(count===refreshCount&&session===epoch)failure(err)}
 finally{
  if(count===refreshCount){$('refresh').disabled=false;watch()}
 }
}
$('refresh').onclick=()=>refresh(true);
function focusRefresh(){
 clearTimeout(refreshTimer);
 if(key&&!job&&document.visibilityState==='visible')refreshTimer=setTimeout(()=>refresh(),350)
}
window.addEventListener('focus',focusRefresh);
window.addEventListener('online',focusRefresh);
document.addEventListener('visibilitychange',focusRefresh);
$('new').onclick=()=>{if(!active){input.value='';attachments.reset()}drafts.delete('');selectChat(null)};
model.onchange=()=>{if(active)active.model=model.value;shut()};
const prompts=['Explícame con un ejemplo sencillo ','Ayúdame a redactar ','Escribe y comenta un programa que '];
[...$('suggest').children].forEach((el,i)=>el.onclick=()=>{input.value=prompts[i];resize();input.focus()});
function inline(el,text){
 for(const part of text.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`)/g)){
  if(part.startsWith('**')&&part.endsWith('**')&&part.length>4)el.append(make('strong','',part.slice(2,-2)));
  else if(part.startsWith('`')&&part.endsWith('`')&&part.length>2)el.append(make('code','',part.slice(1,-1)));
  else el.append(part)
 }
}
function markdown(el,txt){
 const blocks=txt.split(/^```[^\n]*$/m);
 blocks.forEach((block,index)=>{
  if(index%2){const pre=make('pre');pre.append(make('code','',block.trimEnd().replace(/^\n/,'')));el.append(pre);return}
  let group;
  for(const line of block.split('\n')){
   if(!line.trim()){group=null;continue}
   const m=line.match(/^\s*(#{1,6}|[-*+] |\d+\. )\s*(.+)$/);
   if(m?.[1].startsWith('#')){
    const title=make(m[1].length<3?'h3':'h4');inline(title,m[2]);el.append(title);group=null
   }else if(m){
    const tag=/^\d/.test(m[1])?'ol':'ul';
    if(group?.localName!==tag){group=make(tag);el.append(group)}
    const item=make('li');inline(item,m[2]);group.append(item)
   }else{
    if(group?.localName!=='p'){group=make('p');el.append(group)}else group.append('\n');
    inline(group,line)
   }
  }
 })
}
function controls(){
 const stop=job&&job.chat===active;attachments.draw();
 $('refresh').disabled=!!job;
 $('send').replaceChildren(icon(stop?'stop':'send'));
 $('send').title=stop?'Detener respuesta':'Enviar mensaje';$('send').setAttribute('aria-label',$('send').title);
 $('send').disabled=attachments.working||!!job&&(!stop||job.stopping)||(!job&&!!active?.items.at(-1).pending);model.disabled=!!job||!!active?.items.at(-1).pending;
 input.placeholder=job&&!stop?'Hay otra respuesta en curso…':'Escribe un mensaje…'
}
function render(){
 $('main').classList.toggle('empty',!active);controls();
 const thread=$('thread');thread.replaceChildren();if(!active)return;
 for(const item of active.items){
  const el=make('article','msg '+item.role);thread.append(el);
  if(item.role==='user'){
   if(item.files?.length){
    const cards=make('div','sentFiles');
    for(const file of item.files)cards.append(attachments.card(file));
    el.append(cards)
   }
   el.append(item.content);continue
  }
  const head=make('div','author');const logo=make('img');logo.src='/gemma.svg';logo.alt='';head.append(logo,label(item.model));el.append(head);
  if(item.pending){el.append(make('div','pending','Generando respuesta'));continue}
  if(item.error)el.append(make('p','',item.error));else markdown(el,item.content);
  const bar=make('div','actions');
  if(item.content){
   const copy=action('copy','Copiar respuesta',async()=>{
    try{await navigator.clipboard.writeText(item.content);copy.textContent='Copiado'}catch{copy.textContent='Selecciona el texto para copiar'}
    setTimeout(()=>copy.replaceChildren(icon('copy'),'Copiar'),1800)
   });copy.append('Copiar');bar.append(copy)
  }
  if(active.items.at(-1)===item&&!job){
   const retry=action('again','Volver a generar',()=>{if(job)return;generate()});
   retry.append(item.error?'Reintentar':'Regenerar');bar.append(retry)
  }
  el.append(bar)
 }
 const feed=$('feed');feed.scrollTop=feed.scrollHeight;
 if(!job&&thread.lastChild?.offsetHeight>feed.clientHeight-32)feed.scrollTop-=thread.lastChild.offsetHeight-feed.clientHeight+48
}
async function generate(text){
 if(job||attachments.working)return;
 if(text!==undefined&&attachments.files.length){
  const count=group=>group.reduce((n,f)=>n+f.images.length,0);
  if(count((active?.items||[]).flatMap(item=>item.files||[]))+count(attachments.files)>8){
   info('Máximo de ocho imágenes por conversación. Abre otro chat o quita alguna imagen.');return
  }
 }
 const previous=active,id=previous?.id||crypto.randomUUID(),modelId=model.value;
 const retry=text===undefined,files=retry?[]:attachments.files;
 const items=previous?[...previous.items]:[];
 if(retry)items.pop();
 else items.push({role:'user',content:text,files});
 items.push({role:'assistant',content:'',pending:true,model:modelId});
 const revision=previous?.revision||0;
 const chat={id,revision:revision+1,model:modelId,updated:Date.now(),items};
 const ctrl=new AbortController();
 const task=job={ctrl,chat,stopping:false};
 ++selection;++refreshCount;clearTimeout(pollTimer);
 const timer=setTimeout(()=>ctrl.abort(),316000);
 if(!retry){attachments.reset();input.value='';drafts.delete(previous?.id||'');resize()}
 active=chat;info();remember(chat);render();
 try{
  const saved=await request(historyPath(id),key,ctrl,{action:retry?'retry':'send',revision,model:modelId,text,...(files.length?{files}:{})});
  if(job!==task)return;
  if(active?.id===id){active=saved;model.value=saved.model;info(saved.notice||'')}
  remember(saved)
 }catch(err){
  if(job!==task)return;
  if(err.status===401){logout(errors[401]);return}
  chats=chats.filter(c=>c.id!==id);
  if(previous)remember(previous);
  if(active?.id===id){
   active=previous;
   if(!retry)attachments.restore(files);
   if(!retry)input.value=text+(input.value?'\n'+input.value:'');
   resize()
  }else if(!retry)drafts.set(previous?.id||'',{text,files});
  failure(err)
 }finally{
  clearTimeout(timer);
  if(job===task){
   job=null;controls();historyList();render();
   if(active===previous||!chats.some(c=>c.id===id)||active?.id!==id)refresh();
   else watch()
  }
 }
}
async function stop(){
 const task=job;
 if(!task||task.stopping||task.chat.id!==active?.id)return;
 task.stopping=true;controls();
 try{await load(task.chat.id,{action:'stop',revision:task.chat.revision})}
 catch(err){if(job===task){task.stopping=false;controls();failure(err)}}
}
$('composer').onsubmit=e=>{
 e.preventDefault();
 if(job){stop();return}
 if(active?.items.at(-1).pending){refresh(true);return}
 if(attachments.working)return;
 const docs=attachments.files;
 const text=input.value.trim()||(docs.length?'Analiza y resume en español '+docs.map(f=>f.name).join(', ')+'.':'');
 if(docs.length&&new Blob([JSON.stringify({text,files:docs})]).size>5100000){info('Reduce el tamaño de los adjuntos o envíalos por separado.');return}
 if(!text){input.focus();return}
 generate(text);if(!mobile.matches)input.focus()
};
input.onkeydown=e=>{
 if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&!mobile.matches){
  e.preventDefault();if(!job)$('composer').requestSubmit()
 }
};

attachments.init();
