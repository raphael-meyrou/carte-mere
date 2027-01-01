#!/usr/bin/env python3
"""Carte mère, mode démo en marque blanche.

    python3 demo.py            puis ouvrir http://localhost:8766
    python3 demo.py en         les mêmes projets, en anglais (made-up projects in English)

Des projets, des sessions et des appels d'outils inventés, qui vivent tout seuls : des agents travaillent,
d'autres t'attendent, les fils s'allument et s'éteignent. Rien n'est lu sur le Mac (ni transcripts, ni dossiers),
rien n'est ouvert dans le Finder. La vraie carte (server.py, port 8765) n'est pas touchée : ce fichier se contente
de réutiliser sa page et son serveur web, avec d'autres données.

Le scénario suit une boucle de LOOP secondes à partir du démarrage : relancer le serveur remet la démo à zéro
(utile pour filmer). DASH_DEMO_PORT change le port.
"""

import json
import os
import random
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse

os.environ["DASH_PORT"] = os.environ.get("DASH_DEMO_PORT", "8766")
import server as S  # noqa: E402  (la page, le serveur web et le flux en direct)

HOME = "/Users/alex"
BASE = HOME + "/Projets"
T0 = time.time()
LOOP = 120

# --------------------------------------------------------------------------
# La démo en anglais : les mêmes projets, avec chaque texte remplacé
# --------------------------------------------------------------------------
ENGLISH = "en" in sys.argv[1:]
WORDS = {
    "Appli vélo partagé": "City bike app",
    "Refonte site musée": "Museum site redesign",
    "Étude télétravail": "Remote work study",
    "deck-strategie-2027": "strategy-deck-2027",
    "newsletter-asso": "charity-newsletter",
    "carnet-recettes": "recipe-book",
    "01_recherche": "01_research",
    "03_livrables": "03_deliverables",
    "maquettes": "mockups",
    "livrables": "deliverables",
    "composants": "components",
    "entretiens": "interviews",
    "synthese": "synthesis",
    "numeros": "issues",
    "recettes": "recipes",
    "projets": "projects",
    "parcours-utilisateur": "user-journey",
    "relecteur-accessibilite": "accessibility-reviewer",
    "tokens-atlas": "atlas-tokens",
    "verif-contraste": "contrast-check",
    "grille-entretien": "interview-guide",
    "modele-deck": "deck-template",
    "cloture-de-session": "wrap-up-session",
    "recherche-web": "web-research",
    "compte-rendu": "meeting-notes",
    "relire-un-texte": "proofread",
    "chercheur": "researcher",
    "relecteur": "reviewer",
    "Parcours de location en 3 écrans": "Rental journey in 3 screens",
    "Les trois écrans sont prêts dans 02_design. Je les envoie dans Figma ?": "The three screens are ready in 02_design. Shall I send them to Figma?",
    "01_recherche/irritants-location.md": "01_research/rental-pain-points.md",
    "02_design/ecran-reservation.html": "02_design/booking-screen.html",
    "02_design/ecran-deverrouillage.html": "02_design/unlock-screen.html",
    "02_design/ecran-accueil.html": "02_design/home-screen.html",
    "00_sources/benchmark-applis.pdf": "00_sources/app-benchmark.pdf",
    "00_sources/brief-client.pdf": "00_sources/client-brief.pdf",
    "Maquette de la page Expositions": "Exhibitions page mockup",
    "Je garde le bandeau sombre en haut de la page Expositions, ou on teste la version claire ?": "Do I keep the dark banner at the top of the Exhibitions page, or shall we try the light one?",
    "brief/arborescence.md": "brief/sitemap.md",
    "maquettes/expositions.html": "mockups/exhibitions.html",
    "relire la page": "review the page",
    "Tokens de couleur, version 2": "Colour tokens, version 2",
    "Deux couleurs ne passent pas le contraste AA. Je propose des teintes plus foncées ?": "Two colours fail AA contrast. Shall I suggest darker shades?",
    "tokens/couleurs.json": "tokens/colours.json",
    "docs/couleurs.md": "docs/colours.md",
    "contraste des boutons": "button contrast",
    "Génère la documentation des tokens": "Generates the token docs",
    "composants/bouton.md": "components/button.md",
    "Lance les tests visuels": "Runs the visual tests",
    "Synthèse des 12 entretiens": "Synthesis of the 12 interviews",
    "La synthèse est prête : 4 thèmes et 9 citations. Je la mets en Word ou en page web ?": "The synthesis is ready: 4 themes and 9 quotes. Do you want it in Word or as a web page?",
    "entretiens/entretien-07.md": "interviews/interview-07.md",
    "entretiens/entretien-03.md": "interviews/interview-03.md",
    "synthese/synthese-entretiens.md": "synthesis/interview-synthesis.md",
    "Deck stratégie, 12 slides": "Strategy deck, 12 slides",
    "Le deck est prêt en PowerPoint et en PDF dans exports. Tu le valides ?": "The deck is ready as PowerPoint and PDF in exports. Are you happy with it?",
    "sources/chiffres-2026.xlsx": "sources/figures-2026.xlsx",
    "slides/deck-strategie.pptx": "slides/strategy-deck.pptx",
    "exports/deck-strategie.pdf": "exports/strategy-deck.pdf",
    "relire le deck": "review the deck",
    "charte-graphique.pdf": "brand-guidelines.pdf",
    "sources/notes-comite.md": "sources/committee-notes.md",
    "tendances design 2027": "design trends 2027",
    "Chercher les écrans existants": "Look for the existing screens",
    "numeros/decembre.md": "issues/december.md",
    "images/marche-de-noel.jpg": "images/christmas-market.jpg",
    "recettes/tarte-aux-pommes.md": "recipes/apple-pie.md",
    "Prévisualise le site": "Previews the site",
    "projets/liste.md": "projects/list.md",
}


