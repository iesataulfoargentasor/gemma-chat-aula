@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem Windows 11 x64. No se cambia la directiva de PowerShell.
set "rc=1"
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYLAUNCHER_ALWAYS_INSTALL="
set "aula_push="
set "modo=%~1"
if not "%~2"=="" goto uso
if not "%modo%"=="" if /i not "%modo%"=="--plan" if /i not "%modo%"=="--si" if /i not "%modo%"=="--solo-herramientas" if /i not "%modo%"=="--usb" goto uso
for %%F in (Comprobar-Windows.cmd comprobar.py modelos.py ensayo.py aula.py motor\pasarela.mjs) do if not exist "%~dp0%%F" (
  echo [FALLO] Extrae todo el ZIP antes de instalar.
  goto fin
)
pushd "%SystemRoot%\System32" || goto fin
set "aula_push=1"
set "ps=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
"%ps%" -NoProfile -NonInteractive -Command "$v=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'; if ([int]$v.CurrentBuildNumber -lt 22000 -or $v.InstallationType -ne 'Client' -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {exit 1}"
if errorlevel 1 (
  echo [FALLO] Usa Windows 11 x64 y una consola de 64 bits.
  goto fin
)
echo Gemma Aula - Preparacion de Windows 11
set "accion=preparar"
if /i "%modo%"=="--usb" goto sin_red
if exist "%~dp0SIN-RED" (
  echo Esta copia procede del USB. Usa su menu o ejecuta py -3 modelos.py 4b.
  goto fin
)
if /i not "%modo%"=="--solo-herramientas" (
  echo Gemma 3 4B y Gemma 4 26B QAT con vision, hasta 18,85 GB. Reutiliza copias compatibles.
  echo https://ai.google.dev/gemma/terms - Motor llama.cpp y servidor solo en 127.0.0.1:8080.
  echo Se alternaran los Gemma inactivos en memoria. Termina tus consultas antes de continuar.
)
echo Sin tokens, tuneles ni cambios de controlador.
call :detectar
if /i "%modo%"=="--plan" (
  set "rc=0"
  goto fin
)
if "%python%%node%%lm%%ngrok%"=="0000" goto confirmar
winget.exe --version
if errorlevel 1 (
  echo [FALLO] Instala o actualiza Instalador de aplicaciones desde Microsoft Store.
  echo Abre otra terminal y repite. Si el centro lo bloquea, consulta el capitulo 2.
  goto fin
)
:confirmar
if /i not "%modo%"=="--si" (
  echo Se usaran WinGet y Microsoft Store. Revisa las condiciones de cada programa.
  echo Microsoft Store puede solicitar la region del equipo.
  choice /C SN /N /M "Tienes permiso y aceptas las condiciones de los programas, modelos y fuentes indicados? [S/N] "
  if errorlevel 2 goto cancelar
  if not errorlevel 1 goto cancelar
)
if "%python%"=="1" (
  call :instalar Python.Python.3.14 winget --scope user --architecture x64 --custom "Include_tcltk=1 Include_launcher=1 InstallLauncherAllUsers=0 PrependPath=1"
  set "PATH=%LocalAppData%\Programs\Python\Launcher;%LocalAppData%\Programs\Python\Python314;%PATH%"
)
if "%node%"=="1" (
  call :instalar OpenJS.NodeJS.LTS winget --architecture x64
  set "PATH=%ProgramFiles%\nodejs;%PATH%"
)
if "%lm%"=="1" call :instalar ElementLabs.LMStudio winget --scope user --architecture x64
if "%ngrok%"=="1" (
  rem Ficha oficial https://apps.microsoft.com/detail/9mvs1j51gmk6
  call :instalar 9MVS1J51GMK6 msstore
  set "PATH=%LocalAppData%\Microsoft\WindowsApps;%PATH%"
)
echo Revisando los programas disponibles...
call :detectar
:comprobar
if "%python%"=="1" (
  echo [FALLO] Revisa la instalacion de Python 3.10 o posterior con Tcl/Tk y el lanzador.
  goto revisar
)
call "%~dp0Comprobar-Windows.cmd" --equipo
if errorlevel 1 goto revisar
if not "%python%%node%%lm%"=="000" goto revisar
if /i "%modo%"=="--solo-herramientas" goto listo
py.exe -3 -E -s -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 goto python_directo
py.exe -3 -E -s -B -X utf8 "%~dp0modelos.py" %accion%
goto resultado
:python_directo
python.exe -E -s -B -X utf8 "%~dp0modelos.py" %accion%
:resultado
if not "%errorlevel%"=="0" (
  echo [FALLO] Revisa la fase de modelos. Puedes repetirla con py -3 modelos.py %accion%.
  goto fin
)
:listo
if "%ngrok%"=="1" goto revisar
echo Preparacion terminada. Abre otra consola para continuar.
echo Revisa los avisos de Gemma-Informes y continua en el capitulo 3.
set "rc=0"
goto fin

