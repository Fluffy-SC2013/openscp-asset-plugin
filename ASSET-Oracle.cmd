@echo off
setlocal
pushd "%~dp0" || exit /b 1
call "concept\find_blender.cmd"
if errorlevel 1 goto missing
if not exist "%SC5_PLUGIN_ROOT%\ny_facade\lot_paint.py" goto editor
"%APP%" -b --factory-startup -Y --python-exit-code 1 -P "concept\oracle_hq.py" -- "%SC5_PLUGIN_ROOT%"
if errorlevel 1 goto failed
echo Oracle HQ A-F complete. Import the six Oracle-*.blend files in OpenSCP.
if /i not "%~1"=="--quiet" start "" "tmp\oracle-hq-builds"
popd
exit /b 0
:missing
echo Install Blender 5.1 or set BLENDER_PATH to blender.exe.
goto failed
:editor
echo Set SC5_PLUGIN_ROOT to the full SC5 Asset Editor 1.35.9 folder containing ny_facade.
:failed
if /i not "%~1"=="--quiet" pause
popd
exit /b 1
