@echo off
rem Starts the fan engine (asks for an administrator) and opens the window.
tasklist /FI "IMAGENAME eq AsusFanEngine.exe" | find /I "AsusFanEngine.exe" >nul || powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0engine.ps1" -Start
if errorlevel 1 exit /b 1
start "" "%~dp0AsusFanController.exe"
