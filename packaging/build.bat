@echo off
setlocal
cd /d "%~dp0.."

if not exist ".venv\Scripts\python.exe" (
  echo Rode primeiro o run.bat para criar o ambiente.
  goto :error
)

if not exist "assets\icon.ico" (
  ".venv\Scripts\python.exe" packaging\make_icon.py
  if errorlevel 1 goto :error
)

echo [1/2] Gerando o executavel com PyInstaller...
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean packaging\CamControl.spec
if errorlevel 1 goto :error

echo [2/2] Gerando o instalador com Inno Setup...
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
  echo Inno Setup 6 nao encontrado.
  echo Instale com: winget install JRSoftware.InnoSetup
  goto :error
)
"%ISCC%" packaging\installer.iss
if errorlevel 1 goto :error

echo.
echo Pronto! Instalador em: dist-installer\
pause
goto :eof

:error
echo.
echo A geracao falhou.
pause
