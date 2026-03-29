@echo off
chcp 65001 >nul
echo ================================================
echo 新闻语音播报系统 - 启动脚本
echo ================================================
echo.

cd /d "%~dp0"

echo 正在启动服务...
echo.

"C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe" -m uvicorn main:app --host 0.0.0.0 --port 8081 --reload

pause
