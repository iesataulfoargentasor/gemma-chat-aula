"""Construye el manual estático y empaqueta solo los ficheros didácticos previstos."""
import html, re, json, zipfile, hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
docs=root/'docs'
def read(file):return (root/file).read_text(encoding='utf-8')
def save(file,content):(docs/file).write_text(content,encoding='utf-8')
esc=html.escape
repo='https://github.com/iesataulfoargentasor/gemma-chat-aula'
def fmt(s):
    s=esc(s)
    s=re.sub(r'\x60([^\x60]+)\x60',r'<code>\1</code>',s)
    s=re.sub(r'\*\*(.*?)\*\*',r'<strong>\1</strong>',s)
    return re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',s)
icons={
'book':'M2 6 12 2l10 4-10 4z M2 11l10 4 10-4 M2 16l10 4 10-4',
'go':'M5 12h14m-6-6 6 6-6 6','download':'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
'menu':'M3 5h18M3 12h18M3 19h18','next':'M9 5l7 7-7 7','copy':'M9 9h11v12H9zM5 16H3V3h12v2',
'pc':'M4 4h16v13H4zM4 17l-3 3h22l-3-3M8 9h8m-8 3h5',
'cloud':'M7 18H6a5 5 0 0 1-1-10 7 7 0 0 1 13 1 4.5 4.5 0 1 1 0 9h-1M12 21V10m-4 4 4-4 4 4',
'lock':'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3',
'chip':'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3M19 9h3m-3 6h3',
'chat':'M3 4h18v13H9l-6 4zM7 9h10m-10 4h6',
'printer':'M6 8V3h12v5M6 17H2V8h20v9h-4M6 14h12v7H6zM17 11h1',
'code':'M7 6l-6 6 6 6m10-12 6 6-6 6M14 3l-4 18',
'tick':'M4 12l5 5L20 6','help':'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M9 9a3 3 0 1 1 4 3l-1 1v1m0 3h.01',
'person':'M8 7a4 4 0 1 0 8 0 4 4 0 1 0-8 0M4 21a8 7 0 0 1 16 0',
'folder':'M2 5h8l2 3h10v12H2z',
'image':'M2 4h20v16H2zM2 17l6-6 5 5 3-3 6 6M15 8a1 1 0 1 0 2 0 1 1 0 1 0-2 0',
'file':'M5 2h10l4 4v16H5zM14 2v5h5M9 12h6m-6 4h6'}
def ico(name):
    return '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[name]+'"/></svg>'
def lanes(*rows):
    return '<div class="lanes">'+''.join('<div>'+''.join(('<i>'+ico('go')+'</i>' if j else '')+'<span>'+ico(k)+'<b>'+fmt(t)+'</b><small>'+fmt(s)+'</small></span>' for j,(k,t,s) in enumerate(row))+'</div>' for row in rows)+'</div>'
def cmd(s,label='Ejemplo',copy=True):
    return '<div class="cmd"><div>'+label+('<button class="copy">'+ico('copy')+'Copiar</button>' if copy else '')+'</div><pre><code>'+esc(s.replace('\\n','\n'))+'</code></pre></div>'
def osview(s,commands=False):
    arr=s.split('|')
    if len(arr)==1:arr*=3
    assert len(arr)==3, s
    return ''.join('<div data-os="'+k+'">'+(cmd(a.strip().replace('PY ',prefix),name) if commands else '<p><b>'+name+' · </b>'+fmt(a)+'</p>')+'</div>' for a,k,name,prefix in zip(arr,['win','mac','ubuntu'],['Windows · PowerShell','macOS · Terminal','Ubuntu · Bash'],['py -3 ','python3 ','python3 ']))
platforms={'ubuntu':'Ubuntu 22.04.5','win':'Windows 11','mac':'macOS'}
def media_dir(os):
    return 'videos/' if os=='ubuntu' else 'videos/'+os+'/'
