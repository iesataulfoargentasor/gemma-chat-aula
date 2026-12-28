'use strict';
// Archivos preparados en la pestaña. No hay un servicio externo de conversión.
const attachments=(()=>{
 const extensions='txt md csv tsv json xml html css js ts jsx tsx py ipynb java sql log yaml yml sh c cpp h cs php rb go rs r swift kt ini toml tex srt'.split(' ');
 const images=['jpg','jpeg','png','webp','heic','heif'];
 const office=['docx','xlsx','pptx'];
 const ext=f=>f.name.split('.').pop().toLowerCase();
 const limit=100000;
 const check=(ok,message)=>{if(!ok)throw new Error(message)};
 const $=id=>document.getElementById(id);
 function checkText(text){
  check(text.length<=limit,'El texto supera los 100.000 caracteres. Divide el documento.');
  return text;
 }
 function jpeg(canvas){
  for(const quality of [.91,.79,.64,.48]){
   const url=canvas.toDataURL('image/jpeg',quality);
   if(url.startsWith('data:image/jpeg;base64,')&&url.length<=1100000)return url;
  }
  throw new Error('La imagen ocupa demasiado. Recórtala o reduce su tamaño.');
 }
 function surface(w,h){
  const canvas=document.createElement('canvas');
  canvas.width=Math.max(1,Math.floor(w));canvas.height=Math.max(1,Math.floor(h));
  const ctx=canvas.getContext('2d',{alpha:false});
  ctx.fillStyle='#fff';ctx.fillRect(0,0,w,h);
  return [canvas,ctx];
 }
 async function picture(file){
  const img=new Image(),url=URL.createObjectURL(file);
  try{
   img.src=url;
   try{await img.decode()}catch{throw new Error('No se pudo leer la imagen. Prueba con JPG, PNG o WebP.')}
   const w=img.naturalWidth,h=img.naturalHeight,scale=Math.min(1,1800/Math.max(w,h));
   check(w*h<=56000000,'Imagen demasiado grande. Prueba una versión de menor resolución.');
   const [canvas,ctx]=surface(w*scale,h*scale);
   ctx.drawImage(img,0,0,canvas.width,canvas.height);
   return jpeg(canvas);
  }finally{URL.revokeObjectURL(url)}
 }
 async function pdf(file,left){
  const lib=await import('./pdf.min.mjs');
  lib.GlobalWorkerOptions.workerSrc=new URL('./pdf.worker.min.mjs',document.baseURI).href;
  const task=lib.getDocument({data:new Uint8Array(await file.arrayBuffer()),isEvalSupported:false,useWasm:false,
   useSystemFonts:true,enableXfa:false,maxImageSize:25000000,disableFontFace:true});
  const result={images:[],text:''};
  try{
   const doc=await task.promise;
   check(doc.numPages<=80,'El PDF supera las 80 páginas. Selecciona un fragmento.');
   for(let i=1;i<=doc.numPages;i++){
    const page=await doc.getPage(i);
    const tokens=(await page.getTextContent()).items;
    const text=tokens.map(t=>(t.str||'')+(t.hasEOL?'\n':' ')).join('').replaceAll('\0','').trim();
    let value=text;
    if(!text){
     check(result.images.length<left,'Hay más de cuatro imágenes o páginas sin texto. Divide el PDF o selecciona menos archivos.');
     const view=page.getViewport({scale:1});
     const scale=1750/Math.max(view.width,view.height);
     const area=page.getViewport({scale});
     const [canvas,ctx]=surface(area.width,area.height);
     await page.render({canvasContext:ctx,viewport:area,background:'#fff'}).promise;
     result.images.push(jpeg(canvas));
     value='[Imagen adjunta '+result.images.length+']';
    }
    result.text=checkText(result.text+'Página '+i+'\n'+value+'\n\n');
    page.cleanup();
   }
   return result;
  }catch(err){
   if(err.name==='PasswordException')throw new Error('El PDF está protegido con contraseña.');
   if(err.name==='InvalidPDFException')throw new Error('El PDF no es válido.');
   throw err;
  }finally{await task.destroy()}
 }
 async function officeText(file,kind){
  const zip=await import('./zip.min.mjs');
  const reader=new zip.ZipReader(new zip.BlobReader(file),{useWebWorkers:false,useCompressionStream:true});
  const elements=(n,tag)=>Array.from(n.getElementsByTagNameNS('*',tag));
  const runs=n=>elements(n,'t').map(t=>t.textContent).join('');
  let total=0,text='';
  const append=s=>{text=checkText(text+s+'\n')};
  try{
   const entries=await reader.getEntries();
   check(entries.length<=2500,'El documento contiene demasiados elementos.');
   async function xml(entry){
    check(entry&&!entry.encrypted&&entry.uncompressedSize<=8000000,'Archivo protegido, demasiado grande o no compatible.');
    const chunks=[];
    const sink=new WritableStream({write(chunk){
     total+=chunk.length;
     check(total<=12000000,'El documento descomprimido es demasiado grande.');
     chunks.push(chunk);
    }});
    await entry.getData(sink,{checkSignature:true,useWebWorkers:false});
    const raw=await new Blob(chunks).text();
    check(!/<!DOCTYPE|<!ENTITY/i.test(raw),'Este XML no es compatible.');
    const doc=new DOMParser().parseFromString(raw,'application/xml');
    check(!doc.querySelector('parsererror'),'No se pudo leer la estructura del documento.');
    return doc;
   }
   if(kind==='xlsx'){
    const shared=entries.find(x=>x.filename==='xl/sharedStrings.xml');
    const words=shared?elements(await xml(shared),'si').map(runs):[];
    const sheets=entries.filter(x=>/^xl\/worksheets\/sheet\d+\.xml$/.test(x.filename)).sort(byName);
    for(const entry of sheets){
     const root=await xml(entry);
     if(!elements(root,'c').length)continue;
     append('Hoja '+entry.filename.match(/\d+/)[0]);
     for(const row of elements(root,'row')){
      append(elements(row,'c').map(cell=>{
       const type=cell.getAttribute('t'),v=elements(cell,'v')[0]?.textContent;
       const s=type==='s'?words[Number(v)]:type==='inlineStr'?runs(cell):v??elements(cell,'f')[0]?.textContent??'';
       return (cell.getAttribute('r')||'')+'='+s;
      }).join('\t'));
     }
    }
   }else{
    const parts=entries.filter(x=>kind==='docx'?x.filename==='word/document.xml':/^ppt\/slides\/slide\d+\.xml$/.test(x.filename)).sort(byName);
    for(const entry of parts){
     const content=elements(await xml(entry),'p').map(runs).filter(Boolean).join('\n');
     if(content)append((kind==='pptx'?'Diapositiva '+entry.filename.match(/\d+/)[0]+'\n':'')+content);
    }
   }
   return text;
  }finally{await reader.close()}
 }
 function byName(a,b){return a.filename.localeCompare(b.filename,'en',{numeric:true})}
 async function prepare(file,left){
  const kind=ext(file);
  check(file.size>0,'El archivo está vacío.');
  check(file.size<=15*1024*1024,'El archivo supera el límite de 15 MB.');
  const result={name:file.name.replace(/[\x00-\x1f\x7f/\\\u202a-\u202e\u2066-\u2069]/g,'_').slice(-175)||'Archivo',text:'',images:[]};
  if(images.includes(kind)||['image/png','image/jpeg','image/webp'].includes(file.type)){
   result.images.push(await picture(file));
  }else if(kind==='pdf')Object.assign(result,await pdf(file,left));
  else if(office.includes(kind))result.text=await officeText(file,kind);
  else if(extensions.includes(kind)||file.type.startsWith('text/')){
   check(file.size<=400004,'Archivo demasiado largo. Selecciona hasta 100.000 caracteres.');
   const data=await file.arrayBuffer();
   try{result.text=new TextDecoder('utf-8',{fatal:true}).decode(data)}
   catch{result.text=new TextDecoder('windows-1252').decode(data)}
  }else throw new Error('Formato no admitido. Prueba con PDF, DOCX, XLSX, PPTX, texto o una imagen.');
  check(!result.text.includes('\0')&&(result.images.length||result.text.trim()),'No se encontró texto legible. Prueba con una captura de pantalla.');
  return result;
 }
 let files=[],version=0,working=false,enabled=false;
 function reset(){
  ++version;files=[];working=false;$('pick').value='';$('preview').close();$('detail').replaceChildren();$('filename').textContent='';
  $('app').classList.remove('dragging');draw()
 }
 function view(file){
  const detail=$('detail');detail.replaceChildren();$('filename').textContent=file.name;
  for(const src of file.images){
   const img=make('img');img.src=src;img.alt=file.name;detail.append(img)
  }
  if(file.text)detail.append(make('pre','',file.text));
  $('preview').showModal();detail.scrollTop=0
 }
 function card(file,remove){
  const card=make('div','fileCard'),open=make('button','inspect');
  open.type='button';open.title='Vista previa de '+file.name;open.onclick=()=>view(file);
  if(file.images.length){
   const img=make('img');img.src=file.images[0];img.alt='';open.append(img)
  }else open.append(make('span','format',ext(file).slice(0,5).toUpperCase()));
  const meta=make('span','fileMeta');
  meta.append(make('strong','',file.name),make('small','',[
   file.text?file.text.length.toLocaleString('es-ES')+' caracteres':'',
   file.images.length?file.images.length+(file.images.length>1?' imágenes':' imagen'):''
  ].filter(Boolean).join(' · ')));
  open.append(meta);card.append(open);
  if(remove){
   const clear=action('x','Quitar '+file.name,remove);
   clear.type='button';clear.disabled=working;card.append(clear)
  }
  return card;
 }
 function draw(){
  const tray=$('files');tray.replaceChildren();
  files.forEach((f,i)=>tray.append(card(f,()=>{files.splice(i,1);info();draw()})));
  if(working)tray.append(make('span','processing','Preparando adjuntos…'));
  tray.hidden=!working&&!files.length;
  $('attach').disabled=working||files.length>=4||!!job;
  $('attach').title=enabled?'Adjuntar imágenes o archivos':'Activa los adjuntos en el Mac';
  if(working)$('send').disabled=true;
  else if(!job)$('send').disabled=!!active?.items.at(-1).pending;
  $('main').classList.toggle('hasFiles',!!files.length||working)
 }
 async function add(list){
  if(!list.length||!key||working||job)return;
  if(!enabled)return info('Para enviar archivos, ejecuta Activar-adjuntos.command en el Mac y vuelve a entrar.');
  if(files.length+list.length>4)return info('Puedes adjuntar hasta cuatro archivos por mensaje.');
  const serial=++version,prepared=[...files];
  working=true;info();draw();
  try{
   for(const f of list){
    const count=()=>prepared.reduce((n,x)=>n+x.images.length,0);
    const next=await prepare(f,4-count());
    if(serial!==version)return;
    prepared.push(next);
    check(count()<=4,'Máximo de cuatro imágenes o páginas escaneadas por mensaje.');
    check(prepared.reduce((n,x)=>n+x.text.length,0)<=limit,'Los documentos suman más de 100.000 caracteres. Divide el envío.');
   }
   files=prepared;
   if(!mobile.matches)input.focus()
  }catch(e){
   if(serial===version)info(e.constructor===Error&&/^(El |La |Hay |Este |No |Los |Formato |Máximo |Imagen |Archivo |Se )/.test(e.message)?e.message:'No se pudo leer el archivo. Prueba otro formato o un navegador actualizado.')
  }finally{if(serial===version){working=false;draw()}}
 }
 function init(){
  const picker=$('pick');
  picker.accept=[...images,...office,...extensions,'pdf'].map(x=>'.'+x).join(',');
  $('attach').onclick=()=>enabled?picker.click():info('Ejecuta Activar-adjuntos.command en el Mac y vuelve a entrar.');
  picker.onchange=()=>{const chosen=[...picker.files];picker.value='';add(chosen)};
  $('closePreview').onclick=()=>$('preview').close();
  $('preview').onclose=()=>{$('detail').replaceChildren();$('filename').textContent=''};
  document.addEventListener('paste',e=>{
   if(key&&e.clipboardData?.files.length){e.preventDefault();add([...e.clipboardData.files])}
  });
  document.addEventListener('dragover',e=>{
   if(!e.dataTransfer.types.includes('Files'))return;
   e.preventDefault();if(key&&!job)$('app').classList.add('dragging')
  });
  document.addEventListener('dragleave',e=>{if(!e.relatedTarget)$('app').classList.remove('dragging')});
  document.addEventListener('drop',e=>{
   $('app').classList.remove('dragging');
   if(!e.dataTransfer.files.length)return;
   e.preventDefault();add([...e.dataTransfer.files])
  });
 }
 return {init,reset,draw,card,enable:v=>{enabled=v},get files(){return files},get working(){return working},
  restore:list=>{reset();files=list||[];draw()}};
})();