:sin_red
py.exe -3 -E -s -B -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 goto sin_red_python
py.exe -3 -E -s -B -X utf8 "%~dp0sin_red.py"
set "rc=%errorlevel%"
goto fin
:sin_red_python
python.exe -E -s -B -X utf8 "%~dp0sin_red.py"
set "rc=%errorlevel%"
goto fin

:detectar
set "python=1"
set "node=1"
set "lm=1"
set "ngrok=1"
py.exe -3 -I -B -c "import sys,tkinter;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if "%errorlevel%"=="0" set "python=0"
if "%python%"=="1" (
  "%ps%" -NoProfile -NonInteractive -Command "$p=Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1; if (!$p -or $p.Source -like '*\Microsoft\WindowsApps\python.exe') {exit 1}; & $p.Source -I -B -c 'import sys,tkinter;sys.exit(sys.version_info < (3,10))'; exit $LASTEXITCODE" >nul 2>&1
  if not errorlevel 1 set "python=0"
)
node.exe -e "process.exit(Number(process.versions.node.split('.')[0]) >= 22 ? 0 : 1)" >nul 2>&1
if "%errorlevel%"=="0" set "node=0"
"%ps%" -NoProfile -NonInteractive -Command "foreach($base in @(($env:LOCALAPPDATA+'\Programs'), $env:ProgramFiles, $env:LOCALAPPDATA)) {if(Test-Path -LiteralPath (Join-Path $base 'LM Studio\LM Studio.exe') -PathType Leaf){exit 0}}; foreach($root in 'HKCU:','HKLM:'){foreach($app in Get-ItemProperty ($root+'\Software\Microsoft\Windows\CurrentVersion\Uninstall\*') -ErrorAction SilentlyContinue){if($app.DisplayName -like 'LM Studio*' -and $app.InstallLocation -and (Test-Path -LiteralPath (Join-Path $app.InstallLocation 'LM Studio.exe') -PathType Leaf)){exit 0}}}; exit 1"
if "%errorlevel%"=="0" set "lm=0"
ngrok.exe version 2>nul | findstr.exe /B /L /C:"ngrok version 3." >nul
if "%errorlevel%"=="0" set "ngrok=0"
if "%python%"=="1" (echo [INSTALAR] Python 3.14 con Tk) else echo [OK] Python y Tk
if "%node%"=="1" (echo [INSTALAR] Node.js LTS) else echo [OK] Node.js
if "%lm%"=="1" (echo [INSTALAR] LM Studio) else echo [OK] LM Studio
if "%ngrok%"=="1" (echo [INSTALAR] ngrok de Microsoft Store) else echo [OK] ngrok 3
exit /b 0

:instalar
echo Instalando %1 ...
winget.exe install --id %1 --source %2 --exact --silent --accept-source-agreements --accept-package-agreements %3 %4 %5 %6 %7 %8
if not "%errorlevel%"=="0" echo [AVISO] Revisa el mensaje de WinGet para %1. Se comprobara el resultado al final.
exit /b 0

:revisar
echo [FALLO] Quedan comprobaciones pendientes. Cierra la consola, abre otra y repite.
echo Si persiste, revisa las rutas y el capitulo 2. Para ngrok consulta el capitulo 9.
goto fin
:cancelar
echo Instalacion cancelada.
set "rc=2"
goto fin
:uso
echo Uso: Instalar-Windows.cmd [--plan o --si o --solo-herramientas o --usb]
set "rc=2"
:fin
if defined aula_push popd
if "%modo%"=="" pause
exit /b %rc%
