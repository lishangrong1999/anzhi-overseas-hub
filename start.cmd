@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" anzhi_hub.py %*
    exit /b %errorlevel%
)

where py >nul 2>&1
if %errorlevel%==0 (
    py -3 anzhi_hub.py %*
    exit /b %errorlevel%
)

where python >nul 2>&1
if %errorlevel%==0 (
    python anzhi_hub.py %*
    exit /b %errorlevel%
)

echo [安之 AI 海外社媒工作台] 请先安装 Python 3.10+ (https://www.python.org/downloads/) 并勾选 "Add Python to PATH"。
pause
exit /b 1
