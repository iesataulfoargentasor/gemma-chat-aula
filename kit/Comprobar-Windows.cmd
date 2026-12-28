@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "rc=1"
if not exist "comprobar.py" (
  echo [FALLO] Extrae todo el ZIP y abre la carpeta gemma-aula.
  goto fin
)
py -3 -E -s -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 goto alternativa
py -3 -E -s -B -X utf8 comprobar.py %*
set "rc=%errorlevel%"
goto fin
:alternativa
python -E -s -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 (
  echo [FALLO] Se necesita Python 3.10 o posterior. Consulta el capitulo 2.
  goto fin
)
python -E -s -B -X utf8 comprobar.py %*
set "rc=%errorlevel%"
:fin
popd
if "%~1"=="" pause
exit /b %rc%
