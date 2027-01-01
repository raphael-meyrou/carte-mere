# Installing Carte mère

[Français](INSTALLER.md) · **English**

Carte mère shows you, live, what your Claude Code agents are doing across your projects. On the left is what every project shares
(tools, skills, agents, rules and memory). On the right are the projects at work and what belongs only to them, with a wire for
each tool in use. At the bottom are the projects waiting for your reply, then the quiet ones.
It runs on your computer. Nothing is sent anywhere, and it only answers your own computer, not the network.

**You'll need:** Claude Code (desktop app, Code tab, terminal or editor extension), Python 3.9 or later and a browser.

| System | Status |
|---|---|
| Mac | ✅ tested. Python is already there, and macOS offers to install it if it isn't. |
| Windows | 🧪 experimental, not tested yet. Install Python from python.org if you need it. |
| Linux | 🧪 experimental, not tested yet. Python 3 is almost always there already. |

If something gets stuck on Windows or Linux, Claude can fix it with you: there are pointers in `CLAUDE.md`.
Tell me what worked and what didn't (**Issues** tab). It helps me finish those versions.

## The easy way: ask Claude (2 minutes, any system)

1. Open Claude Code in any folder and paste this message:

   > Install Carte mère for me: https://github.com/raphael-meyrou/carte-mere
   > Clone it into my usual projects folder, read its CLAUDE.md and follow it step by step.
   > Show me the project folders you find and ask me which ones to keep before you write anything.

2. Claude suggests your project folders, you choose, and it installs and opens the board: http://localhost:8765.

## By hand

1. Download the folder (green **Code** button › **Download ZIP**), unzip it and put it with your projects, but not in iCloud Drive,
   OneDrive or Dropbox.
2. Copy `dossiers.exemple.txt` to `dossiers.txt` and write one projects folder per line, for example `~/Projects`. Each folder inside it
   becomes a project on the board.
3. Run the installer for your system:
   - **Mac**: double-click `installer-mac.command`. If macOS blocks it because it was downloaded, right-click › Open › Open.
     If macOS asks to let "Dashboard Projets" access a folder, accept: that's the small app that starts the server.
   - **Windows**: double-click `installer-windows.cmd`. If you see "Windows protected your PC", it's because the file comes from
     the internet. On a work computer, don't force it: run `python server.py` in the folder, or ask your IT team.
   - **Linux**: in a terminal, `sh installer-linux.sh`.
4. Open http://localhost:8765.

**Language:** the board follows your browser. The FR / EN button at the top changes it.

**To try it without your data:** run `python3 demo.py en` (Windows: `python demo.py en`) in the folder, then open
http://localhost:8766/?lang=en. The projects are made up.

**To stop it:** `desinstaller-mac.command`, `desinstaller-windows.cmd` or `desinstaller-linux.sh`, then delete the folder.

## What it reads

The end of the transcripts Claude Code writes on your computer (`~/.claude/projects`), the list of open sessions, and the first two
levels of folders in a project when you click on it. It writes nothing in your projects.

## What works and what doesn't

| | |
|---|---|
| ✅ Claude Code in the terminal or the Code tab of the desktop app, on Mac | tested |
| ❔ VS Code and JetBrains extensions | they use Claude Code, so they should work, but I haven't tested them |
| ❌ claude.ai conversations, mobile app | they leave no transcript on the computer |
| ❌ Codex, Cursor, Copilot | the board only reads Claude Code's format |

If a connector shows up as "MCP xxxx", that's because its ID depends on your Claude account. In the Carte mère folder, ask Claude:
*"Some connectors show up as MCP xxxx on Carte mère. Add their names to MCP_NAMES."*
