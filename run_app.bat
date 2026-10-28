@echo off
title PK - BE - IVIVC Simulator
cd /d "%~dp0"
echo ========================================================
echo   KHOI DONG PHAN MEM PK - BE - IVIVC
echo ========================================================
echo Dang mo ung dung tren trinh duyet...
python -m streamlit run app.py
if %errorlevel% neq 0 (
    echo.
    echo Da xay ra loi khi khoi dong ung dung.
    pause
)
