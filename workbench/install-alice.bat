@echo off
rem Alice install on Windows — one path: gather, prep, install.
rem Double-click, or: install-alice.bat --check  (changes nothing)
setlocal
where py >nul 2>nul && (py "%~dp0install_alice.py" %*) || (python "%~dp0install_alice.py" %*)
pause
