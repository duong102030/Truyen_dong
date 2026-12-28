@echo off
setlocal
rem Run all experiments in the local environment and open the HTML report.
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    echo Hay chay CAI_DAT_WINDOWS.bat truoc. Moi truong .venv chua ton tai.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" run.py all
if errorlevel 1 (
    echo Co loi. Xem thong bao phia tren va results\run_status.json.
    pause
    exit /b 1
)
start "" "%~dp0results\index.html" || exit /b 1
echo Da hoan tat. Ket qua nam trong thu muc results.
pause
exit /b 0
