@echo off
setlocal
echo ============================================================
echo   Bussola Sistema PDV - Gerador de Instaladores Windows
echo   Gera: .zip portatil, setup.exe (Inno) e setup.msi (WiX)
echo ============================================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_windows.ps1" %*
set "CODIGO=%ERRORLEVEL%"

echo.
if not "%CODIGO%"=="0" (
    echo [ERRO] O build falhou com codigo %CODIGO%. Veja a mensagem acima.
) else (
    echo [OK] Build concluido! Os arquivos estao na pasta dist\ e dist\instalador\.
)

if /i "%CI%"=="" pause
exit /b %CODIGO%
