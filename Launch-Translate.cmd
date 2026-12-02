@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\launcher\Start-Translate.ps1"
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERROR] Setup or startup failed. Exit code: %EXIT_CODE%.
    echo Read the message above, then press any key.
    pause >nul
)
exit /b %EXIT_CODE%
