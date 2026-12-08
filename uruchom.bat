@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    python -m venv .venv
    if errorlevel 1 goto blad
)
.venv\Scripts\python.exe -c "import numpy; import PySide6.QtWidgets" >nul 2>&1
if errorlevel 1 (
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 goto blad
)
.venv\Scripts\python.exe main.py
if errorlevel 1 goto blad
exit /b 0
:blad
echo Nie udalo sie uruchomic aplikacji. Sprawdz komunikat powyzej.
pause
exit /b 1
