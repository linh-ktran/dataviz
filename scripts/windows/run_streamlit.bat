@echo off
:: Run script for DataViz

echo Launching DataViz...
dataviz --server.headless false --server.address=127.0.0.1
if %errorlevel% neq 0 (
    echo ERROR: the "dataviz" command was not found. Run install.bat first.
)
echo:
echo Execution terminated.
pause
