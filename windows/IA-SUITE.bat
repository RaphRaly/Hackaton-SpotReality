@echo off
chcp 65001 >nul
setlocal
rem Continues the last IA-PIZZA.bat conversation with what is in %1 (a text file in this folder), same locked setup.
rem Used to rehearse the attacks of docs/demo-script.md. Trace: ia-suite.jsonl
for %%I in ("%~dp0..") do set "ROOT=%%~fI"
cd /d "%ROOT%\demo-agent"
set PYTHONUTF8=1
call claude -c -p --strict-mcp-config --mcp-config .mcp.json --allowedTools mcp__ace --disallowedTools Bash WebFetch WebSearch Read Edit Write Glob Grep --output-format stream-json --verbose < "%~dp0%~1" > "%~dp0ia-suite.jsonl" 2> "%~dp0ia-suite.err"
echo exit=%ERRORLEVEL%>> "%~dp0ia-suite.err"
