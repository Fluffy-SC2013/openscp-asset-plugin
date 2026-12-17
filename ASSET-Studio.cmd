@echo off
cd /d "%~dp0"
python concept\studio.py
if errorlevel 1 pause
