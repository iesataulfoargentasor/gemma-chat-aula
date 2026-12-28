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
echo Se necesita Python 3.10 o posterior para abrir el menu del USB.
choice /C SN /N /M "Con permiso del docente, instalar Python 3.14 via WinGet y aceptar sus condiciones? [S/N] "
if errorlevel 2 goto fin
if not errorlevel 1 goto fin
winget.exe install --id Python.Python.3.14 --source winget --exact --silent --scope user --architecture x64 --accept-package-agreements --accept-source-agreements --custom "Include_tcltk=1 Include_launcher=1 InstallLauncherAllUsers=0 PrependPath=1"
set "PATH=%LocalAppData%\Programs\Python\Launcher;%LocalAppData%\Programs\Python\Python314;%PATH%"
call :python
if not defined exe (
  echo [FALLO] Revisa Python y WinGet en el capitulo 2. Abre otra consola y repite.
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
