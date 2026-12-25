@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
set "P=.venv\Scripts\python.exe"
"%P%" -m pip install -r requirements.txt || goto error
"%P%" manage.py migrate || goto error
"%P%" manage.py demo || goto error
echo http://127.0.0.1:8000/
"%P%" manage.py runserver 127.0.0.1:8000
:error
pause