def downloads(file,ext,label,only=None):
    return ''.join(f'<a class="btn" data-os="{os}" href="{file}-{os}.{ext}" download>{ico("download")}{label} · {name}</a>' for os,name in platforms.items() if not only or only==os)
kit=downloads('gemma-aula','zip','Descargar kit')
osbuttons='<div class="switch system"><button data-system="ubuntu">Ubuntu 22.04.5</button><button data-system="win">Windows 11</button><button data-system="mac">macOS</button></div>'
flow='''<div class="trip"><div class="switch"><button data-trip="normal" aria-pressed="true">Desde Internet</button><button data-trip="local">En local</button><button data-trip="bad">Sin token</button></div><div class="stops">'''
for i,(k,t,u) in enumerate([('pc','Navegador','Escribes tu pregunta'),('cloud','ngrok','Transporta por HTTPS'),('lock','Pasarela','Comprueba tu token'),('chip','LM Studio','Ejecuta Gemma'),('chat','Respuesta','La lees en el chat')]):
    flow+=f'<button data-stop="{i}"><em>{i+1}</em>{ico(k)}<b>{t}</b><small>{u}</small></button>'
flow+='</div><div id="route" aria-live="polite">Pulsa cada etapa para ver su función.</div></div>'
extras={'usb':'<a class="btn" href="gemma-aula-usb.zip" download>'+ico('download')+'Descargar kit USB · sin Internet</a>',
'descargawin':downloads('gemma-aula','zip','Descargar kit','win'),
'descargaubuntu':downloads('gemma-aula','zip','Descargar kit','ubuntu'),
'hero':'''<div class="cover"><div><div class="eyebrow">Laboratorio guiado</div><h1>Tu propio chat<br>con IA local</h1><p>Construye Gemma Chat paso a paso. Ejecuta la IA en tu ordenador y úsala desde el móvil con tu propia clave.</p><div class="buttons"><a class="btn primary" href="#preparar">Empezar '''+ico('go')+'</a>'+kit+'''</div></div><img src="assets/portada.jpg" width="1120" height="840" alt="Un portátil y un móvil conectados a un servidor protegido"></div>''',
'ubuntu':'<section data-os="ubuntu" class="ubuntu"><strong class="osmark">Ubuntu 22.04.5 · HP Victus</strong>',
'fin':'</section>',
'memoriaGPU':lanes([('pc','Intel integrada','Escritorio y pantalla'),('image','Interfaz de LM Studio','Ventana del chat')],[('chip','Core i7','32 GiB de RAM'),('code','llama.cpp con CUDA','Reparte las capas'),('chip','RTX 3060 Mobile','VRAM dedicada')]),
'flow':flow,'os':osbuttons,'download':kit,
'model':'<div class="model">'+''.join(f'<div><b>{k}</b><span>{v}</span></div>' for k,v in [('Gemma 4','Familia'),('26B','Parámetros totales'),('A4B','Activos por token'),('IT','Instrucciones'),('QAT','Cuantización')])+'</div>',
'url':'<div class="model url">'+''.join(f'<div><b>{k}</b><span>{v}</span></div>' for k,v in [('http://','Protocolo'),('127.0.0.1','Equipo'),(':8080','Puerto'),('/api/v1/models','Ruta')])+'</div>',
'calc':'<div class="calc"><h3>Calcula tu mediana</h3><p>Introduce tus tres velocidades en tokens/s. Los valores iniciales son un ejemplo.</p><div>'+''.join(f'<label>Prueba {i+1}<input inputmode="decimal" value="{n}" maxlength="9"></label>' for i,n in enumerate(['27,85','26,28','26,17']))+'<output aria-live="polite">26,28 tokens/s</output></div><small>La mediana es el valor central una vez ordenadas las tres mediciones.</small></div>',
'ratio':'<div class="calc" id="comparar"><h3>¿Cuánto cambia la velocidad?</h3><p>Introduce las dos medianas obtenidas en tokens/s.</p><div><label><span id="roundA">CPU</span><input inputmode="decimal" maxlength="9"></label><label><span id="roundB">CUDA</span><input inputmode="decimal" maxlength="9"></label></div><output aria-live="polite">Faltan las dos mediciones.</output></div>',
'bench':'''<figure><figcaption>Velocidad sostenida · tokens por segundo</figcaption>'''+''.join(f'<div class="bar"><span>{k}</span><div><i style="width:{n*2}%"></i></div><b>{str(n).replace(".",",")}</b></div>' for k,n in [('Qwen3 30B · MLX 4 bits',35.32),('Gemma 4 26B · MLX QAT',26.28),('Qwen3 30B · GGUF Q3_K_S',16.11)])+'''<small>Escala de 0 a 50 · tres repeticiones por modelo · LM Studio 0.4.32 · <a href="mediciones.csv" download>Ver las nueve mediciones</a></small></figure>''',
'ports':lanes([('pc','Navegador','Envía el mensaje'),('lock','Puerto 8788','Valida el token'),('chip','Puerto 8080','Consulta a Gemma')]),
'accounts':lanes(*[[('person',persona,'Token individual'),('lock','Pasarela','Identifica a '+persona),('folder',chat,'Historial privado')] for persona,chat in [('Azul','Faro'),('Verde','Río')]]),
'attach':lanes([('file','Documento','DOCX o PDF con texto'),('pc','Navegador','Extrae el texto'),('chip','Gemma','Recibe el contenido')],[('image','Imagen','Foto o página escaneada'),('pc','Navegador','Optimiza la imagen'),('chip','Gemma con visión','Interpreta la figura')]),
'keys':lanes([('person','Invitado','Token de Gemma'),('lock','Pasarela','Identifica su historial')],[('pc','Agente de ngrok','Authtoken de ngrok'),('cloud','Servicio ngrok','Identifica al dueño del túnel')]),
'tree':lanes([('folder','publica','Interfaz y recursos web'),('cloud','GitHub Pages','Comparte solo estos archivos')],[('lock','.gemma-aula','Configuración e historiales'),('pc','Ordenador privado','Nunca subas esta carpeta')]),
'template':downloads('memoria','txt','Plantilla de memoria'),
'matrix':'<fieldset class="checks"><legend>Lista de comprobación</legend>'+''.join('<label><input type="checkbox" data-test="'+str(i)+'">'+t+'</label>' for i,t in enumerate(['LM Studio responde en español y 8080 es local.','El cliente autorizado obtiene 200 y el resto 401.','Azul y Verde ven historiales distintos.','La renovación conserva los mensajes y anula el token anterior.','Imagen y documento se interpretan juntos.','Las dos direcciones recuperan la misma conversación.','El dominio se conserva tras reiniciar.','He detenido el acceso de prueba y revisado las evidencias.']))+'</fieldset>'}
for os in ('win','mac'):
    extras[os]=f'<section data-os="{os}" class="ubuntu"><strong class="osmark">{platforms[os]}</strong>'
