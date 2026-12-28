@echo off
setlocal
rem Create the local Python environment and install project dependencies.
cd /d "%~dp0" || exit /b 1
echo Cai moi truong rieng cho PMSM Python. Can Internet de tai thu vien.
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>nul
if not errorlevel 1 (
    py -3 -m venv .venv
) else (
    python -m venv .venv
)
if errorlevel 1 goto error
:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo.
echo DA CAI XONG. Mo CHAY_MO_PHONG.bat de chay toan bo du an.
pause
exit /b 0
:error
echo.
echo KHONG CAI DUOC. Can Python 3.10 tro len va ket noi Internet.
echo Tai Python tai https://www.python.org/downloads/
pause
exit /b 1
