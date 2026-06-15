@echo off
cd /d "%~dp0"
py -3 main.py
if errorlevel 1 py main.py
if errorlevel 1 python main.py
pause
