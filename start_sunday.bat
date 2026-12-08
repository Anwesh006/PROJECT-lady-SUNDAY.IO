@echo off
setlocal
set PYTHON_EXE=C:\Users\biltu\AppData\Local\Python\pythoncore-3.15-64\python.exe
if not exist "%PYTHON_EXE%" set PYTHON_EXE=python

echo Starting Lady Sunday...
start "Lady Sunday Voice" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0sunday\wake_listener.ps1"
"%PYTHON_EXE%" "%~dp0sunday.py"