for key,file in [('gloss','glosario.txt'),('help','ayuda.txt')]:
    block='<input id="buscar" type="search" aria-label="Buscar en el glosario" placeholder="Busca un término o una definición…"><p id="coin" role="status"></p>' if key=='gloss' else osbuttons
    for line in read(file).splitlines():
        a,b=line.split('|')
        scope=next((k for label,k in [('Ubuntu ·','ubuntu'),('Windows ·','win'),('macOS ·','mac'),('AppImage','ubuntu'),('Bash','ubuntu'),('PowerShell','win'),('Zsh','mac')] if a.startswith(label)),None)
        attr=f' data-os="{scope}"' if scope else ''
        if a=='CUDA':attr=' data-exclude="mac"'
        block+='<details'+attr+'><summary>'+fmt(a)+'</summary><p>'+fmt(b)+'</p>'
        if a.startswith('Autenticación'):
            block+=osview("$secreto = Read-Host 'Token interno de LM Studio' -AsSecureString\\n$env:LM_STUDIO_API_TOKEN = [System.Net.NetworkCredential]::new('', $secreto).Password|read -s 'LM_STUDIO_API_TOKEN?Token interno de LM Studio: '\\nexport LM_STUDIO_API_TOKEN|read -r -s -p 'Token interno de LM Studio: ' LM_STUDIO_API_TOKEN\\necho\\nexport LM_STUDIO_API_TOKEN",True)
        if a.startswith('401'):block+=osview('PY aula.py renovar',True)
        block+='</details>'
    extras[key]=block
