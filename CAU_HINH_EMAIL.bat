@echo off
cd /d "%~dp0"
python -m pip install "keyring>=25"
if errorlevel 1 goto failed
python cau_hinh_email.py
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo Configuration failed. Check the message above.
pause
exit /b 1
