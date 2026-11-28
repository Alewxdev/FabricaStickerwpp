@echo off
rem Windows: clique duas vezes pra abrir a Fabrica de Figurinhas.
rem Na primeira vez ele baixa tudo sozinho (uns 2 a 5 minutos). Nao precisa instalar nada antes.
setlocal
cd /d "%~dp0"
chcp 65001 >nul
title Fabrica de Figurinhas

rem Aberto de dentro do .zip? O Windows copia so este arquivo pra uma pasta temporaria.
if not exist "%~dp0iniciar.py" goto dentro_do_zip

set "PY=%~dp0.ferramentas\python\python.exe"
if exist "%PY%" goto abrir

rem Python portatil oficial (python-build-standalone, da Astral), conferido pelo SHA-256.
rem No Windows ARM usamos a versao x64 (roda por emulacao; o ffmpeg so existe em x64).
set "NOME=cpython-3.12.16+20261110-x86_64-pc-windows-msvc-install_only.tar.gz"
set "URL=https://github.com/astral-sh/python-build-standalone/releases/download/20261110/cpython-3.12.16%%2B20261110-x86_64-pc-windows-msvc-install_only.tar.gz"
set "SHA=e23fe5b16926de1d81661b1a97352e89fb167549c55a6825796ccd0f32ec7f1b"

echo Primeira vez: baixando o Python so pro app (~30 MB)...
if not exist ".ferramentas" mkdir ".ferramentas"
curl.exe -fL --retry 3 --progress-bar -o ".ferramentas\%NOME%" "%URL%"
if errorlevel 1 goto erro_baixar

set "HASH="
for /f "usebackq delims=" %%H in (`powershell -NoProfile -Command "(Get-FileHash -Algorithm SHA256 '.ferramentas\%NOME%').Hash"`) do set "HASH=%%H"
if /i not "%HASH%"=="%SHA%" goto erro_hash

tar -xzf ".ferramentas\%NOME%" -C ".ferramentas"
if errorlevel 1 goto erro_baixar
del ".ferramentas\%NOME%"

:abrir
"%PY%" iniciar.py %*
if errorlevel 1 pause
exit /b

:erro_baixar
echo.
echo Nao consegui baixar o Python. Confira a internet e abra de novo.
echo (Precisa do Windows 10 ou 11.)
pause
exit /b 1

:dentro_do_zip
color 0E
echo.
echo  ============================================================
echo    ATENCAO: voce abriu este arquivo DE DENTRO do .zip
echo  ============================================================
echo.
echo   Assim nao funciona. Faca assim:
echo.
echo     1. Feche esta janela.
echo     2. Na pasta do .zip, clique em "Extrair tudo" (la em cima)
echo        e depois em "Extrair".
echo     3. Na pasta que abrir, de dois cliques em abrir-windows.bat
echo.
pause
exit /b 1

:erro_hash
del ".ferramentas\%NOME%" 2>nul
echo.
echo O download veio diferente do esperado. Por seguranca, parei. Tente de novo.
pause
exit /b 1