chapters=[]
for line in read('manual.txt').splitlines():
    if line.startswith('@'):
        slug,nav,title,minutes=line[1:].split('|');chapters.append((slug,nav,title,int(minutes),[]))
    elif line.strip():chapters[-1][-1].append(line)
def body(lines):
    out='';group=''
    for s in lines+['']:
        tag='table' if s.startswith('|') else 'ol' if re.match(r'\d+ ',s) else ''
        if group and group!=tag:out+=('</tbody></table></div>' if group=='table' else '</ol>')
        if tag=='table':
            head=group!=tag
            td='th' if head else 'td'
            if head:out+='<div class="scroll"><table><thead>'
            out+='<tr>'+''.join('<'+td+'>'+fmt(x)+'</'+td+'>' for x in s[1:].split('|'))+'</tr>'
            if head:out+='</thead><tbody>'
        elif tag=='ol':
            if group!=tag:out+='<ol start="'+s.split(' ',1)[0]+'">'
            out+='<li>'+fmt(s.split(' ',1)[1])+'</li>'
        elif s.startswith('!'):out+=extras[s[1:]]
        elif s.startswith('>'):out+=osview(s[1:],True)
        elif s.startswith('%'):out+=osview(s[1:])
        elif s.startswith('^'):out+=cmd(s[1:],'Windows · PowerShell')
        elif s.startswith('&'):out+=cmd(s[1:],'macOS · Terminal')
        elif s.startswith('$'):out+=cmd(s[1:],'Ubuntu · Bash')
        elif s.startswith(':bash admin-mac/'):out+=cmd(s[1:],'Solo macOS · Terminal')
        elif s.startswith(':'):out+=cmd(s[1:],'Ejemplo para leer' if s.startswith(':POST') else 'Para probar en el chat',not s.startswith(':POST'))
        elif s.startswith('### '):out+='<h3>'+fmt(s[4:])+'</h3>'
        elif s.startswith('## '):out+='<h2>'+fmt(s[3:])+'</h2>'
        elif s.startswith(('+','~')):out+='<div class="note '+('warn' if s[0]=='~' else '')+'"><b>'+('Atención' if s[0]=='~' else 'Ten en cuenta')+'</b>'+fmt(s[1:])+'</div>'
        elif s.startswith('?'):
            q,u,v,w,right,solution=s[1:].split('|')
            out+='<div class="quiz" data-right="'+right+'"><div class="eyebrow">Comprueba lo aprendido</div><h3>'+fmt(q)+'</h3>'+''.join('<button><i>'+letter+'</i>'+fmt(a)+'</button>' for letter,a in zip('ABC',[u,v,w]))+'<p class="feedback" aria-live="polite"></p><p class="solution">'+fmt(solution)+'</p></div>'
        elif s.startswith('='):out+='<label class="complete"><input type="checkbox" data-check><span><b>Puedo avanzar</b>'+fmt(s[1:])+'</span></label>'
        elif s:out+='<p>'+fmt(s)+'</p>'
        group=tag
    return out
def indice_videos():
    return '<article id="videos"><h1>Videoclases de Gemma Chat</h1>'+osbuttons+''.join(index_for(os,name) for os,name in platforms.items())+'</article>'

