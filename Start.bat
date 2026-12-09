@echo off
cd /d "%~dp0"
py -3 -m venv .venv || goto error
.venv\Scripts\python -m pip install -r requirements.txt || goto error
.venv\Scripts\python app.py
exit /b
:error
pause
