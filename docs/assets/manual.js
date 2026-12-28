'use strict';
const $=q=>document.querySelector(q), all=q=>[...document.querySelectorAll(q)];
const root=document.documentElement;
const store='aula-ia.gemma.v1';
let progress={};
try{progress=JSON.parse(localStorage.getItem(store)||'{}')||{}}catch{}
function persist(){try{localStorage.setItem(store,JSON.stringify(progress))}catch{}}
const readings={};
function selectOS(os){
 const previous=root.dataset.platform;
 if(previous&&previous!==os){
  all('.lesson video').forEach(v=>{if(!v.paused)v.pause()});
  readings[previous]=all('.calc input').map(el=>el.value);
  all('.calc input').forEach((el,i)=>{el.value=readings[os]?.[i]??el.defaultValue});
  root.dataset.platform=os;
  all('.calc input').forEach(el=>el.dispatchEvent(new Event('input')));

 }
 root.dataset.platform=os;
 $('#roundA').textContent=os==='mac'?'A · 4096':'CPU';
 $('#roundB').textContent=os==='mac'?'B · 8192':'CUDA';
 if(previous&&previous!==os){
  $('#buscar').dispatchEvent(new Event('input'));
  const anchor=document.getElementById(location.hash.slice(1));
  if(anchor?.classList.contains('lessonSet'))anchor.scrollIntoView({block:'start'});
 }
 all('[data-system]').forEach(x=>x.setAttribute('aria-pressed',x.dataset.system===os));
}
const supported=['win','mac','ubuntu'];
const chosen=new URLSearchParams(location.search).get('sistema');
if(supported.includes(chosen)){progress.os=chosen;persist()}
selectOS(supported.includes(progress.os)?progress.os:'ubuntu');
all('[data-system]').forEach(b=>b.onclick=()=>{progress.os=b.dataset.system;selectOS(progress.os);persist();
  const url=new URL(location.href);url.searchParams.set('sistema',progress.os);history.replaceState(null,'',url)
 });
