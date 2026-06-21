@echo off
setlocal

cd /d "%~dp0"
set PYTHONPATH=src;%PYTHONPATH%

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m duplicatemanager
) else (
    py -m duplicatemanager
)

endlocal
