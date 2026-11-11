@echo off
title Kiemcom_chungkhoan - Remote Server Launcher
color 0A

echo =========================================================================
echo    HE THONG DINH LUONG KIEMCOM_CHUNGKHOAN - REMOTE ACCESS LAUNCHER
echo =========================================================================
echo.

cd /d "%~dp0"

echo [1/2] Dang khoi dong WebApp Streamlit tren cong 8501...
start "Streamlit Server" /min cmd /c "streamlit run app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true"

echo [2/2] Dang khoi tao Duong truyen Public HTTPS (Cloudflare Tunnel)...
echo.
echo =========================================================================
echo    DUONG TRUYEN INTERNET TRUY CAP TU XA:
echo    Luu y: Nhin vao dong ben duoi de lay link https://xxxx.trycloudflare.com
echo =========================================================================
echo.

.\tools\cloudflared.exe tunnel --url http://127.0.0.1:8501
pause

