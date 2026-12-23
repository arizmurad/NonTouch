@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -X utf8 read_train.py 2>.venv\reading.log
if errorlevel 1 pause
