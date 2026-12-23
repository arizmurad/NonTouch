@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title NonTouch Setup
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || goto fail
)
if not exist ".venv\installed" (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
    echo ok>".venv\installed"
)
if not exist ".venv\Scripts\pythonw.exe" goto fail
if not exist "NonTouch.pyw" goto fail
if not exist "NonTouch.ico" goto fail
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $root=(Get-Location).Path; $path=Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'NonTouch.lnk'; $shell=New-Object -ComObject WScript.Shell; $link=$shell.CreateShortcut($path); $link.TargetPath=Join-Path $root '.venv\Scripts\pythonw.exe'; $link.Arguments='NonTouch.pyw'; $link.WorkingDirectory=$root; $link.IconLocation=(Join-Path $root 'NonTouch.ico')+',0'; $link.Description='NonTouch - hands-free mouse and keyboard'; $link.Save(); Write-Host $path" || goto fail
echo ok>".venv\desktop-ready"
echo NonTouch is ready. Open NonTouch from your desktop.
exit /b 0
:fail
echo Setup failed. Check Python 3.12, network access and desktop permissions.
pause
exit /b 1
