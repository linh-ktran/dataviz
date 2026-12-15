@echo off
:: Installation script for DataViz (run from scripts\windows, installs from the repo root)

set "pythonInstallerURL=https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe"

echo:
echo Welcome to the DataViz installer
echo This will install Python 3.11+ (if missing) and DataViz with its dependencies.
echo:

set /p choice=Proceed with installation? [y/n]
if /i "%choice%" neq "y" (
    echo Installation cancelled.
    pause
    exit /b 0
)

echo Checking Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python not found.
    echo Downloading and installing Python from %pythonInstallerURL%...
    powershell -Command "& {Invoke-WebRequest -Uri '%pythonInstallerURL%' -OutFile \"$env:TEMP\python_installer.exe\"}"
    start /wait %TEMP%\python_installer.exe /quiet InstallAllUsers=1 PrependPath=1
    echo Python installed. Please close this window and run install.bat again.
    pause
    exit /b 0
) else (
    echo Python is already installed.
)

cd /d "%~dp0\..\.."
if not exist "pyproject.toml" (
    echo ERROR: pyproject.toml not found. Run this script from a full copy of the repository.
    pause
    exit /b 1
)

echo Installing DataViz...
python -m pip install --upgrade pip
python -m pip install .
echo DataViz installed. Start it with run_streamlit.bat.

pause
