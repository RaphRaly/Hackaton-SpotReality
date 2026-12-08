@echo off
chcp 65001 >nul
setlocal
rem Plan B without any AI: the agent's part is scripted, everything else is the real chain (signatures, Guard,
rem the gateway reading the page, Dana's decision on http://localhost:5173/dana/#tasks, Biscuit, OPA, leak scan).
for %%I in ("%~dp0..") do set "ROOT=%%~fI"
set "PATH=%ROOT%\backend;%PATH%"
set PYTHONUTF8=1
cd /d "%ROOT%\backend"
call uv run --no-sync --quiet python -m spotreality.agent_mcp demo "תזמין לי פיצה משפחתית עם זיתים" http://localhost:5173/pizza-shop.html
pause
