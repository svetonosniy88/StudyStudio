@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo First run Setup.cmd to prepare the Python environment.
    pause
    exit /b 1
)
start "StudyQueues 2.0" ".venv\Scripts\pythonw.exe" -m studyqueues --learning %*
