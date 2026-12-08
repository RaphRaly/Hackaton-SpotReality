@echo off
chcp 65001 >nul
setlocal
rem ACE on Windows, in one double-click: stops old instances, checks and installs what is missing, starts Dana (8001),
rem the insurer (8002) and the screens (5173) with their logs in windows\logs\, checks that everything works
rem (spotreality.selfcheck), then opens Dana's screen and the tasks approval page. Any path works, spaces included. No admin rights needed.
for %%I in ("%~dp0..") do set "ROOT=%%~fI"
set "LOGS=%~dp0logs"
set "PATH=%ROOT%\backend;%PATH%"
set PYTHONUTF8=1
set SPOTREALITY_WARMUP=0
cd /d "%ROOT%"
if not exist "%LOGS%" mkdir "%LOGS%"

echo [1/5] Arret des anciennes instances d'ACE
call "%~dp0ARRETER-ACE.bat" silent

echo [2/5] Verification des outils
where uv >nul 2>nul || (echo [!] uv manque. Installe-le : winget install --id astral-sh.uv   puis ferme cette fenetre et relance. & goto echec)
where node >nul 2>nul || (echo [!] Node.js manque. Installe-le : winget install OpenJS.NodeJS.LTS   puis ferme cette fenetre et relance. & goto echec)
set "NODEMAJ=0"
for /f "tokens=1 delims=v." %%V in ('node --version') do set "NODEMAJ=%%V"
if %NODEMAJ% LSS 20 (echo [!] Node.js %NODEMAJ% est trop ancien, il faut 20 ou plus : winget upgrade OpenJS.NodeJS.LTS & goto echec)
where opa >nul 2>nul || (
  echo     Telechargement d'OPA (70 Mo, une seule fois^)...
  powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; Invoke-WebRequest https://openpolicyagent.org/downloads/v1.4.2/opa_windows_amd64.exe -OutFile '%ROOT%\backend\opa.part'" && move /y "%ROOT%\backend\opa.part" "%ROOT%\backend\opa.exe" >nul
)
opa version >nul 2>nul || (del /q "%ROOT%\backend\opa.exe" "%ROOT%\backend\opa.part" 2>nul & echo [!] OPA introuvable ou abime. Verifie Internet puis relance. & goto echec)

echo [3/5] Installation des dependances (rapide si deja faite)
pushd "%ROOT%\backend"
call uv sync --quiet
set "SYNC=%ERRORLEVEL%"
popd
rem A failed update is fatal only without an existing install: an open demo AI (ace-agent-mcp.exe) locks a file uv rewrites.
if not "%SYNC%"=="0" if not exist "%ROOT%\backend\.venv\Scripts\python.exe" (echo [!] Installation Python echouee : verifie Internet puis relance. & goto echec)
if not "%SYNC%"=="0" echo     [i] Mise a jour Python sautee (un fichier est utilise, souvent par l'IA de demo ouverte) : on garde l'installation actuelle.
pushd "%ROOT%\frontend"
if not exist node_modules\.bin\vite.cmd (call npm ci --no-audit --no-fund || (popd & echo [!] Installation des ecrans echouee : verifie Internet puis relance. & goto echec))
popd

echo [4/5] Demarrage (journaux dans windows\logs)
start "ACE Dana (8001)" /min cmd /c "cd /d "%ROOT%\backend" && uv run --no-sync uvicorn spotreality.dana_app:app --host 127.0.0.1 --port 8001 > "%LOGS%\dana.log" 2>&1"
start "ACE Assureur (8002)" /min cmd /c "cd /d "%ROOT%\backend" && uv run --no-sync uvicorn spotreality.insurer_app:app --host 127.0.0.1 --port 8002 > "%LOGS%\insurer.log" 2>&1"
start "ACE Ecrans (5173)" /min cmd /c "cd /d "%ROOT%\frontend" && npm run dev -- --strictPort > "%LOGS%\screens.log" 2>&1"

echo [5/5] Verification de bout en bout
pushd "%ROOT%\backend"
call uv run --no-sync --quiet python -m spotreality.selfcheck --wait 120
set "CHECK=%ERRORLEVEL%"
popd
if not "%CHECK%"=="0" goto echec

start "" "http://localhost:5173/dana/#home"
start "" "http://localhost:5173/tasks.html"
echo.
echo ACE est pret. Les ecrans sont ouverts. Pour tout arreter : ARRETER-ACE.bat
timeout /t 8 >nul
exit /b 0

:echec
echo.
echo ACE n'a pas demarre. Le detail est dans windows\logs. Cette fenetre reste ouverte.
pause
exit /b 1
