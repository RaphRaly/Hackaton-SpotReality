@echo off
rem Stops every ACE server (Dana 8001, insurer 8002, screens 5173; 8003 = old temporary Dana).
for %%P in (8001 8002 8003 5173) do (
  for /f "tokens=5" %%A in ('netstat -ano ^| findstr /r /c:"TCP  *[^ ]*:%%P "') do if not "%%A"=="0" taskkill /F /T /PID %%A >nul 2>nul
)
if /i not "%~1"=="silent" (echo ACE arrete. & timeout /t 3 >nul)
