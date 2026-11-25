@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo First run Setup.cmd to prepare the Python environment.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" scripts\sync_studio.py %*
set "sync_result=%errorlevel%"
if "%~1"=="" pause
exit /b %sync_result%
