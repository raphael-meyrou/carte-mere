#!/bin/zsh
# Installe (ou réinstalle) la Carte mère sur ce Mac : démarrage automatique + ouverture de la page.
# Sans risque à relancer. Pas besoin du mot de passe administrateur.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
APP="$DIR/Dashboard Projets.app"
LABEL="com.carte-mere.serveur"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
cd "$DIR"
# Les messages suivent la langue de l'ordinateur : t "en français" "in English"
t() { case "$(defaults read -g AppleLocale 2>/dev/null || echo fr)" in fr*) printf '%s' "$1" ;; *) printf '%s' "$2" ;; esac; }

echo "1/4 · Python…"
if ! /usr/bin/python3 -c 'import sys; assert sys.version_info >= (3, 9)' 2>/dev/null; then
  echo "$(t "Python 3 manque. macOS va proposer d'installer les « outils de développement » : accepte, puis relance ce fichier." "Python 3 is missing. macOS will offer to install the developer tools: accept, then run this file again.")"
  xcode-select --install 2>/dev/null || true
  exit 1
fi

if [[ ! -f "$DIR/dossiers.txt" ]]; then
  echo "$(t "   pas de dossiers.txt : la carte lira ~/Projets (à changer dans dossiers.txt, puis relancer ce fichier)" "   no dossiers.txt: the board will read ~/Projets (change it in dossiers.txt, then run this file again)")"
  printf '# Un dossier de projets par ligne : chaque sous-dossier devient un repo de la carte.\n~/Projets\n' > "$DIR/dossiers.txt"
fi

echo "$(t "2/4 · Petite app qui lance le serveur…" "2/4 · Small app that starts the server…")"
# L'app contient le chemin du dossier : on la reconstruit si elle manque ou si le dossier a bougé.
if [[ "$1" == "--app" || ! -d "$APP" ]] || ! osadecompile "$APP/Contents/Resources/Scripts/main.scpt" 2>/dev/null | grep -qF "$DIR/server.py"; then
  rm -rf "$APP"
  osacompile -o "$APP" -e "try
	do shell script \"/usr/bin/python3 \\\"$DIR/server.py\\\" >> /tmp/dashboard-projets.log 2>&1\"
end try"
  /usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" "$APP/Contents/Info.plist" 2>/dev/null || true
  /usr/libexec/PlistBuddy -c "Add :CFBundleIdentifier string com.carte-mere.app" "$APP/Contents/Info.plist" 2>/dev/null || /usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier com.carte-mere.app" "$APP/Contents/Info.plist"
  codesign --force --deep --sign - "$APP" 2>/dev/null || true
  echo "$(t "   app reconstruite pour $DIR" "   app rebuilt for $DIR")"
fi

echo "$(t "3/4 · Démarrage automatique…" "3/4 · Starting automatically…")"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
lsof -tiTCP:8765 -sTCP:LISTEN | xargs kill 2>/dev/null || true
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/open</string><string>-W</string><string>-g</string>
    <string>$APP</string>
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>30</integer>
</dict>
</plist>
PL
sleep 1
launchctl bootstrap "gui/$(id -u)" "$PLIST"

echo "$(t "4/4 · Attente du serveur…" "4/4 · Waiting for the server…")"
for i in {1..30}; do
  curl -fs -o /dev/null http://127.0.0.1:8765/history && break
  sleep 1
done
if ! curl -fs -o /dev/null http://127.0.0.1:8765/history; then
  echo "$(t "Le serveur ne répond pas. Si macOS a demandé l'accès à un dossier pour « Dashboard Projets », accepte puis relance." "The server isn't answering. If macOS asked to let Dashboard Projets access a folder, accept, then run this again.")"
  echo "$(t "Journal : /tmp/dashboard-projets.log" "Log: /tmp/dashboard-projets.log")"
  exit 1
fi

URL="http://localhost:8765"
open "$URL"
echo "$(t "C'est prêt : $URL" "Ready: $URL")"