def index_for(os,name):
    folder=media_dir(os)
    short=name.split()[0]
    cards=[]
    total=0
    for i,(slug,nav,_,_,_) in enumerate(chapters[:12],1):
        code=f'{i:02}'
        item=json.loads(read('docs/'+folder+code+'.json'))
        dur=round(item['duration'])
        total+=item['duration']
        cards.append(f'''<div class="vitem"><a class="openVid" href="#video-{code}"><img width="1280" height="720" loading="lazy" src="{folder}{code}.jpg" alt=""><span>{code} · {esc(nav)} · {dur//60}:{dur%60:02}</span><b>{esc(item['title'])}</b></a><div><a download="Gemma-{short}-{code}.mp4" href="{folder}{code}.mp4?v=os3" aria-label="Descargar vídeo {code} en MP4">MP4</a><a href="{folder}{code}.vtt?v=os3" download="Gemma-{short}-{code}.vtt" aria-label="Descargar subtítulos del vídeo {code}">Subtítulos</a></div></div>''')
    return f'''<div data-os="{os}"><div class="eyebrow">{name} · 12 vídeos · {round(total/60)} min</div><p>Elige una lección para ir directamente al vídeo. Si prefieres estudiar primero los conceptos, entra por el itinerario de capítulos. Puedes repetir un paso, activar la pausa automática o leer la transcripción. Para ver una clase sin conexión, guarda el MP4 y sus subtítulos en la misma carpeta.</p><div class="vgrid">'''+''.join(cards)+'</div></div>'

def video(index):
    versions=''.join(player(index,os,name) for os,name in platforms.items())
    return f'<div class="lessonSet" id="video-{index+1:02}" tabindex="-1">{versions}</div>'

def player(index,os,name):
    short=name.split()[0]
    code=f'{index+1:02}'
    prefix=media_dir(os)+code
    m=json.loads(read('docs/'+prefix+'.json'))
    def reloj(t):return f'{int(t)//60}:{int(t)%60:02}'
    t=esc(m['title'])
    for ext in ('.jpg','.mp4','.vtt'):
        assert (docs/(prefix+ext)).stat().st_size>100
    items=''.join(f'<button type="button" data-time="{start}"><span>{reloj(start)}</span>{esc(step)}</button>' for start,step,_ in m['chapters'])
    paragraphs=''.join(f'<p><b>{esc(step)}. </b>{esc(words)}</p>' for _,step,words in m['chapters'])
    return f'''<section class="lesson" data-os="{os}" aria-label="Videoclase {code} en {name}">
    <div class="lessonTop"><div><div class="eyebrow">Vídeo {code} · {name} · {reloj(round(m['duration']))}</div><h2>{t}</h2></div>
    <a class="saveMP" href="{prefix}.mp4?v=os3" download="Gemma-{short}-{code}.mp4">{ico('download')}Descargar MP4</a></div>
    <div class="lessonBody"><video aria-label="{t}" controls playsinline preload="none" width="1280" height="720" poster="{prefix}.jpg" src="{prefix}.mp4?v=os3">
    <track kind="captions" label="Español (España)" srclang="es-ES" src="{prefix}.vtt?v=os3">Puedes descargar el vídeo en formato MP4.</video>
    <div class="moments" role="group" aria-label="Ir a un paso de la videoclase">{items}</div></div>
    <div class="lessonFoot"><label><input type="checkbox" class="stepPause"> Pausar al terminar cada paso</label><a href="{prefix}.vtt?v=os3" download="Gemma-{short}-{code}.vtt">Subtítulos en español</a></div>
    <details><summary>Leer la transcripción</summary>{paragraphs}</details>
    <small>Guía con pantallas recreadas y voz femenina sintética en castellano de España. La interfaz puede variar con la versión instalada.</small>
    </section>'''


