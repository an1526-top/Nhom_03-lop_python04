@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 echo Please check Python and your Internet connection.
pause
