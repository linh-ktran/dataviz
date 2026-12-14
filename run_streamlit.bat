@echo off
:: Run script for DataViz App

set "appFile=core\main_app.py"

if not exist "%appFile%" (
    echo ERROR: %appFile% not found.
    pause
    exit /b 1
)

echo Launching Streamlit app...
python -m streamlit run %appFile% --server.headless false --server.address=127.0.0.1
echo:
echo Execution terminated.
pause