save('assets/logo.svg','<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" fill="#1255dc" rx="8"/><path d="M5 11 16 6l11 5-11 5zm0 5 11 5 11-5M5 21l11 5 11-5" fill="none" stroke="white" stroke-width="2.4" stroke-linejoin="round"/></svg>')
page='''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Aprende a montar una IA local con LM Studio, Gemma, un chat con archivos, historial privado, ngrok y GitHub Pages."><title>Gemma Chat · Aula IA</title><link rel="icon" href="assets/logo.svg"><link rel="stylesheet" href="assets/manual.css?v=os3"><script defer src="assets/manual.js?v=os3"></script></head><body>
<a class="skip" href="#contenido">Saltar al contenido</a><header><div class="top"><button id="menu" aria-label="Abrir itinerario" aria-expanded="false">'''+ico('menu')+'''</button><a class="brand" href="#intro">'''+ico('book')+'''Aula IA</a><span class="school">IES Ataulfo Argenta</span><nav><a href="#intro">Guía</a><a href="#videos">Vídeos</a><a href="#glosario">Glosario</a><a href="#ayuda">Ayuda</a><button id="print" aria-label="Imprimir todo el manual" title="Imprimir todo el manual">'''+ico('printer')+'</button><a class="github" href="'+repo+'" target="_blank" rel="noopener">'+ico('code')+'''GitHub</a></nav></div></header>
<div id="layout"><button id="shade" aria-label="Cerrar itinerario"></button><aside><div class="eyebrow">Itinerario</div><div class="count">Progreso del manual <b id="percent">0 %</b></div><progress id="progress" value="0" max="12" aria-label="Progreso"></progress><small id="state">0 de 12 capítulos</small><nav aria-label="Capítulos">'''
for i,(slug,nav,title,minutes,lines) in enumerate(chapters):
    if minutes:page+=f'<a href="#{slug}"><span>{i+1}</span>{nav}'+ico('next')+'</a>'
page+='</nav><div class="sideSys">Sistema operativo'+osbuttons+'</div><button id="reset">Reiniciar progreso</button></aside><main id="contenido" tabindex="-1">'
for i,(slug,nav,title,minutes,lines) in enumerate(chapters):
    page+='<article id="'+slug+'">'
    if i:page+='<div class="eyebrow">'+(f'Capítulo {i+1:02d} de 12 &nbsp; / &nbsp; {minutes} min' if minutes else 'Referencia')+'</div><h1>'+title+'</h1>'
    if i<12:
        quizzes=[k for k,line in enumerate(lines) if line.startswith('?')]
        if len(quizzes)!=1:
            raise ValueError(f'El capítulo {slug} debe tener un cuestionario.')
        k=quizzes[0]
        page+=body(lines[:k])+video(i)+body(lines[k:])
    else:page+=body(lines)
    page+='<div class="bottom">'
    if i:page+='<a href="#'+chapters[i-1][0]+'">← '+chapters[i-1][1]+'</a>'
    if i<11:page+='<a class="btn primary" href="#'+chapters[i+1][0]+'">'+chapters[i+1][1]+ico('go')+'</a>'
    else:page+='<a class="btn" href="#intro">Volver a la guía</a>'
    page+='</div></article>'
page+=indice_videos()+'</main></div></body></html>'
save('index.html',page)
diagnostics={'win':'Comprobar-Windows.cmd','ubuntu':'Comprobar-Ubuntu.sh'}
installers={'win':'Instalar-Windows.cmd','ubuntu':'Instalar-Ubuntu.sh'}
support=['sin_red.py','usb_gemma.py','modelos.py','comprobar.py','muestra-prueba.jpg']
files=list(installers.values())+support+list(diagnostics.values())+['aula.py','panel.py','ensayo.py','lanzador.py','ubuntu.py','muestra.png','notas.txt','escaneado.pdf','prueba.pdf','LEEME.txt']+['motor/'+s for s in '__init__.py pasarela.mjs usuarios.mjs historial.mjs adjuntos.mjs empaquetar.py gestionar.py'.split()]+['motor/web/'+s for s in 'index.html chat.js chat.css adjuntos.js gemma.svg valle.svg valle-movil.svg pdf.min.mjs pdf.worker.min.mjs zip.min.mjs pdf-license.txt zip-license.txt'.split()]+['admin-mac/'+s for s in 'Editor.swift Gemma.swift Modelo.swift Vistas.swift Info.plist panel.py compilar.sh Gemma.icns'.split()]
with zipfile.ZipFile(docs/'gemma-aula.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in files:
        p=root/'kit'/name
        assert p.is_file() and not p.is_symlink()
        data=p.read_bytes()
        assert not re.search(rb'https://(?!ejemplo\.)[\w-]+\.ngrok-free\.dev|/Users/|token\.local|BEGIN PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{28}',data),name
        if not name.endswith('.min.mjs'):assert not re.search(rb'[0-9a-f]{64}',data),name
        if name.endswith('.cmd'):
            data=data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
        info=zipfile.ZipInfo('gemma-aula/'+name)
        if name in (diagnostics['ubuntu'],installers['ubuntu']):info.external_attr=0o100755<<16
        info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,data)
