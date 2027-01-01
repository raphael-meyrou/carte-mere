#!/bin/sh
# Installe (ou réinstalle) la Carte mère sous Linux : démarrage automatique (systemd) + ouverture de la page.
# Version d'essai, pas encore testée. Sans risque à relancer. Pas besoin de sudo.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
# Les messages suivent la langue de l'ordinateur : t "en français" "in English"
t() { case "${LC_ALL:-${LANG:-}}" in fr*) printf '%s' "$1" ;; *) printf '%s' "$2" ;; esac; }
PY="$(command -v python3 || true)"

echo "1/3 · Python…"
if [ -z "$PY" ] || ! "$PY" -c 'import sys; assert sys.version_info >= (3, 9)' 2>/dev/null; then
  echo "$(t "Python 3.9 ou plus récent manque. Installe-le (par exemple : sudo apt install python3), puis relance ce fichier." "Python 3.9 or later is missing. Install it (for example: sudo apt install python3), then run this file again.")"
  exit 1
fi
if [ ! -f dossiers.txt ]; then
  echo "$(t "   pas de dossiers.txt : la carte lira ~/Projets (à changer dans dossiers.txt, puis relancer ce fichier)" "   no dossiers.txt: the board will read ~/Projets (change it in dossiers.txt, then run this file again)")"
  printf '# Un dossier de projets par ligne : chaque sous-dossier devient un repo de la carte.\n~/Projets\n' > dossiers.txt
fi

echo "$(t "2/3 · Démarrage automatique…" "2/3 · Starting automatically…")"
pkill -f "$DIR/server.py" 2>/dev/null || true
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
  mkdir -p "$HOME/.config/systemd/user"
  cat > "$HOME/.config/systemd/user/carte-mere.service" <<EOF
[Unit]
Description=Carte mère

[Service]
ExecStart="$PY" "$DIR/server.py"
Restart=always
RestartSec=30

[Install]
WantedBy=default.target
EOF
  systemctl --user daemon-reload
  systemctl --user enable carte-mere.service >/dev/null 2>&1
  systemctl --user restart carte-mere.service
else
  echo "$(t "   pas de systemd : la carte tourne jusqu'à la fin de la session (relance ce fichier pour la redémarrer)" "   no systemd: the board runs until you log out (run this file again to restart it)")"
  nohup "$PY" "$DIR/server.py" > /tmp/carte-mere.log 2>&1 &
fi

echo "$(t "3/3 · Attente du serveur…" "3/3 · Waiting for the server…")"
if ! "$PY" - <<'EOF'
import time, urllib.request
for _ in range(30):
    try:
        urllib.request.urlopen("http://127.0.0.1:8765/history", timeout=2); raise SystemExit(0)
    except OSError:
        time.sleep(1)
raise SystemExit(1)
EOF
then
  echo "$(t "Le serveur ne répond pas. Journal : journalctl --user -u carte-mere  (ou /tmp/carte-mere.log)" "The server isn't answering. Log: journalctl --user -u carte-mere  (or /tmp/carte-mere.log)")"
  exit 1
fi
xdg-open http://localhost:8765 >/dev/null 2>&1 || true
echo "$(t "C'est prêt : http://localhost:8765" "Ready: http://localhost:8765")"
