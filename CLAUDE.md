# Carte mère : consignes pour Claude

Speak the person's language: if they write in English, answer in English and point them to `README.en.md` and `INSTALL.en.md`.

Ce dossier est la **Carte mère** : un tableau de bord local qui montre en direct ce que font les agents Claude Code
dans les projets de la personne, et quels tools, skills, agents, règles et mémoire ils utilisent.
`server.py` (Python 3.9+ standard, aucune dépendance) lit la fin des transcripts `~/.claude/projects/**/*.jsonl` et sert
`index.html` sur http://localhost:8765, uniquement sur cet ordinateur (pas sur le réseau).

**Systèmes :** Mac testé. Windows et Linux en version d'essai : le code est prévu pour, mais pas encore testé.
Dis-le à la personne avant d'installer sur Windows ou Linux.

## Si on te demande de l'installer

1. **Repère le système** (Mac, Windows ou Linux) et dis-le.
2. **Place le dossier** dans `~/Projets/carte-mere` (sous Windows : `C:\Users\<nom>\Projets\carte-mere`) s'il est
   ailleurs (`~/Projects/carte-mere` si la personne range ses projets dans `Projects`), par exemple dans Téléchargements. Demande avant de déplacer. Évite un dossier synchronisé (iCloud Drive, OneDrive, Dropbox).
3. **Trouve les dossiers de projets**, sans les parcourir en profondeur (un seul niveau). Candidats habituels :
   `~/Projets`, `~/Documents/Projets`, `~/Developer`, `~/code`, `~/source/repos` (Windows), et sur Mac les dossiers de
   `~/Library/CloudStorage/*/`. Montre ce que tu as trouvé et **demande** lesquels garder.
   Chaque sous-dossier d'un dossier choisi devient un repo.
4. **Écris `dossiers.txt`** : un chemin par ligne (`~` accepté, `/` ou `\` acceptés). Modèle : `dossiers.exemple.txt`.
5. **Lance l'installation** du système :

   | Système | Installer | Ce que ça fait |
   |---|---|---|
   | Mac | `zsh installer-mac.command` | petite app « Dashboard Projets » + démarrage auto (`~/Library/LaunchAgents/com.carte-mere.serveur.plist`) |
   | Windows | `installer-windows.cmd` (dans `cmd`, ou double-clic) | `carte-mere.vbs` dans le dossier Démarrage de l'utilisateur, lancé sans fenêtre avec `pythonw` |
   | Linux | `sh installer-linux.sh` | service utilisateur systemd `carte-mere` (sinon lancement simple, jusqu'à la fin de session) |

   Si Python manque, l'installateur le dit : explique à la personne comment l'installer, n'installe rien toi-même.
   Sur Mac, si macOS demande l'accès à un dossier pour « Dashboard Projets », dis d'accepter.
6. **Vérifie** que http://localhost:8765/history répond (curl, ou
   `python3 -c "import urllib.request as u; print(u.urlopen('http://localhost:8765/history').read()[:300])"`),
   puis montre la page.
7. **Explique en trois phrases** : à gauche, ce que Claude a de commun à tous les projets, relié par un fil au projet qui
   s'en sert en ce moment ; à droite, les projets au travail, avec ce qui n'est qu'à eux (skills, agents, règles) ; en bas,
   ceux qui attendent une réponse et ceux au calme. Un clic sur un projet l'ouvre.

## Si ça coince sous Windows ou Linux

C'est une version d'essai : tu peux corriger `server.py` avec la personne. Pistes probables :
- **Aucun repo ne s'affiche** : compare le `cwd` d'une ligne d'un transcript (`~/.claude/projects/*/*.jsonl`) avec
  `dossiers.txt`. Sous Windows, tous les chemins doivent finir écrits `C:/…` (voir `nfc()` et `_isabs()`).
- **Le démarrage auto est bloqué** (PC d'entreprise, antivirus) : lance simplement `python server.py` dans le dossier,
  et dis à la personne de demander à son service informatique avant de contourner quoi que ce soit.
- Le clic pour ouvrir un fichier utilise `os.startfile` / `explorer` (Windows) et `xdg-open` (Linux).

Note ce que tu as corrigé à la fin de ce fichier, pour la personne qui a partagé le kit.

## Règles
- La carte existe en français et en anglais. Tout texte ajouté dans `index.html` s'écrit `tr("en français", "in English")` ; un nom
  venu de `server.py` se traduit dans `WORDS`. Pour regarder l'anglais : `python3 demo.py en`, puis http://localhost:8766/?lang=en.
- N'installe rien : pas de pip, pas de npm, pas de Homebrew, pas de winget. Python 3.9+ suffit.
- N'écris rien dans les dossiers de projets, ne les parcours pas en profondeur.
- Ne touche à aucun réglage de sécurité (politique d'exécution, antivirus, pare-feu).
- Un connecteur sans logo garde une icône de prise. Pour lui en donner un : le vrai logo dans `logos/`, puis une ligne dans
  `LOGO` (`index.html`). Ne dessine jamais un logo.
- Les connecteurs inconnus s'affichent « MCP xxxx » : ajoute-les dans `MCP_NAMES` en haut de `server.py`
  seulement si tu connais leur vrai nom (demande sinon), puis relance l'installateur.
- Pour tester sans données réelles : `python3 demo.py` (Windows : `python demo.py`), puis http://localhost:8766.
- Après une modification de `server.py`, relancer l'installateur du système.
- Désinstaller : `desinstaller-mac.command`, `desinstaller-windows.cmd` ou `desinstaller-linux.sh`, puis supprimer le dossier.
