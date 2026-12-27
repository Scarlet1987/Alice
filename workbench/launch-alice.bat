@echo off
rem Alice cold start on Windows: model, bridge, browser.
setlocal
where py >nul 2>nul && (py "%~dp0launch_alice.py" %*) || (python "%~dp0launch_alice.py" %*)
