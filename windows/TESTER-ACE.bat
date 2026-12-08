@echo off
chcp 65001 >nul
setlocal
rem Runs the whole backend test suite on this Windows machine (OPA included); report in windows\tests-windows.txt
for %%I in ("%~dp0..") do set "ROOT=%%~fI"
set "PATH=%ROOT%\backend;%PATH%"
set PYTHONUTF8=1
cd /d "%ROOT%\backend"
call uv sync --quiet >nul 2>nul
call uv run --no-sync pytest tests -q -rs -p no:cacheprovider > "%~dp0tests-windows.txt" 2>&1
echo exit=%ERRORLEVEL% >> "%~dp0tests-windows.txt"
type "%~dp0tests-windows.txt" | findstr /r "passed failed error exit="
timeout /t 5 >nul