function drawer(on){
 document.body.classList.toggle('drawer',on);
 $('#menu').setAttribute('aria-expanded',on);
 $('#menu').setAttribute('aria-label',on?'Cerrar itinerario':'Abrir itinerario');
 if(on)($('aside [aria-current]')||$('aside a')).focus();
}
$('#menu').onclick=()=>drawer(!document.body.classList.contains('drawer'));
$('#shade').onclick=()=>drawer(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape'){drawer(false);$('#menu').focus()}});
const chapters=all('aside nav a');
function switchPage(){
 const id=location.hash.slice(1);
 all('.lesson video').forEach(v=>{if(!v.paused)v.pause()});
 const lesson=all('.lessonSet').find(el=>el.id===id);
 const article=lesson?.closest('article')||all('article').find(x=>x.id===id)||$('#intro');
 all('article').forEach(x=>x.classList.toggle('live',x===article));
 all('nav a').forEach(a=>{
  const current=lesson&&a.closest('header')?'#videos':'#'+article.id;
  if(a.hash===current)a.setAttribute('aria-current','page');
  else a.removeAttribute('aria-current')
 });
 drawer(false);
 document.title=article.querySelector('h1').innerText.replaceAll('\n',' ')+' · Aula IA';
 const item=$('aside a[aria-current]');
 if(item&&$('aside').clientHeight){
  const menu=$('aside');
  if(item.offsetTop<menu.scrollTop||item.offsetTop+item.offsetHeight>menu.scrollTop+menu.clientHeight)
   menu.scrollTop=Math.max(0,item.offsetTop-200);
 }
 if(location.hash)(lesson||$('#contenido')).focus({preventScroll:true});
 if(lesson)lesson.scrollIntoView({block:'start'});
 else window.scrollTo(0,0);
}
function update(){
 let count=0;
 chapters.forEach((a,i)=>{
  const checked=!!progress[a.hash];
  $(a.hash+' [data-check]').checked=checked;
  a.classList.toggle('done',checked);
  a.firstElementChild.textContent=checked?'✓':i+1;
  if(checked)count++;
 });
 $('#progress').value=count;
 $('#percent').textContent=Math.round(100*count/chapters.length)+' %';
 $('#state').textContent=count+' de '+chapters.length+' capítulos completados';
 all('[data-test]').forEach(c=>c.checked=!!progress['t'+c.dataset.test]);
}
all('[data-check],[data-test]').forEach(c=>c.onchange=()=>{
 progress[c.hasAttribute('data-check')?'#'+c.closest('article').id:'t'+c.dataset.test]=c.checked;
 persist();update();
});
$('#reset').onclick=()=>{if(confirm('¿Borrar las marcas y las comprobaciones guardadas en este navegador?')){progress={os:root.dataset.platform};persist();update()}};
all('a[href^="#"]').forEach(a=>a.addEventListener('click',()=>{drawer(false);if(a.hash===location.hash)switchPage()}));
window.addEventListener('hashchange',switchPage);
all('.copy').forEach(button=>button.onclick=async()=>{
 const code=button.closest('.cmd').querySelector('code'),text=button.lastChild;
 try{await navigator.clipboard.writeText(code.textContent);text.textContent='Copiado'}
 catch{const selection=getSelection();selection.removeAllRanges();selection.selectAllChildren(code);text.textContent='Usa Ctrl o ⌘ + C'}
 setTimeout(()=>text.textContent='Copiar',2200)
});
const routes=[
 'La web de ngrok o la copia de GitHub Pages prepara la pregunta. El navegador envía el mensaje al mismo dominio de ngrok.',
 'El agente que has iniciado crea una conexión saliente. ngrok lleva las peticiones HTTPS hasta el puerto 8788 de tu ordenador.',
 'La pasarela valida el token, identifica la cuenta y recupera solo su conversación. Si falta autorización, el proceso termina aquí.',
 'La pasarela envía los mensajes al puerto 8080. Gemma genera la respuesta en la CPU o GPU del equipo que mantiene LM Studio abierto.',
 'El servidor cifra y guarda el chat en el ordenador. La respuesta vuelve al navegador. Si cierras sesión y usas el mismo token, podrás recuperarla.'
];
const stops=all('[data-stop]');
let mode='normal';
function journey(pos){
 stops.forEach((b,i)=>{
  b.setAttribute('aria-pressed',pos===i);
  b.classList.toggle('off',mode==='bad'&&i>2);
  b.classList.toggle('block',mode==='bad'&&i===2)
 });
 let t=routes[pos];
 if(mode==='local'&&pos===0)t='Abres el chat en el ordenador que sirve Gemma. El navegador puede acceder a la pasarela local directamente.';
 if(mode==='local'&&pos===1)t='El navegador usa 127.0.0.1:8788. Esta conexión permanece dentro del equipo y no necesita un túnel.';
 if(mode==='bad'&&pos>=2)t='HTTP 401. Sin una credencial válida, la pasarela rechaza la petición. El modelo no interviene y no se obtiene ningún historial.';
 $('#route').textContent=t
}
stops.forEach((b,i)=>b.onclick=()=>journey(i));
all('[data-trip]').forEach(b=>b.onclick=()=>{
 mode=b.dataset.trip;
 all('[data-trip]').forEach(x=>x.setAttribute('aria-pressed',x===b));
 stops[1].querySelector('b').textContent=mode==='local'?'127.0.0.1':'ngrok';
 stops[1].querySelector('small').textContent=mode==='local'?'Conexión directa':'Transporta por HTTPS';
 stops[4].querySelector('small').textContent=mode==='bad'?'Sin respuesta de IA':'La lees en el chat';
 journey(mode==='bad'?2:1)
});
all('.quiz').forEach(q=>{
 const buttons=[...q.querySelectorAll('button')];
 buttons.forEach((b,i)=>b.onclick=()=>{
  const ok=i+1===Number(q.dataset.right);
  buttons.forEach(x=>x.classList.remove('correct','wrong'));
  b.classList.add(ok?'correct':'wrong');
  q.querySelector('.feedback').textContent=ok?'¡Correcto!':'Revisa la explicación e inténtalo otra vez.';
  q.querySelector('.solution').classList.add('show');
 })
});
const calc=all('.calc:not(#comparar) input');
calc.forEach(inp=>inp.oninput=()=>{
 const values=calc.map(x=>Number(x.value.trim().replace(',','.'))).sort((a,b)=>a-b);
 $('.calc:not(#comparar) output').textContent=values.every(x=>Number.isFinite(x)&&x>0)?values[1].toLocaleString('es-ES',{maximumFractionDigits:2})+' tokens/s':'Indica tres valores positivos'
});
const pair=all('#comparar input');
pair.forEach(inp=>inp.oninput=()=>{
 const [cpu,gpu]=pair.map(x=>Number(x.value.trim().replace(',','.')));
 const format=n=>n.toLocaleString('es-ES',{maximumFractionDigits:2});
 const ratio=gpu/cpu;
 let result='Introduce dos velocidades positivas.';
 if(pair.every(x=>!x.value.trim()))result='Faltan las dos mediciones.';
 else if([cpu,gpu,ratio].every(x=>Number.isFinite(x)&&x>0)){
  result=cpu===gpu?'Las dos medianas coinciden.':
   (root.dataset.platform==='mac'?'B / A ≈ ':'CUDA / CPU ≈ ')+format(ratio)+' × · En la segunda ronda se generan aproximadamente un '+format(Math.abs(ratio-1)*100)+' % '+(ratio>1?'más':'menos')+' de tokens por segundo.';
 }
 $('#comparar output').textContent=result;
});
function normalized(s){return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')}
$('#buscar').oninput=e=>{
 const q=normalized(e.target.value.trim());
 let n=0;
 all('#glosario details').forEach(d=>{d.hidden=!normalized(d.textContent).includes(q);if(!d.hidden&&d.dataset.exclude!==root.dataset.platform&&(!d.dataset.os||d.dataset.os===root.dataset.platform))n++});
 $('#coin').textContent=n+' resultados'
};
let previous=[];
$('#buscar').dispatchEvent(new Event('input'));
window.addEventListener('beforeprint',()=>{previous=all('details').map(x=>[x,x.open,x.hidden]);previous.forEach(([x])=>{x.open=true;x.hidden=false})});
window.addEventListener('afterprint',()=>previous.forEach(([x,o,h])=>{x.open=o;x.hidden=h}));
$('#print').onclick=()=>window.print();
update();journey(2);root.classList.add('js');switchPage();
// Videoclases del sistema seleccionado. Un solo reproductor activo, con pausa opcional entre pasos.
all('.lesson').forEach(section=>{
 const player=section.querySelector('video');
 const buttons=Array.from(section.querySelectorAll('button[data-time]'));
 const stops=buttons.map(b=>Number(b.dataset.time));
 const pauseStep=section.querySelector('.stepPause');
 const current=()=>stops.reduce((index,start,i)=>player.currentTime>=start?i:index,0);
 let active=-1;
 function mark(i){
  if(active===i)return;
  active=i;
  buttons.forEach((b,j)=>b.setAttribute('aria-pressed',j===i));
  const b=buttons[i],box=b.parentElement;
  if(b.offsetTop<box.scrollTop||b.offsetTop+b.offsetHeight>box.scrollTop+box.clientHeight){
   box.scrollTop=Math.max(0,b.offsetTop-box.clientHeight/3);
  }
 }
 function updateVideo(){
  const target=current();
  if(pauseStep.checked&&!player.paused&&!player.seeking&&target===active+1&&active>=0){
    player.pause();
    player.currentTime=stops[target];
  }
  mark(target);
 }
 buttons.forEach((b,i)=>b.onclick=()=>{
   mark(i);
   player.currentTime=stops[i];
   player.play().catch(()=>{});
 });
 player.addEventListener('play',()=>{
  all('.lesson video').forEach(other=>{if(player!==other)other.pause()});
  mark(current());
 });
 player.addEventListener('timeupdate',updateVideo);
 player.addEventListener('seeking',()=>mark(current()));
 player.addEventListener('seeked',()=>mark(current()));
 mark(0);
});
