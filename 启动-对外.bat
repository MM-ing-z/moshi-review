@echo off
chcp 65001 >nul
cd /d %~dp0
echo ==========================================
echo   交易复盘系统 - 对外访问模式
echo   请先在 Tailscale 官网登录并安装客户端
echo ==========================================
echo.
echo 当前 Tailscale IP：
tailscale ip -4 2>nul || echo   （未安装 Tailscale 或不在此 PATH 中）
echo.

if "%MOSHI_TOKEN%"=="" (
  set /p MOSHI_TOKEN=请设置访问口令（回车使用 moshi2026）：
  if "%MOSHI_TOKEN%"=="" set MOSHI_TOKEN=moshi2026
)

set MOSHI_HOST=0.0.0.0
set MOSHI_PORT=8765
echo.
echo 访问口令: %MOSHI_TOKEN%
echo 启动后请在其它设备浏览器打开: http://^<上面的Tailscale IP^>:8765
echo.
.venv\Scripts\python.exe src\server.py
pause