# Installer la Carte mère

**Français** · [English](INSTALL.en.md)

La Carte mère montre en direct ce que font tes agents Claude Code dans tes projets : à gauche ce qui est commun à tous
(tools, skills, agents, règles et mémoire), à droite les projets au travail et ce qui n'est qu'à eux, et un fil pour
chaque outil en service. En bas, les projets qui attendent ta réponse et ceux au calme.
Elle tourne sur ton ordinateur. Rien n'est envoyé ailleurs, et elle ne répond qu'à ton ordinateur (pas au réseau).

**Il te faut :** Claude Code (app de bureau, onglet Code, terminal ou extension d'éditeur), Python 3.9 ou plus récent
et un navigateur.

| Système | État |
|---|---|
| Mac | ✅ testé. Python est déjà là (macOS propose de l'installer s'il manque). |
| Windows | 🧪 version d'essai, pas encore testée. Python à installer depuis python.org si besoin. |
| Linux | 🧪 version d'essai, pas encore testée. Python 3 est presque toujours déjà là. |

Sur Windows ou Linux, si quelque chose coince, Claude peut corriger avec toi : les pistes sont dans `CLAUDE.md`.
Dis-moi ce qui a marché ou pas (onglet **Issues**), ça m'aide à finir ces versions.

## Le plus simple : demander à Claude (2 minutes, tous systèmes)

1. Ouvre Claude Code, dans n'importe quel dossier, et colle ce message :

   > Installe-moi la Carte mère : https://github.com/raphael-meyrou/carte-mere
   > Clone-la dans le dossier Projets de mon dossier personnel, lis son CLAUDE.md et suis-le pas à pas.
   > Montre-moi les dossiers de projets que tu trouves et demande-moi lesquels garder avant d'écrire quoi que ce soit.

2. Claude te propose tes dossiers de projets, tu choisis, il installe et ouvre la carte : http://localhost:8765.

## À la main

1. Télécharge le dossier (bouton vert **Code** › **Download ZIP**), dézippe-le et mets-le dans le dossier `Projets` de ton dossier personnel (pas dans iCloud Drive, OneDrive
   ou Dropbox).
2. Copie `dossiers.exemple.txt` en `dossiers.txt` et mets un dossier de projets par ligne.
3. Lance l'installateur de ton système :
   - **Mac** : double-clic sur `installer-mac.command`. Si macOS le bloque (fichier téléchargé) : clic droit › Ouvrir › Ouvrir.
     Si macOS demande l'accès à un dossier pour « Dashboard Projets », accepte.
   - **Windows** : double-clic sur `installer-windows.cmd`. Si Windows affiche « Windows a protégé votre ordinateur »,
     c'est parce que le fichier vient d'internet. Sur un PC d'entreprise, ne force pas : lance `python server.py`
     dans le dossier, ou demande à ton service informatique.
   - **Linux** : dans un terminal, `sh installer-linux.sh`.
4. Ouvre http://localhost:8765.

**Langue :** la carte suit celle de ton navigateur. Le bouton FR / EN, en haut, la change.
**Essayer sans tes données :** `python3 demo.py` (Windows : `python demo.py`) dans le dossier, puis http://localhost:8766
(projets fictifs).
**Arrêter :** `desinstaller-mac.command`, `desinstaller-windows.cmd` ou `desinstaller-linux.sh`, puis supprime le dossier.

## Ce qu'elle lit

La fin des transcripts que Claude Code écrit sur ton ordinateur (`~/.claude/projects`), la liste des sessions ouvertes,
et les deux premiers niveaux de dossiers d'un projet quand tu cliques dessus. Elle n'écrit rien dans tes projets.

## Ce qui marche, ce qui ne marche pas

| | |
|---|---|
| ✅ Claude Code dans le terminal ou l'onglet Code de l'app de bureau, sur Mac | testé |
| ❔ Extensions VS Code et JetBrains | elles utilisent Claude Code, donc a priori oui ; pas testé |
| ❌ Conversations claude.ai, app mobile | elles ne laissent pas de transcript sur l'ordinateur |
| ❌ Codex, Cursor, Copilot | la carte ne lit que le format de Claude Code. Codex garde aussi son historique sur l'ordinateur (dans `~/.codex`, sous forme de bases SQLite) : un lecteur pour Codex est faisable, mais il n'est pas écrit |

Un connecteur s'affiche « MCP xxxx » ? Son identifiant dépend de ton compte Claude. Demande à Claude, dans le
dossier de la carte : *« Des connecteurs s'affichent MCP xxxx sur la Carte mère, ajoute leur nom dans MCP_NAMES. »*
