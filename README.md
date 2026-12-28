# Tu propio chat con IA local

[Empezar el laboratorio](https://iesataulfoargentasor.github.io/gemma-chat-aula/) · [Kit de prácticas](https://iesataulfoargentasor.github.io/gemma-chat-aula/gemma-aula.zip) · [Memoria de laboratorio](https://iesataulfoargentasor.github.io/gemma-chat-aula/memoria.txt)

Guía en español del IES Ataulfo Argenta. En doce capítulos montarás un chat local, compararás modelos y comprobarás con dos cuentas de prueba cómo se separan los historiales. Después podrás acceder con el móvil por ngrok y servir una segunda interfaz desde GitHub Pages.

## Videoclases

Los doce capítulos de cada itinerario ([Ubuntu 22.04.5](https://iesataulfoargentasor.github.io/gemma-chat-aula/?sistema=ubuntu#videos), [Windows 11](https://iesataulfoargentasor.github.io/gemma-chat-aula/?sistema=win#videos) y [macOS](https://iesataulfoargentasor.github.io/gemma-chat-aula/?sistema=mac#videos)) tienen un índice de pasos, pausa opcional, transcripción y subtítulos en español. Las pantallas son recreaciones didácticas. Cada vídeo va después de los conceptos y antes del cuestionario. El índice de vídeos permite saltar directamente al reproductor. La voz femenina sintética es Ximena Neural (`es-ES-XimenaNeural`), en castellano de España a velocidad normal. Cada paso se narra de forma continua para conservar las pausas naturales.

Para ver una clase sin conexión, descarga el MP4 y el VTT con el mismo nombre base.

En `docs/videos` (Ubuntu) y sus subcarpetas `win` y `mac` se encuentran los MP4, sus portadas JPG, los subtítulos WebVTT y los índices JSON. El generador incorpora las marcas de tiempo y el texto en el manual. Para sustituir una lección actualiza sus cuatro archivos y reconstruye la página.

## Para el alumnado

Empieza en la [introducción](https://iesataulfoargentasor.github.io/gemma-chat-aula/#intro). La guía empieza con [Ubuntu 22.04.5 LTS](https://iesataulfoargentasor.github.io/gemma-chat-aula/?sistema=ubuntu#preparar). Selecciona el sistema del servidor en la introducción o en el menú lateral. Los comandos, las descargas, los vídeos y la plantilla se adaptan al sistema elegido. El navegador recuerda tu elección. La primera prueba funciona sin descargar modelos. Necesitarás Python 3.10 o posterior con Tk y Node.js 22 o posterior.

Utiliza datos ficticios. Guarda las claves en privado. Para publicar tu propio chat sube únicamente el contenido de la carpeta `publica` que genera el kit en el capítulo 10.

## USB común para Windows 11 y Ubuntu 22.04.5

[Descargar gemma-aula-usb.zip](https://iesataulfoargentasor.github.io/gemma-chat-aula/gemma-aula-usb.zip) · [Guía del docente](usb/LEEME.txt)

Extrae el ZIP en un USB de 32 GB o más con 24 GB libres, preferiblemente en exFAT. Abre `Gemma-USB-Windows.cmd` en Windows o ejecuta `bash Gemma-USB-Ubuntu.sh` en Ubuntu. Para preparar o verificar desde el Mac usa `python3 -I -B usb_gemma.py` dentro de `Gemma-USB` con Python 3.9 o posterior.

| Opción | Uso |
| --- | --- |
| 1 | Preparar con Internet los dos Gemma y sus proyectores (18,85 GB) y las herramientas para ambos sistemas (3,31 GB). |
| 4 | Completar un USB anterior. Conserva `Modelos` al actualizar los archivos y `kits`. Descarga solo las herramientas. |
| 3 | Verificar SHA-256 de los 23 archivos de herramientas, cuatro GGUF y dos ZIP. |
| 2 | Instalar en cada portátil desconectado. Reserva 35 GB libres y cierra LM Studio antes de empezar. |

Se han fijado las versiones y las huellas en `kit/usb_gemma.py`. Los instaladores se obtienen directamente de sus proveedores. Los motores llama.cpp 2.90.0 de CPU y CUDA 12 y sus bibliotecas se extraen en la carpeta de motores del usuario. La instalación local utiliza `kit/sin_red.py`. No descarga paquetes y comprueba el inventario antes de continuar. El controlador NVIDIA debe estar instalado para aprovechar CUDA. Si no está disponible se intenta la CPU. El servidor escucha en `127.0.0.1:8080`. El chat y los diagnósticos locales se pueden usar sin conexión. El túnel de ngrok y GitHub Pages requieren Internet.

La referencia es Windows 11 x64 o Ubuntu Desktop 22.04.5 amd64 estándar con Python 3.10 del sistema. En instalaciones mínimas o modificadas la simulación de APT puede detectar dependencias distintas. El instalador evita cambios forzados. Consulta la [guía del docente](usb/LEEME.txt) y las condiciones de uso del software. No publiques los binarios, los modelos ni datos de los equipos.

## Instalación automática en los portátiles del aula

Descarga y extrae el ZIP completo en la cuenta que utilizará la práctica. Abre una terminal en la carpeta que contiene `aula.py`. Usa una sesión gráfica normal, conexión a Internet y autorización para instalar programas.

| Sistema x64 | Consultar sin instalar | Instalar y comprobar |
| --- | --- | --- |
| [Windows 11](docs/gemma-aula-win.zip) | `.\Instalar-Windows.cmd --plan` | `.\Instalar-Windows.cmd` o doble clic |
| [Ubuntu 22.04.5](docs/gemma-aula-ubuntu.zip) | `bash Instalar-Ubuntu.sh --plan` | `bash Instalar-Ubuntu.sh` |

Reserva 30 GB libres. Lee las [condiciones de Gemma](https://ai.google.dev/gemma/terms) y confirma con S. Para repetir en puestos autorizados, `--si` confirma los acuerdos de los programas y modelos y omite la pregunta inicial. Para instalar solo los programas, utiliza `--solo-herramientas`. Se mantienen los permisos de Windows y las peticiones de sudo. El instalador devuelve 0 si se completan todas las fases solicitadas, 1 si falla y 2 por cancelación o argumentos incorrectos. Un fallo del sistema puede devolver su propio código.

- Windows usa WinGet con los identificadores `Python.Python.3.14`, `OpenJS.NodeJS.LTS`, `ElementLabs.LMStudio` y la [ficha oficial de ngrok](https://apps.microsoft.com/detail/9mvs1j51gmk6) en Microsoft Store. Si el centro restringe estas fuentes, consulta los capítulos 2 y 9.
- Ubuntu usa APT con los repositorios configurados y paquetes oficiales x64 de [LM Studio](https://lmstudio.ai/download?os=linux) y [ngrok](https://ngrok.com/download/linux). Si falta Node.js 22 o superior, activa una copia personal compatible o instala [Node.js 24 LTS](https://nodejs.org/dist/v24.24.0/) en `~/node-aula` y añade una línea identificada en `~/.bashrc`. Para actualizar los paquetes fijados, verifica las nuevas huellas oficiales antes de cambiar las URL y las sumas del script.
- Completa la bienvenida si aparece. El aviso sobre `lms` puede aparecer antes del primer inicio. El script conserva los controladores y las credenciales. Solo inicia el servidor local en `127.0.0.1:8080`. Si hay otro servidor, CORS o escucha en la LAN, sigue los avisos antes de repetir.

## Perfiles de LM Studio en los Victus

El programa `modelos.py preparar` usa la [CLI de LM Studio](https://lmstudio.ai/docs/cli/) para descargar las variantes GGUF Q4_0 con visión de [Gemma 3 4B IT QAT](https://huggingface.co/lmstudio-community/gemma-3-4B-it-qat-GGUF) y [Gemma 4 26B A4B IT QAT](https://huggingface.co/lmstudio-community/gemma-4-26B-A4B-it-QAT-GGUF). Son unos 18,85 GB por puesto. Comprueba los dos modelos con una pregunta breve en español y deja el 4B en memoria.

| Cambiar de modelo o recuperar el perfil | Windows 11 | Ubuntu |
| --- | --- | --- |
| 4B · 8192 tokens inicialmente | `py -3 modelos.py 4b` | `python3 modelos.py 4b` |
| 26B · 4096 tokens | `py -3 modelos.py 26b` | `python3 modelos.py 26b` |
| Reintentar descargas y pruebas | `py -3 modelos.py preparar` | `python3 modelos.py preparar` |

Se intenta seleccionar llama.cpp con CUDA. Se procesan las peticiones de una en una. El cálculo usa la memoria libre y `lms load --estimate-only` con 0,8 GiB de margen en la GPU. Se permite una carga por CPU con 4096 tokens. El informe `Perfiles-*.txt` en `Gemma-Informes` indica el reparto solicitado y el contexto comprobado en la API. Comprueba la actividad real de la GPU y mide el rendimiento en los capítulos 3 y 5. El perfil se aplica por instancia. Repite la orden del modelo tras reiniciar o si LM Studio lo ha retirado de memoria. Las cargas automáticas de otras aplicaciones pueden usar valores diferentes.

## Diagnóstico en el aula

Extrae el kit completo y abre la consola de tu sistema en la carpeta `gemma-aula`. Con Python 3.10 o posterior y Node.js LTS 22 o superior podrás hacer el ensayo local. Elige un código de puesto sin datos personales.

| Kit | Preparación sin modelos | Prueba de los Gemma cargados |
| --- | --- | --- |
| [Windows 11](docs/gemma-aula-win.zip) | `.\Comprobar-Windows.cmd --equipo --id PC-03` | `.\Comprobar-Windows.cmd --id PC-03` |
| [Ubuntu 22.04.5](docs/gemma-aula-ubuntu.zip) | `bash Comprobar-Ubuntu.sh --equipo --id PC-03` | `bash Comprobar-Ubuntu.sh --id PC-03` |

El capítulo 4 requiere LM Studio escuchando en 127.0.0.1:8080 y una instancia cargada por modelo con el nombre predeterminado. El diagnóstico prueba el chat con una pasarela en un puerto local temporal, sin cambiar el contexto ni el historial del alumno. La prueba de visión usa una copia JPEG de `muestra.png` y los datos de `notas.txt`.

En el capítulo 12 puedes añadir `--medir` para tres mediciones tras el calentamiento, `--servicio` para comprobar el token en la pasarela local ya activa y `--internet` para verificar el túnel y Pages con permiso y sin enviar credenciales. Si el repositorio de la interfaz tiene otro nombre, indica `--repo NOMBRE`. El informe no registra claves ni respuestas del modelo. Se guarda en `Gemma-Informes` dentro de la carpeta personal o en `informes` dentro del kit si no se puede escribir allí.

Los códigos de salida son 0 si las comprobaciones solicitadas se completaron, incluso con avisos, 1 si hubo fallos y 2 si faltaron pruebas o los parámetros eran incorrectos. La ejecución manual sigue siendo necesaria para comprobar el navegador, los PDF, los controles de escritorio, el acceso móvil y el reinicio.

## Para el profesorado

- **Sesión 1** · Recorrido de un mensaje, preparación del equipo y modelos.
- **Sesión 2** · API, mediciones y elección justificada del modelo. [Datos del experimento](docs/mediciones.csv).
- **Sesión 3** · Chat, cuentas, historial y documentos.
- **Sesión 4** · Túnel y publicación con autorización del centro.
- **Sesión 5** · Arranque, diagnóstico, entrega y cierre. [Rúbrica](https://iesataulfoargentasor.github.io/gemma-chat-aula/#entrega).

Si el aula no permite túneles, realiza los capítulos 1 a 8 y documenta qué verificaciones de la entrega quedan pendientes. El ensayo simulado ayuda a distinguir un fallo de la aplicación de un problema al cargar el modelo.

## Mantenimiento

Edita `manual.txt`, `glosario.txt` y `ayuda.txt` para cambiar los contenidos. Las hojas de estilo y la lógica interactiva están en `docs/assets`. El código de la práctica reside en `kit`. Desde la raíz del repositorio ejecuta en Ubuntu o macOS, o sustituye `python3` por `py -3` en Windows, las siguientes órdenes.

```sh
python3 -B kit/ensayo.py
python3 -B construir.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Abre [la vista previa local](http://127.0.0.1:8000/). El generador reconstruye el HTML, empaqueta una lista explícita de archivos y actualiza la suma SHA-256. GitHub Pages sirve la carpeta `docs` de la rama `main`.

Las fuentes Inter y Manrope y las bibliotecas PDF.js y zip.js se distribuyen con sus licencias en `docs/assets` y `kit/motor/web`, respectivamente. Los modelos se descargan por separado en LM Studio.
