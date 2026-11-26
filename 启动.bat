@echo off
cd /d %~dp0
echo 正在启动交易模式系统...
.venv\Scripts\python.exe src\server.py
pause