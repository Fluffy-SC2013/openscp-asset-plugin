@echo off
set "APP=%BLENDER_PATH%"
if not defined APP if exist "blender\blender.exe" set "APP=%CD%\blender\blender.exe"
if not defined APP for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender 5.*") do if exist "%%~fD\blender.exe" set "APP=%%~fD\blender.exe"
if not defined APP for %%D in (blender.exe) do set "APP=%%~$PATH:D"
if not defined APP if exist "D:\blender\blender.exe" set "APP=D:\blender\blender.exe"
if not defined APP exit /b 1
if not exist "%APP%" exit /b 1
set "BLENDER_PATH=%APP%"
if not defined SC5_PLUGIN_ROOT set "SC5_PLUGIN_ROOT=%~dp0..\SC5"
exit /b 0
