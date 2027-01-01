@echo off
rem Arrete la Carte mere sous Windows et retire son demarrage automatique. Le dossier reste : supprime-le ensuite si tu veux.
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\carte-mere.vbs" 2>nul
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"
echo Carte mere arretee, demarrage automatique retire. / Carte mere is stopped and no longer starts on its own.
pause
