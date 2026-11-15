@echo off
title Kiemcom_chungkhoan - Local Terminal (http://localhost:8501/)
color 0B

echo =========================================================================
echo    HE THONG DINH LUONG KIEMCOM_CHUNGKHOAN - PHIEN BAN LOCAL
echo =========================================================================
echo.
echo [*] Dang khoi dong WebApp Streamlit tren cong 8501...
echo [*] Dang tu dong bung man hinh trinh duyet toi: http://localhost:8501/
echo.

cd /d "%~dp0"

:: Tu dong bung man hinh trinh duyet den http://localhost:8501/ sau 2 giay
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://localhost:8501/"

:: Khoi chay Streamlit WebApp
streamlit run app.py --server.port 8501

pause
