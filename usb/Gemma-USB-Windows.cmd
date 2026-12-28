@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "rc=1"
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYLAUNCHER_ALWAYS_INSTALL="
pushd "%SystemRoot%\System32" || exit /b 1
if not exist "%~dp0usb_gemma.py" (
  echo [FALLO] Extrae todo el ZIP en el disco USB.
  goto fin
)
call :python
if defined exe goto menu
echo Se necesita Python 3.10 o posterior para abrir el menu.
set "GEMMA_PY=%~dp0Herramientas\win\python.exe"
if exist "%GEMMA_PY%" goto python_usb
echo No hay Python local ni instalador en este USB.
echo Si estas en el aula sin Internet, vuelve al equipo de preparacion y usa la opcion 4.
echo Solo para la preparacion inicial con Internet y permiso del docente.
choice /C SN /N /M "Descargar Python 3.14 con Internet y aceptar sus condiciones? [S/N] "
if errorlevel 2 goto fin
if not errorlevel 1 goto fin
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $p=$env:GEMMA_PY; [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($p)); Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe' -OutFile ($p+'.tmp'); if((Get-FileHash -LiteralPath ($p+'.tmp') -Algorithm SHA256).Hash -ne '6151191BC5710E215E92EDD214056313415330105E563C8028B78054539DABAE'){exit 1}; [IO.File]::Move($p+'.tmp',$p)"
if errorlevel 1 goto fin
:python_usb
echo Instalador local de Python con Tk. No se usa Microsoft Store ni WinGet.
choice /C SN /N /M "Instalar Python en tu cuenta y aceptar sus condiciones? [S/N] "
if errorlevel 2 goto fin
if not errorlevel 1 goto fin
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; if((Get-FileHash -LiteralPath $env:GEMMA_PY -Algorithm SHA256).Hash -ne '6151191BC5710E215E92EDD214056313415330105E563C8028B78054539DABAE'){throw 'Huella incorrecta. Revisa el USB.'}; $p=Start-Process -FilePath $env:GEMMA_PY -ArgumentList '/passive /norestart InstallAllUsers=0 Include_tcltk=1 Include_launcher=1 InstallLauncherAllUsers=0 PrependPath=1 Include_test=0' -Wait -PassThru; if($p.ExitCode -notin 0,3010){exit 1}"
if errorlevel 1 goto fin
set "PATH=%LocalAppData%\Programs\Python\Launcher;%LocalAppData%\Programs\Python\Python314;%PATH%"
call :python
if not defined exe (
  echo [FALLO] Revisa Python en el capitulo 2. Abre otra consola y repite.
  goto fin
)
:menu
%exe% -I -B -X utf8 "%~dp0usb_gemma.py"
set "rc=%errorlevel%"
:fin
popd
pause
exit /b %rc%

:python
set "exe="
py.exe -3 -I -B -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if "%errorlevel%"=="0" (
  set "exe=py.exe -3"
  exit /b 0
)
powershell.exe -NoProfile -NonInteractive -Command "$p=Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1; if (!$p -or $p.Source -like '*\Microsoft\WindowsApps\python.exe') {exit 1}; & $p.Source -I -B -c 'import sys;sys.exit(sys.version_info < (3,10))'; exit $LASTEXITCODE" >nul 2>&1
if "%errorlevel%"=="0" set "exe=python.exe"
exit /b 0