save('SHA256.txt',hashlib.sha256((docs/'gemma-aula.zip').read_bytes()).hexdigest()+'  gemma-aula.zip\n')
print(len(chapters),'secciones,',len(files),'archivos en el kit')

# El paquete común sigue disponible para enlaces antiguos.
checks=(docs/'SHA256.txt').read_text()
for os,name in platforms.items():
    out=docs/f'gemma-aula-{os}.zip'
    skip={'ubuntu.py'} if os!='ubuntu' else set()
    with zipfile.ZipFile(docs/'gemma-aula.zip') as common, zipfile.ZipFile(out,'w') as bundle:
        for info in common.infolist():
            file=info.filename.split('/',1)[1]
            if file in installers.values() and installers.get(os)!=file:continue
            if file in diagnostics.values() and diagnostics.get(os)!=file:continue
            if file in support and os not in diagnostics:continue
            if file in skip or (os!='mac' and file.startswith('admin-mac/')):continue
            data=common.read(info)
            if file=='LEEME.txt':
                text=data.decode()
                text=text[:text.index('En Ubuntu y macOS')]+f'Ruta de {name} · https://iesataulfoargentasor.github.io/gemma-chat-aula/?sistema={os}#preparar\nEjecuta cada orden en la carpeta que contiene aula.py.\n\n'+text[text.index('1. python3 ensayo.py'):]
                if os=='ubuntu':text=text.replace('1. python3 ensayo.py','Primero ejecuta python3 ubuntu.py para revisar las herramientas y la GPU.\n1. python3 ensayo.py')
                if os!='mac':text='\n'.join(line for line in text.split('\n') if 'Apple Silicon' not in line)
                if os=='win':text=text.replace('python3 ','py -3 ')
                if os in installers:
                    install=('bash ' if os=='ubuntu' else '.\\')+installers[os]
                    intro=f"""INSTALACIÓN AUTOMÁTICA · Capítulo 2
Usa una cuenta normal con permiso del docente e Internet.
Para consultar los cambios sin instalar, ejecuta {install} --plan
Para instalar, ejecuta {install} y confirma con S.
Se revisan Python con Tk, Node.js, LM Studio y ngrok. Completa la bienvenida
de LM Studio si aparece. Omite las descargas sugeridas por la aplicación.
En el modo normal se descargan ambos Gemma QAT con visión (18,85 GB).
Para trabajar sin Internet prepara el kit USB universal con la opción 1.
Si ya tienes los modelos usa la opción 4 para añadir solo los programas.
Verifica la unidad con 3 e instala desde el USB con 2. Reserva 35 GB en el PC.
En una copia local SIN-RED consulta LEEME-USB.txt y usa el menú del USB.
Lee https://ai.google.dev/gemma/terms antes de aceptar. Para excluir los
modelos y el servidor, añade --solo-herramientas a la orden de instalación.
El servidor se inicia en 127.0.0.1:8080. Se prueban los dos modelos por turnos.
Consulta Gemma-Informes. Queda cargado el 4B. Para cambiar, cierra las
consultas y usa una de estas órdenes en la carpeta del kit.
{'py -3' if os=='win' else 'python3'} modelos.py 26b
{'py -3' if os=='win' else 'python3'} modelos.py 4b
Cada carga reaplica el perfil. No instala controladores, no abre túneles
y no genera ni cambia tus claves.

"""
                    text=text.replace('Necesitas Python',intro+'Necesitas Python',1)
                if os in diagnostics:
                    cmd='bash Comprobar-Ubuntu.sh' if os=='ubuntu' else r'.\Comprobar-Windows.cmd'
                    text+="""\nCOMPROBAR EL PORTÁTIL · Ejecuta en la carpeta extraída. Usa una cuenta normal.
Antes de empezar, abre la terminal del capítulo 2 y sustituye PC-03 por el número del puesto.
"""+cmd+""" --equipo --id PC-03

Después del capítulo 4, carga Gemma e inicia LM Studio solo en 127.0.0.1:8080.
"""+cmd+""" --id PC-03

Opciones adicionales
--medir añade tres pruebas de velocidad tras un calentamiento.
--servicio requiere la pasarela en 8788 y pide el token del chat solo en la consola local.
--internet comprueba el túnel ya activo y Pages sin enviar claves. Solo con permiso.
--repo NOMBRE indica otro repositorio de Pages. El predeterminado es gemma-chat.

Consulta los informes TXT en Gemma-Informes dentro de tu carpeta personal.
Un aviso indica una limitación. Pendiente significa que falta una comprobación.
Comprueba manualmente el navegador, los PDF, el móvil, la GPU y el reinicio.
La guía del capítulo 12 explica la prueba final. No publiques los informes.
"""
                data=text.encode()
            bundle.writestr(info,data)
    checks+=hashlib.sha256(out.read_bytes()).hexdigest()+'  '+out.name+'\n'
    template=read('docs/memoria.txt').replace('MEMORIA DE LABORATORIO','MEMORIA DE LABORATORIO · '+name)
    if os=='win':template=template.replace('Si trabajas con el HP Victus','Si dispones de una NVIDIA')
    if os=='mac':
        template=template[:template.index('Si trabajas con el HP Victus')]+"""Registra el chip, la memoria unificada, la presión de memoria y el intercambio usado.
Ronda A ______ tokens/s    Ronda B ______ tokens/s    B ÷ A ______
Compara dos contextos en la misma variante. Si solo puedes probar uno, explica el motivo.
"""+template[template.index('Modelo | formato'):]
    save(f'memoria-{os}.txt',template)
