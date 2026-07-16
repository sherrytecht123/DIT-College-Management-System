@echo off
setlocal
cd /d "%~dp0"

echo Building NationalCollegeManagement.exe with PyInstaller...

if exist "venv\Scripts\activate.bat" (
    call "venv\Scripts\activate.bat"
)

python -m pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo PyInstaller not found. Installing...
    python -m pip install pyinstaller
)

echo.
echo Collecting static files...
python manage.py collectstatic --noinput
if errorlevel 1 (
    echo.
    echo collectstatic failed.
    exit /b 1
)

python -m PyInstaller --clean --noconfirm desktop_app.spec
if errorlevel 1 (
    echo.
    echo Build failed.
    exit /b 1
)

echo.
echo Build complete:
echo %CD%\dist\NationalCollegeManagement\NationalCollegeManagement.exe
endlocal
