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
