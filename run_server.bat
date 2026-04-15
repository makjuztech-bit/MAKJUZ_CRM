@echo off
cd /d "%~dp0"
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo Failed to create venv
        pause
        exit /b 1
    )
)
echo Activating venv...
call venv\Scripts\activate.bat
echo Installing/upgrading dependencies...
"%~dp0venv\Scripts\python.exe" -m pip install --upgrade pip --no-warn-script-location
"%~dp0venv\Scripts\python.exe" -m pip install flask>=3.0.0 pymysql>=1.1.0
echo Starting Makjuz CRM...
echo ========================================
echo Open: http://localhost:5000
echo Login: jv_admin / admin123
echo ========================================
echo DB Note: Ensure MySQL running with root/Sabari@12/makjuz_crm
python app.py
pause
