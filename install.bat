@echo off
:: Installation script for DataViz App

set "pythonInstallerURL=https://www.python.org/ftp/python/3.9.9/python-3.9.9-amd64.exe"
set "requirementsFilePath=requirements.txt"

echo:
echo Welcome to the Dataviz installer
echo This will install Python (if missing) and all required packages.
echo:

set /p choice=Proceed with installation? [y/n]
if /i "%choice%" neq "y" (
    echo Installation cancelled.
    pause
	exit /b 0
)

:: Check Python
echo Checking Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python not found.
    echo Downloading and installing Python from %pythonInstallerURL%...
    powershell -Command "& {Invoke-WebRequest -Uri '%pythonInstallerURL%' -OutFile \"$env:TEMP\python_installer.exe\"}"
    start /wait %TEMP%\python_installer.exe /quiet InstallAllUsers=1 PrependPath=1
    echo Python installed.
) else (
    echo Python is already installed.
)


:: Check requirements.txt
if not exist "%requirementsFilePath%" (
    echo ERROR: %requirementsFilePath% not found. Cannot install packages.
    pause
    exit /b 1
)


:: Install packages
echo Installing required packages...
python -m pip install --upgrade pip
python -m pip install -r %requirementsFilePath%
echo All packages installed.

pause

