@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\launcher\Start-Translate.ps1" -ForceSetup -SetupOnly
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" (
    echo [ERROR] Repair failed. Exit code: %EXIT_CODE%.
) else (
    echo [OK] Environment setup completed.
)
pause
exit /b %EXIT_CODE%
