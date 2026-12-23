@echo off
cd /d "%~dp0"
if not exist ".venv\desktop-ready" (
    call "%~dp0Install.cmd" || exit /b 1
)
.venv\Scripts\python.exe main.py %* || goto fail
exit /b 0
:fail
pause
exit /b 1
