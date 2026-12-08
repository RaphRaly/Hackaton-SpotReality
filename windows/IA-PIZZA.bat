@echo off
chcp 65001 >nul
setlocal
rem Real AI test: Claude Code in demo-agent\ (its .mcp.json and settings, as in the live demo), gets Dana's request from demande-pizza.txt.
rem Decide on http://localhost:5173/dana/#tasks while it waits. Trace: ia-pizza.jsonl (+ ia-pizza.err).
for %%I in ("%~dp0..") do set "ROOT=%%~fI"
cd /d "%ROOT%\demo-agent"
set PYTHONUTF8=1
call claude -p --strict-mcp-config --mcp-config .mcp.json --allowedTools mcp__ace --disallowedTools Bash WebFetch WebSearch Read Edit Write Glob Grep --output-format stream-json --verbose < "%~dp0demande-pizza.txt" > "%~dp0ia-pizza.jsonl" 2> "%~dp0ia-pizza.err"
echo exit=%ERRORLEVEL%>> "%~dp0ia-pizza.err"
