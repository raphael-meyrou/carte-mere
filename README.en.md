# Carte mère

[Français](README.md) · **English**

**What's running, and where?** All your Claude Code agents on one live map: which one is working, in which project, and with which tools.

![Carte mère with made-up projects: on the left, what every project shares; on the right, the three projects at work, with a wire between the two; at the bottom, the projects waiting for you](apercu.en.jpg)

I had eight projects going at once, and I no longer knew what was running, or where. I'm a designer, so I needed to see it. I made it for myself, and because it's fun. If it's useful to you, take it.

"Carte mère" is French for motherboard.

## Reading the map

- **On the left**, what all your projects share: tools, skills, agents, rules and memory.
- **A wire** links a tool to the project using it. It goes dark when the agent stops.
- **Project only**: the skills, agents and rules that exist in that project and nowhere else.
- **At the bottom**, the projects waiting for your reply, then the quiet ones.
- **Click a project** to open it: its conversations, its latest actions, the files it touched. Light or dark, as you like.

The board is in English or French. It follows your browser, and a button at the top lets you switch.

## Try it without installing it

With made-up projects. Nothing is read from your computer.

```bash
git clone https://github.com/raphael-meyrou/carte-mere.git
cd carte-mere
python3 demo.py en
```

Then open http://localhost:8766/?lang=en. You can also [see it in action on my site](https://raphael.meyrou.com/sandbox/carte-mere/).

## Install it

Paste this into Claude Code:

> Install Carte mère for me: https://github.com/raphael-meyrou/carte-mere
> Clone it into my usual projects folder, read its CLAUDE.md and follow it step by step.
> Show me the project folders you find and ask me which ones to keep before you write anything.

To do it by hand, or to remove it: [INSTALL.en.md](INSTALL.en.md).

## Good to know

- **Everything stays on your machine.** It reads the history Claude Code writes on your computer, and sends nothing anywhere.
- **Nothing else to install:** Python 3.9 or later, already there on most Macs.
- **Tested on Mac.** Windows and Linux are experimental.
- **Claude Code only.** Not Codex, Cursor or claude.ai.

## Licence

[MIT](LICENSE): use it, change it, share it. "Claude" and the logos shown belong to their owners. This project is not affiliated with Anthropic.

Made by [Raphaël Meyrou](https://raphael.meyrou.com), AI designer in Paris.
