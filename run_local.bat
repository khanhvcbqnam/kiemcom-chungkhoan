@echo off
title Kiemcom_chungkhoan - Chay Local Tren May
color 0B

echo =========================================================================
echo    HE THONG DINH LUONG KIEMCOM_CHUNGKHOAN - PHIEN BAN LOCAL
echo =========================================================================
echo.
echo Dang khoi dong ung dung va tu dong mo trinh duyet...
echo.

cd /d "%~dp0"
streamlit run app.py

pause

