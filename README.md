# Carte mère

**Français** · [English](README.en.md)

**Qu'est-ce qui tourne, et où ?** Tous tes agents Claude Code sur une seule carte, en direct : lequel travaille, dans quel projet, avec quels outils.

![La Carte mère avec des projets fictifs : à gauche ce qui est commun à tous les projets, à droite les trois projets au travail, un fil entre les deux, et en bas les projets qui attendent](apercu.jpg)

Je menais huit projets en parallèle, et je ne savais plus ce qui tournait, ni où. Je suis designer : j'avais besoin de le voir. Je l'ai faite pour moi, et parce que ça m'amuse. Si elle peut te servir, prends-la.

## Lire la carte

- **À gauche**, ce qui est commun à tous tes projets : tools, skills, agents, règles et mémoire.
- **Un fil** relie un outil au projet qui s'en sert. Il s'éteint quand l'agent s'arrête.
- **Propre au projet** : les skills, agents et règles qui n'existent que là.
- **En bas**, les projets qui attendent ta réponse, puis ceux au calme.
- **Un clic sur un projet** l'ouvre : ses conversations, ses derniers gestes, les fichiers touchés. Clair ou sombre, au choix.

## L'essayer sans l'installer

Avec des projets fictifs. Rien n'est lu sur ton ordinateur.

```bash
git clone https://github.com/raphael-meyrou/carte-mere.git
cd carte-mere
python3 demo.py
```

Puis ouvre http://localhost:8766.

## L'installer

Colle ce message dans Claude Code :

> Installe-moi la Carte mère : https://github.com/raphael-meyrou/carte-mere
> Clone-la dans le dossier Projets de mon dossier personnel, lis son CLAUDE.md et suis-le pas à pas.
> Montre-moi les dossiers de projets que tu trouves et demande-moi lesquels garder avant d'écrire quoi que ce soit.

À la main, ou pour la retirer : [INSTALLER.md](INSTALLER.md).

## Bon à savoir

- **Tout reste chez toi.** Elle lit l'historique que Claude Code écrit sur ton ordinateur, et n'envoie rien ailleurs.
- **Rien d'autre à installer :** Python 3.9 ou plus récent, déjà là sur la plupart des Mac.
- **Testée sur Mac.** Windows et Linux sont à l'essai.
- **Claude Code seulement.** Ni Codex, ni Cursor, ni claude.ai.

## Licence

[MIT](LICENSE) : tu peux l'utiliser, la modifier et la partager. « Claude » et les logos cités appartiennent à leurs propriétaires. Ce projet n'est pas affilié à Anthropic.

Fait par [Raphaël Meyrou](https://raphael.meyrou.com/fr/), designer IA à Paris. La voir tourner : [la page de la Carte mère](https://raphael.meyrou.com/fr/sandbox/carte-mere/).
