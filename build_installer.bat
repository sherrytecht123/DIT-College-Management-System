@echo off
setlocal
cd /d "%~dp0"

set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if not exist "dist\NationalCollegeManagement\NationalCollegeManagement.exe" (
    echo Missing dist\NationalCollegeManagement\NationalCollegeManagement.exe
    echo Run build_exe.bat first.
    exit /b 1
)

if not exist "%ISCC%" (
    echo Inno Setup Compiler was not found.
    echo Install Inno Setup 6, then run this script again.
    exit /b 1
)

"%ISCC%" "installer\NCST_Setup.iss"
if errorlevel 1 (
    echo.
    echo Installer build failed.
    exit /b 1
)

echo.
echo Installer complete:
echo %CD%\installer\Output\NCST_Setup.exe
endlocal
