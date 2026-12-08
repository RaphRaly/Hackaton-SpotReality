@echo off
chcp 65001 >nul
rem Opens Dana's own AI (Claude Code) in demo-agent\, connected to ACE through MCP. ACE must be running.
for %%I in ("%~dp0..") do set "ROOT=%%~fI"
set PYTHONUTF8=1
start "Mon IA (Claude Code + ACE)" cmd /k "cd /d "%ROOT%\demo-agent" && claude"