def en(x):
    """Traduit un texte, ou tous les textes d'une liste, d'un tuple ou d'un dictionnaire. Sans effet en français."""
    if not ENGLISH:
        return x
    if isinstance(x, str):
        kind, sep, name = x.partition(":")
        if sep and kind in ("skill", "agent") and name in WORDS:      # « skill:modele-deck »
            return kind + ":" + WORDS[name]
        return WORDS.get(x, x)
    if isinstance(x, dict):
        return {en(k): en(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return type(x)(en(v) for v in x)
    return x


# --------------------------------------------------------------------------
# Les projets fictifs : dossiers visibles et éléments propres (CLAUDE.md, skills et agents du repo)
# --------------------------------------------------------------------------
PROJ = {
    "Appli vélo partagé": (["00_sources", "01_recherche", "02_design", "03_livrables"],
                           [("rules", "CLAUDE.md", "rules"), ("skill:parcours-utilisateur", "parcours-utilisateur", "skill")]),
    "Refonte site musée": (["brief", "maquettes", "site", "livrables"],
                           [("rules", "CLAUDE.md", "rules"), ("agent:relecteur-accessibilite", "relecteur-accessibilite", "agent")]),
    "design-system-atlas": (["tokens", "composants", "docs", "src"],
                            [("rules", "CLAUDE.md", "rules"), ("skill:tokens-atlas", "tokens-atlas", "skill"),
                             ("agent:verif-contraste", "verif-contraste", "agent")]),
    "Étude télétravail": (["entretiens", "synthese", "livrables"],
                          [("rules", "CLAUDE.md", "rules"), ("skill:grille-entretien", "grille-entretien", "skill")]),
    "deck-strategie-2027": (["sources", "slides", "exports"],
                            [("rules", "CLAUDE.md", "rules"), ("skill:modele-deck", "modele-deck", "skill")]),
    "newsletter-asso": (["numeros", "images"], []),
    "carnet-recettes": (["src", "assets", "recettes"], [("rules", "CLAUDE.md", "rules")]),
    "portfolio": (["projets", "site"], []),
}
PROJ = en(PROJ)
NAMES = sorted(PROJ)

SKILLS = ["brand-guidelines", "canvas-design", "doc-coauthoring", "docx", "frontend-design", "pdf", "pptx",
          "skill-creator", "theme-factory", "web-design-guidelines", "xlsx", "cloture-de-session", "recherche-web",
          "compte-rendu", "relire-un-texte"]
MCP = ["Figma", "Google Drive", "Gmail", "Google Agenda", "Notion", "Slack", "Linear", "Canva", "Navigateur", "Chrome"]
AGENT_TYPES = ["general-purpose", "Explore", "Plan", "chercheur", "relecteur"]
SKILLS, AGENT_TYPES = en(SKILLS), en(AGENT_TYPES)


def structure(name):
    dirs, locs = PROJ[name]
    blocks = [{"id": d, "label": d, "parent": "", "kind": S.block_kind(d)} for d in dirs]
    blocks.append({"id": "racine", "label": "racine", "parent": "", "kind": "dossier"})
    return {"name": name, "subs": [], "blocks": blocks,
            "locals": [{"id": i, "label": l, "kind": k} for i, l, k in locs]}


# --------------------------------------------------------------------------
# Fabriquer un appel d'outil, au format de server.classify
# --------------------------------------------------------------------------
def act(spec, project):
    """spec : ("mcp", "Figma", "get_design_context") · ("skill", "pptx") · ("agent", "Explore", "but")
    · ("read"|"write", "dossier/fichier") · ("bash", "description") · ("local-skill", nom) · ("local-agent", nom)
    · ("rule", "claude"|"memory") · ("shared", "Documents", "fichier") · ("web", "requête")"""
    k = spec[0]
    base = f"{BASE}/{project}"
    if k == "mcp":
        return "mcp__x__" + spec[2], [{"tgt": "mcp:" + spec[1], "cat": "mcp", "label": spec[1],
                                       "what": f"{spec[1]} · {spec[2]}", "hit": None, "path": None}]
    if k == "skill":
        return "Skill", [{"tgt": "skill:" + spec[1], "cat": "skill", "label": spec[1], "what": "Skill · " + spec[1],
                          "hit": None, "path": None}]
    if k == "local-skill":
        return "Skill", [{"tgt": None, "cat": "local", "label": None, "what": "Skill · " + spec[1],
                          "hit": {"project": project, "local": "skill:" + spec[1]}, "path": None}]
    if k == "local-agent":
        return "Agent", [{"tgt": None, "cat": "local", "label": None, "what": "Sous-agent · " + spec[2],
                          "hit": {"project": project, "local": "agent:" + spec[1]}, "path": None}]
    if k == "agent":
        return "Agent", [{"tgt": "sub:" + spec[1], "cat": "sub", "label": spec[1], "what": "Sous-agent · " + spec[2],
                          "hit": None, "path": None}]
    if k in ("read", "write"):
        rel = spec[1]
        d, _, f = rel.rpartition("/")
        verb = "Lit" if k == "read" else "Écrit"
        tool = "Read" if k == "read" else "Write"
        return tool, [{"tgt": None, "cat": "local", "label": None, "what": f"{verb} {f}",
                       "hit": {"block": d or "racine", "project": project, "file": f}, "path": f"{base}/{rel}"}]
    if k == "bash":
        return "Bash", [{"tgt": "core:bash", "cat": "core", "label": "Terminal", "what": spec[1], "hit": None, "path": None}]
    if k == "rule":
        lab = "CLAUDE.md global" if spec[1] == "claude" else "Mémoire"
        f = "CLAUDE.md" if spec[1] == "claude" else "preferences.md"
        return "Read", [{"tgt": "rule:" + spec[1], "cat": "rule", "label": lab, "what": "Lit " + f, "hit": None,
                         "path": f"{HOME}/.claude/{'memory/' if spec[1] == 'memory' else ''}{f}"}]
    if k == "shared":
        return "Read", [{"tgt": "shared:" + spec[1], "cat": "shared", "label": spec[1], "what": "Lit " + spec[2],
                         "hit": None, "path": f"{HOME}/{spec[1]}/{spec[2]}"}]
    if k == "web":
        return "WebSearch", [{"tgt": "core:web", "cat": "core", "label": "Web", "what": "Web · " + spec[1],
                              "hit": None, "path": None}]
    raise ValueError(spec)


# --------------------------------------------------------------------------
# Les sessions ouvertes et leur scénario sur la boucle (secondes depuis le début de la boucle)
# --------------------------------------------------------------------------
# phases : liste de (début, état) ; état = busy | waiting. Un état qui court depuis la fin de la boucle d'avant garde son vrai début.
# w : depuis combien de minutes la session attend déjà au lancement.
SESSIONS = [
    dict(key="7c1e9a52-velo", project="Appli vélo partagé", title="Parcours de location en 3 écrans",
         phases=[(0, "busy"), (52, "waiting"), (84, "busy")],
         said="Les trois écrans sont prêts dans 02_design. Je les envoie dans Figma ?",
         acts=[("mcp", "Figma", "get_design_context"), ("read", "01_recherche/irritants-location.md"),
               ("local-skill", "parcours-utilisateur"), ("skill", "frontend-design"),
               ("write", "02_design/ecran-reservation.html"), ("mcp", "Navigateur", "screenshot"),
               ("write", "02_design/ecran-deverrouillage.html"), ("rule", "memory")]),
    dict(key="3fa04d18-musee", project="Refonte site musée", title="Maquette de la page Expositions",
         phases=[(0, "busy"), (18, "waiting"), (104, "busy")],
         said="Je garde le bandeau sombre en haut de la page Expositions, ou on teste la version claire ?",
         acts=[("skill", "web-design-guidelines"), ("read", "brief/arborescence.md"),
               ("write", "maquettes/expositions.html"), ("local-agent", "relecteur-accessibilite", "relire la page"),
               ("mcp", "Chrome", "navigate")]),
    dict(key="b82d6c07-atlas", project="design-system-atlas", title="Tokens de couleur, version 2",
         phases=[(0, "busy"), (76, "waiting"), (116, "busy")],
         said="Deux couleurs ne passent pas le contraste AA. Je propose des teintes plus foncées ?",
         acts=[("read", "tokens/couleurs.json"), ("local-skill", "tokens-atlas"), ("mcp", "Figma", "get_variable_defs"),
               ("local-agent", "verif-contraste", "contraste des boutons"), ("write", "tokens/couleurs.json"),
               ("bash", "Génère la documentation des tokens"), ("write", "docs/couleurs.md"), ("rule", "claude")]),
    dict(key="e40b71c3-tele", project="Étude télétravail", title="Synthèse des 12 entretiens",
         phases=[(0, "waiting"), (58, "busy"), (96, "waiting")], w=26,
         said="La synthèse est prête : 4 thèmes et 9 citations. Je la mets en Word ou en page web ?",
         acts=[("mcp", "Google Drive", "search"), ("local-skill", "grille-entretien"), ("read", "entretiens/entretien-07.md"), ("skill", "docx"),
               ("write", "synthese/synthese-entretiens.md")]),
    dict(key="5d93f2aa-deck", project="deck-strategie-2027", title="Deck stratégie, 12 slides",
         phases=[(0, "waiting"), (24, "busy"), (108, "waiting")], w=4,
         said="Le deck est prêt en PowerPoint et en PDF dans exports. Tu le valides ?",
         acts=[("mcp", "Google Drive", "fetch"), ("skill", "pptx"), ("local-skill", "modele-deck"), ("read", "sources/chiffres-2026.xlsx"),
               ("skill", "canvas-design"), ("write", "slides/deck-strategie.pptx"), ("agent", "relecteur", "relire le deck"),
               ("shared", "Documents", "charte-graphique.pdf"), ("write", "exports/deck-strategie.pdf")]),
]
SUBS = [  # agents secondaires lancés par une session : (clé du parent, type, titre, moments de la boucle)
    dict(parent="7c1e9a52-velo", type="Explore", title="Chercher les écrans existants", on=[(0, 44), (84, LOOP)],
         acts=[("read", "02_design/ecran-accueil.html"), ("read", "00_sources/benchmark-applis.pdf")]),
]

SESSIONS, SUBS = en(SESSIONS), en(SUBS)

rng = random.Random(7)
EVENTS = []
LAST = {}          # dernier appel de chaque session : (ts, what)
LOCK = threading.Lock()
_n = [0]


def make(sess_key, parent, project, spec, ts):
    tool, calls = act(spec, project)
    _n[0] += 1
    bid = f"demo{_n[0]:06d}"
    out = [{"id": f"{bid}:{i}", "ts": ts, "agent": sess_key, "parent": parent, "project": project, "tool": tool, **c}
           for i, c in enumerate(calls)]
    LAST[sess_key] = (ts, calls[0]["what"])
    return out


def seed_history():
    """24 h d'activité passée : les sessions ouvertes ont déjà travaillé, d'anciennes sessions closes aussi."""
    now = T0
    past_specs = {
        "Appli vélo partagé": [("read", "00_sources/brief-client.pdf"), ("skill", "doc-coauthoring"), ("mcp", "Notion", "search"),
                               ("write", "01_recherche/irritants-location.md"), ("mcp", "Figma", "get_screenshot")],
        "Refonte site musée": [("read", "brief/arborescence.md"), ("skill", "frontend-design"), ("write", "site/index.html"),
                               ("mcp", "Navigateur", "screenshot")],
        "design-system-atlas": [("read", "composants/bouton.md"), ("mcp", "Figma", "get_variable_defs"),
                                ("write", "src/button.css"), ("bash", "Lance les tests visuels")],
        "Étude télétravail": [("mcp", "Google Drive", "fetch"), ("read", "entretiens/entretien-03.md"),
                              ("skill", "compte-rendu"), ("mcp", "Google Agenda", "list_events")],
        "deck-strategie-2027": [("read", "sources/notes-comite.md"), ("skill", "pptx"), ("web", "tendances design 2027")],
        "newsletter-asso": [("mcp", "Gmail", "create_draft"), ("skill", "relire-un-texte"), ("write", "numeros/decembre.md"),
                            ("mcp", "Canva", "generate-design"), ("read", "images/marche-de-noel.jpg")],
        "carnet-recettes": [("read", "recettes/tarte-aux-pommes.md"), ("write", "src/index.html"), ("skill", "theme-factory"),
                            ("bash", "Prévisualise le site")],
        "portfolio": [("read", "projets/liste.md"), ("skill", "brand-guidelines")],
    }
    ages = {"Appli vélo partagé": (2, 20), "Refonte site musée": (1, 22), "design-system-atlas": (3, 18),
            "Étude télétravail": (1, 16), "deck-strategie-2027": (4, 23), "newsletter-asso": (0.15, 0.5),
            "carnet-recettes": (5, 21), "portfolio": (9, 14)}
    past_specs, ages = en(past_specs), en(ages)
    for p, specs in past_specs.items():
        lo, hi = ages[p]
        for s in range(2 if hi - lo > 2 else 1):
            key = f"old{rng.randrange(16**6):06x}-{s}"
            start = now - rng.uniform(lo, hi) * 3600
            for j in range(rng.randint(6, 12)):
                EVENTS.extend(make(key, None, p, rng.choice(specs), start + j * rng.uniform(20, 90)))
    # ce que les sessions ouvertes ont déjà fait avant le début de la boucle
    for s in SESSIONS:
        start = now - rng.uniform(0.3, 1.2) * 3600
        for j, spec in enumerate(s["acts"] * 2):
            EVENTS.extend(make(s["key"], None, s["project"], spec, start + j * rng.uniform(25, 70)))
    EVENTS.sort(key=lambda e: e["ts"])
    LAST.clear()


def loop_t():
    return (time.time() - T0) % LOOP


def status_of(s, t):
    st = "waiting"
    for start, state in s["phases"]:
        if t >= start:
            st = state
    return st


def phase_start(s, t):
    """Début de l'état en cours, en secondes de boucle (négatif s'il a commencé à la fin de la boucle d'avant)."""
    first, last = s["phases"][0], s["phases"][-1]
    if (len(s["phases"]) == 1 or t < s["phases"][1][0]) and first[1] == last[1]:
        return last[0] - LOOP
    return max(start for start, _ in s["phases"] if t >= start)


def sub_on(b, t):
    return any(a <= t < z for a, z in b["on"])


def demo_agents():
    t, now = loop_t(), time.time()
    out = []
    for s in SESSIONS:
        st = status_of(s, t)
        since = now - (t - phase_start(s, t))
        if since < T0 and s.get("w"):
            since = T0 - s["w"] * 60
        last, what = LAST.get(s["key"], (since, ""))
        out.append({"key": s["key"], "parent": None, "project": s["project"], "title": s["title"],
                    "what": what, "last": last, "status": st, "sub": False, "type": "",
                    "since": since, "said": s["said"] if st == "waiting" else "", "turn": since})
    for b in SUBS:
        if sub_on(b, t):
            last, what = LAST.get(b["parent"] + ":sub", (now, ""))
            out.append({"key": b["parent"] + ":sub", "parent": b["parent"], "project": next(
                s["project"] for s in SESSIONS if s["key"] == b["parent"]), "title": b["title"], "what": what,
                "last": last, "status": "busy", "sub": True, "type": b["type"], "since": now,
                "said": "", "turn": 0})
    out.sort(key=lambda a: a["key"])
    return out


def demo_titles():
    return {s["key"]: s["title"] for s in SESSIONS}


def ticker():
    """Toutes les 0,7 s : les agents qui travaillent agissent, et l'état des agents part vers la page."""
    nxt = {s["key"]: T0 + 0.8 + i * 0.6 for i, s in enumerate(SESSIONS)}
    nxt.update({b["parent"] + ":sub": T0 + 1.4 for b in SUBS})
    idx = {k: 0 for k in nxt}
    last_agents = None
    while True:
        time.sleep(0.35)
        now, t = time.time(), loop_t()
        new = []
        for s in SESSIONS:
            k = s["key"]
            if status_of(s, t) == "busy" and now >= nxt[k]:
                spec = s["acts"][idx[k] % len(s["acts"])]
                idx[k] += 1
                new += make(k, None, s["project"], spec, now)
                nxt[k] = now + rng.uniform(3.2, 5.6)
        for b in SUBS:
            k = b["parent"] + ":sub"
            if sub_on(b, t) and now >= nxt[k]:
                proj = next(s["project"] for s in SESSIONS if s["key"] == b["parent"])
                spec = b["acts"][idx[k] % len(b["acts"])]
                idx[k] += 1
                evs = make(k, b["parent"], proj, spec, now)
                new += evs
                nxt[k] = now + rng.uniform(3.4, 5.4)
        if new:
            with LOCK:
                EVENTS.extend(new)
                cut = now - 48 * 3600
                while EVENTS and EVENTS[0]["ts"] < cut:
                    EVENTS.pop(0)
            S.HUB.broadcast({"type": "calls", "events": new})
        ag = demo_agents()
        sig = json.dumps([(a["key"], a["status"], a["what"]) for a in ag])
        if sig != last_agents:
            last_agents = sig
            S.HUB.broadcast({"type": "agents", "agents": ag, "open": [s["key"] for s in SESSIONS], "now": now})


def locate(kind, name, project):
    if kind == "rules":
        return f"{BASE}/{project}/CLAUDE.md" if project else f"{HOME}/.claude/CLAUDE.md"
    if kind == "memory":
        return f"{HOME}/.claude/memory/"
    if kind in ("skill", "agent"):
        return f"{HOME}/.claude/{kind}s/{name}"
    if kind == "dir":
        return f"{BASE}/{project}/{name}"
    return None


# le flux en direct de server.py appelle ces fonctions : on les remplace par celles de la démo
S.agents_now = demo_agents
S.titles = demo_titles
S.HUB.registry = {s["key"]: {} for s in SESSIONS}


class DemoHandler(S.Handler):
    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/history":
            with LOCK:
                evs = list(EVENTS)
            return self.send_json({"now": time.time(), "projects": NAMES, "events": evs, "titles": demo_titles(),
                                   "agents": demo_agents(), "open": [s["key"] for s in SESSIONS], "demo": True, "t0": T0})
        if u.path == "/project":
            name = S.nfc((q.get("name") or [""])[0])
            if name not in PROJ:
                return self.send_body(404, "text/plain", b"unknown project")
            return self.send_json(structure(name))
        if u.path == "/inventory":
            return self.send_json({"skills": sorted(SKILLS), "mcp": sorted(MCP), "agents": AGENT_TYPES,
                                   "repos": {p: structure(p)["locals"] for p in NAMES}})
        if u.path == "/locate":
            g = lambda k: S.nfc((q.get(k) or [""])[0])
            return self.send_json({"path": locate(g("kind"), g("name"), g("project"))})
        return super().do_GET()

    def do_POST(self):
        # démo : on n'ouvre rien et on n'écrit rien sur le Mac
        self.send_json({"ok": False, "demo": True})


def main():
    seed_history()
    try:
        srv = S.ThreadingHTTPServer(("127.0.0.1", S.PORT), DemoHandler)
    except OSError:
        print("The port is taken: the demo may already be running." if ENGLISH else
              "Le port est déjà pris : la démo tourne peut-être déjà.", flush=True)
        return
    threading.Thread(target=ticker, daemon=True).start()
    srv.daemon_threads = True
    print(f"Carte mère, demo: http://localhost:{S.PORT}/?lang=en" if ENGLISH else
          f"Carte mère, démo : http://localhost:{S.PORT}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
