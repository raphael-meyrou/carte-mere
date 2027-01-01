#!/bin/sh
# Arrête la Carte mère sous Linux et retire son démarrage automatique. Le dossier reste : supprime-le ensuite si tu veux.
DIR="$(cd "$(dirname "$0")" && pwd)"
# Les messages suivent la langue de l'ordinateur : t "en français" "in English"
t() { case "${LC_ALL:-${LANG:-}}" in fr*) printf '%s' "$1" ;; *) printf '%s' "$2" ;; esac; }
systemctl --user disable --now carte-mere.service 2>/dev/null || true
rm -f "$HOME/.config/systemd/user/carte-mere.service"
systemctl --user daemon-reload 2>/dev/null || true
pkill -f "$DIR/server.py" 2>/dev/null || true
echo "$(t "Carte mère arrêtée, démarrage automatique retiré." "Carte mère is stopped and no longer starts on its own.")"
