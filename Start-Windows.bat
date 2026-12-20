@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\activate.bat" py -m venv .venv
if errorlevel 1 goto error
call .venv\Scripts\activate.bat
if errorlevel 1 goto error
py -m pip install -r requirements.txt
if errorlevel 1 goto error
echo Open http://127.0.0.1:5000 when the server starts
py app.py
:error
pause
