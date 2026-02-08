@echo off
cd /d "%~dp0"
echo Starting Django server at http://127.0.0.1:8000/
echo.
echo POS:     http://127.0.0.1:8000/
echo Menu:    http://127.0.0.1:8000/menu/
echo.
echo Press Ctrl+C to stop.
echo.
python manage.py runserver
