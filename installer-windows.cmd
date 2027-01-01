@echo off
rem Installe (ou reinstalle) la Carte mere sous Windows : demarrage automatique + ouverture de la page.
rem Version d'essai, pas encore testee. Sans risque a relancer. Pas besoin des droits administrateur.
setlocal
cd /d "%~dp0"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"

echo 1/3 - Python...
set "PYW="
where pyw >nul 2>nul && set "PYW=pyw -3"
if not defined PYW where pythonw >nul 2>nul && set "PYW=pythonw"
if not defined PYW goto :nopython

if not exist dossiers.txt (
  echo    pas de dossiers.txt : la carte lira ~/Projets
  > dossiers.txt echo # Un dossier de projets par ligne : chaque sous-dossier devient un repo de la carte.
  >> dossiers.txt echo ~/Projets
)

echo 2/3 - Demarrage automatique... / Starting automatically...
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"
> "%STARTUP%\carte-mere.vbs" echo CreateObject("WScript.Shell").Run "%PYW% ""%~dp0server.py""", 0, False
wscript "%STARTUP%\carte-mere.vbs"

echo 3/3 - Attente du serveur... / Waiting for the server...
powershell -NoProfile -Command "for ($i = 0; $i -lt 30; $i++) { try { $null = Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 http://127.0.0.1:8765/history; exit 0 } catch { Start-Sleep 1 } }; exit 1"
if errorlevel 1 goto :noserver

start "" http://localhost:8765
echo C'est pret : http://localhost:8765 / Ready
pause
exit /b 0

:nopython
echo Python 3 manque. Installe-le depuis https://www.python.org/downloads/
echo (coche "Add python.exe to PATH"), puis relance ce fichier. / Python 3 is missing: install it from that page, tick "Add python.exe to PATH", then run this file again.
pause
exit /b 1

:noserver
echo Le serveur ne repond pas. Lance "python server.py" dans ce dossier pour voir l'erreur. / The server isn't answering: run "python server.py" in this folder to see why.
pause
exit /b 1
