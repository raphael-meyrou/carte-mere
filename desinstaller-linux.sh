#!/bin/sh
# Arrête la Carte mère sous Linux et retire son démarrage automatique. Le dossier reste : supprime-le ensuite si tu veux.
DIR="$(cd "$(dirname "$0")" && pwd)"
systemctl --user disable --now carte-mere.service 2>/dev/null || true
rm -f "$HOME/.config/systemd/user/carte-mere.service"
systemctl --user daemon-reload 2>/dev/null || true
pkill -f "$DIR/server.py" 2>/dev/null || true
echo "Carte mère arrêtée, démarrage automatique retiré."
