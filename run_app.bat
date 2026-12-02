@echo off
setlocal
title PK - BE - IVIVC Simulator
cd /d "%~dp0"
set "IVIVC_PORT=8502"
set "STREAMLIT_PORT_ARGS=--server.port=%IVIVC_PORT% --browser.serverPort=%IVIVC_PORT%"
echo ========================================================
echo   KHOI DONG PHAN MEM PK - BE - IVIVC
echo ========================================================
echo Dang khoi dong IVIVC tren cong %IVIVC_PORT%...

set "APP_PYTHON="
if exist ".venv\Scripts\python.exe" (
    set "APP_PYTHON=.venv\Scripts\python.exe"
) else (
    python.exe -m streamlit version >nul 2>&1
    if not errorlevel 1 set "APP_PYTHON=python.exe"
)

if defined APP_PYTHON (
    "%APP_PYTHON%" -m streamlit run app.py %STREAMLIT_PORT_ARGS%
) else (
    where streamlit.exe >nul 2>&1
    if errorlevel 1 (
        echo Khong tim thay Streamlit trong Python mac dinh hoac tren PATH.
        echo Co the cai thu vien cho du an bang cac lenh sau:
        echo   python -m venv .venv
        echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
        pause
        exit /b 1
    )
    streamlit.exe run app.py %STREAMLIT_PORT_ARGS%
)

set "APP_EXIT=%errorlevel%"
if not "%APP_EXIT%"=="0" (
    echo.
    echo Da xay ra loi khi khoi dong ung dung.
    pause
)
exit /b %APP_EXIT%
