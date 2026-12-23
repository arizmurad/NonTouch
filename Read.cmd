@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -X utf8 read_train.py --passage 2>.venv\passage.log
if errorlevel 1 pause
