@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo ==============================================
echo   DONG GOI HE THONG QUAN LY HOC BONG - EXE
echo ==============================================
echo.

REM Uu tien Python 3.13, sau do 3.12. PyInstaller can phien ban Python duoc ho tro.
set "PY_LAUNCHER="
py -3.13 --version >nul 2>&1
if not errorlevel 1 set "PY_LAUNCHER=py -3.13"
if not defined PY_LAUNCHER (
    py -3.12 --version >nul 2>&1
    if not errorlevel 1 set "PY_LAUNCHER=py -3.12"
)
if not defined PY_LAUNCHER (
    python --version >nul 2>&1
    if not errorlevel 1 set "PY_LAUNCHER=python"
)
if not defined PY_LAUNCHER (
    echo [LOI] Khong tim thay Python. Hay cai Python 3.12 hoac 3.13 va chon Add Python to PATH.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/5] Tao moi truong ao...
    %PY_LAUNCHER% -m venv .venv
    if errorlevel 1 goto :error
)

call ".venv\Scripts\activate.bat"
echo [2/5] Cai dat thu vien...
python -m pip install --upgrade pip
if errorlevel 1 goto :error
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :error

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist HeThongQuanLyHocBong.spec del /q HeThongQuanLyHocBong.spec
if exist CauHinhEmail.spec del /q CauHinhEmail.spec

echo [3/5] Dong goi ung dung chinh...
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name HeThongQuanLyHocBong ^
  --distpath dist --workpath build\main --specpath build\spec ^
  --add-data "%CD%\data;data" ^
  --add-data "%CD%\src\fonts;src\fonts" ^
  --collect-all keyring ^
  --collect-all win32ctypes ^
  --copy-metadata keyring ^
  --hidden-import keyring.backends.Windows ^
  --hidden-import PIL.ImageTk ^
  main.py
if errorlevel 1 goto :error

echo [4/5] Dong goi cong cu cau hinh email OTP...
python -m PyInstaller --noconfirm --clean --onefile --console ^
  --name CauHinhEmail ^
  --distpath dist --workpath build\email --specpath build\spec ^
  --collect-all keyring ^
  --collect-all win32ctypes ^
  --copy-metadata keyring ^
  --hidden-import keyring.backends.Windows ^
  cau_hinh_email.py
if errorlevel 1 goto :error

(
echo @echo off
echo cd /d "%%~dp0"
echo CauHinhEmail.exe
echo pause
) > "dist\CAU_HINH_EMAIL.bat"

copy /y "README_DUNG_EXE.txt" "dist\HUONG_DAN.txt" >nul

echo.
echo [5/5] HOAN TAT!
echo File chinh: dist\HeThongQuanLyHocBong.exe
echo Cau hinh OTP lan dau: dist\CauHinhEmail.exe
echo.
echo Hay gui ca thu muc dist cho nguoi su dung, khong chi gui rieng file EXE,
echo vi can kem cong cu cau hinh OTP va huong dan.
explorer "%CD%\dist"
pause
exit /b 0

:error
echo.
echo [LOI] Dong goi that bai. Hay chup lai noi dung loi trong cua so nay.
pause
exit /b 1