# El USB contiene las dos ediciones ya verificadas. Nunca se empaquetan los pesos.
assets = {}
hashes = {}
for platform in ('ubuntu','win'):
    name = f'gemma-aula-{platform}.zip'
    raw = (docs/name).read_bytes()
    hashes[name] = hashlib.sha256(raw).hexdigest().upper()
    assets['kits/'+name] = raw
for name in ['Gemma-USB-Windows.cmd','Gemma-USB-Ubuntu.sh','LEEME.txt']:
    raw = read('usb/'+name).encode()
    assets[name] = raw.replace(b'\n',b'\r\n') if name.endswith('.cmd') else raw
src = read('kit/usb_gemma.py')
assert src.count('KITS = {}')==1
assets['usb_gemma.py'] = src.replace('KITS = {}','KITS = '+repr(hashes)).encode()
usb = docs/'gemma-aula-usb.zip'
with zipfile.ZipFile(usb,'w') as bundle:
    for name,raw in assets.items():
        info = zipfile.ZipInfo('Gemma-USB/'+name)
        info.external_attr = (0o100755 if name.endswith('.sh') else 0o100644)<<16
        info.compress_type = zipfile.ZIP_DEFLATED
        bundle.writestr(info,raw)
checks+=hashlib.sha256(usb.read_bytes()).hexdigest()+'  '+usb.name+'\n'
save('SHA256.txt',checks)
