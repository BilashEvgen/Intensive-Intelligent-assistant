@echo off
cd /d "%~dp0"
python -m venv venv
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py load_defaults
echo.
echo Gotovo. Zapusk: run_windows.bat
pause
