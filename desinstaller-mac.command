#!/bin/zsh
# Arrête le dashboard et l'empêche de redémarrer à l'allumage du Mac. Pour le remettre : installer-mac.command.
for L in com.carte-mere.serveur; do
  launchctl bootout gui/$(id -u)/$L 2>/dev/null
  rm -f ~/Library/LaunchAgents/$L.plist
done
lsof -tiTCP:8765 -sTCP:LISTEN | xargs kill 2>/dev/null
echo "Dashboard désactivé. Pour le réactiver : double-clic sur installer-mac.command."
