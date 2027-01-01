#!/bin/zsh
# Arrête le dashboard et l'empêche de redémarrer à l'allumage du Mac. Pour le remettre : installer-mac.command.
# Les messages suivent la langue de l'ordinateur : t "en français" "in English"
t() { case "$(defaults read -g AppleLocale 2>/dev/null || echo fr)" in fr*) printf '%s' "$1" ;; *) printf '%s' "$2" ;; esac; }
for L in com.carte-mere.serveur; do
  launchctl bootout gui/$(id -u)/$L 2>/dev/null
  rm -f ~/Library/LaunchAgents/$L.plist
done
lsof -tiTCP:8765 -sTCP:LISTEN | xargs kill 2>/dev/null
echo "$(t "Dashboard désactivé. Pour le réactiver : double-clic sur installer-mac.command." "Carte mère is off. To turn it back on, double-click installer-mac.command.")"
