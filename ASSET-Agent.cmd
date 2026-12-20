@echo off
setlocal
pushd "%~dp0" || exit /b 1
call "concept\find_blender.cmd"
if errorlevel 1 goto missing
for %%B in ("%BLENDER_PATH%") do set "BIN=%%~dpB"
set "PY="
for /d %%D in ("%BIN%5.*") do if exist "%%~fD\python\bin\python.exe" set "PY=%%~fD\python\bin\python.exe"
if not defined PY set "PY=python"
"%PY%" -X utf8 "concept\agent.py" %*
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
:missing
echo Install Blender 5.1 or set BLENDER_PATH to blender.exe. 1>&2
popd
exit /b 1
