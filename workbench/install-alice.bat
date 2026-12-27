@echo off
rem Alice install on Windows: choose models folder, identify hardware,
rem pick a recommended model. Double-click for the window;
rem install-alice.bat --check changes nothing, --add-model adds a model later.
setlocal
if "%~1"=="" (set ARGS=--gui) else (set ARGS=%*)
where py >nul 2>nul && (py "%~dp0install_alice.py" %ARGS%) || (python "%~dp0install_alice.py" %ARGS%)
pause
