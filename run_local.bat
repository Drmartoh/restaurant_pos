@echo off
cd /d "%~dp0"
echo Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
  echo Failed to install. Try: pip install Django django-htmx Pillow python-dotenv django-environ
  pause
  exit /b 1
)
echo.
echo Creating migrations...
python manage.py makemigrations
echo.
echo Applying migrations...
python manage.py migrate
echo.
echo Loading sample data (demo user + products)...
python manage.py seed_data
echo.
echo Starting server at http://127.0.0.1:8000/
echo Login: demo / demo123
echo.
python manage.py runserver
