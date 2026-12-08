@echo off
chcp 65001 >nul
setlocal
rem ACE on Windows: stops old instances, installs what is missing, starts Dana (8001), the insurer (8002)
rem and the screens (5173), waits until they answer, then opens Dana's two screens.
for %%I in ("%~dp0..") do set "ROOT=%%~fI"
set "PATH=%ROOT%\backend;%PATH%"
set PYTHONUTF8=1
set SPOTREALITY_WARMUP=0
cd /d "%ROOT%"

echo === 1/4 Arret des anciennes instances ===
call "%~dp0ARRETER-ACE.bat" silent

echo === 2/4 Verification des outils ===
where uv >nul 2>nul || (echo [!] uv manquant. Lance : winget install --id astral-sh.uv   puis relance ce fichier. & goto fin)
where node >nul 2>nul || (echo [!] Node manquant. Lance : winget install OpenJS.NodeJS.LTS   puis relance ce fichier. & goto fin)
if not exist "%ROOT%\backend\opa.exe" (
  where opa >nul 2>nul || (
    echo Telechargement d'OPA...
    powershell -NoProfile -Command "Invoke-WebRequest https://openpolicyagent.org/downloads/v1.4.2/opa_windows_amd64.exe -OutFile '%ROOT%\backend\opa.exe'" || (echo [!] OPA introuvable & goto fin)
  )
)

echo === 3/4 Installation (rapide si deja faite) ===
pushd "%ROOT%\backend" & call uv sync --quiet & popd
pushd "%ROOT%\frontend" & (if not exist node_modules\.bin\vite.cmd call npm ci) & popd

echo === 4/4 Demarrage ===
start "ACE Dana (8001)" /min cmd /k "cd /d "%ROOT%\backend" && uv run uvicorn spotreality.dana_app:app --host 127.0.0.1 --port 8001"
start "ACE Assureur (8002)" /min cmd /k "cd /d "%ROOT%\backend" && uv run uvicorn spotreality.insurer_app:app --host 127.0.0.1 --port 8002"
start "ACE Ecrans (5173)" /min cmd /k "cd /d "%ROOT%\frontend" && npm run dev"

echo Attente des serveurs...
powershell -NoProfile -Command "$u='http://127.0.0.1:8001/api/health','http://127.0.0.1:5173/pizza-shop.html'; foreach($x in $u){ $ok=$false; for($i=0;$i -lt 120 -and -not $ok;$i++){ try{ Invoke-WebRequest -UseBasicParsing $x -TimeoutSec 2 | Out-Null; $ok=$true } catch { Start-Sleep 1 } }; if(-not $ok){ Write-Host '[!] ne repond pas :' $x; exit 1 } }" || (echo [!] Un serveur n'a pas demarre : regarde les fenetres ACE dans la barre des taches. & goto fin)

echo ACE est pret.
start "" "http://localhost:5173/dana/#tasks"
start "" "http://localhost:5173/dana/#forms"
echo Pour tout arreter : ARRETER-ACE.bat
timeout /t 5 >nul
exit /b 0
:fin
pause
