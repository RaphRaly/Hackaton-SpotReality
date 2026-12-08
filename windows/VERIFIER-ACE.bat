@echo off
chcp 65001 >nul
setlocal
rem Checks a running ACE (servers, screens, owner token, keys, OPA and its speed) without changing anything.
for %%I in ("%~dp0..") do set "ROOT=%%~fI"
set "PATH=%ROOT%\backend;%PATH%"
set PYTHONUTF8=1
cd /d "%ROOT%\backend"
call uv run --no-sync --quiet python -m spotreality.selfcheck --wait 5
pause
