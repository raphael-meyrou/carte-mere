#!/usr/bin/env python3
"""Carte mère : ce qui tourne dans tes projets, en direct.

Le serveur lit la FIN des transcripts Claude Code (~/.claude/projects/**.jsonl)
au fur et à mesure qu'ils s'écrivent. Chaque appel d'outil (skill, connecteur MCP,
sous-agent, lecture d'un fichier…) devient un événement, poussé à la page par SSE.
Aucun parcours des dossiers : seuls les dossiers de premier et second niveau d'un projet
sont listés, quand on zoome dessus.

Lancer : python3 server.py   puis ouvrir http://localhost:8765
"""

import collections
import json
import os
import queue
import re
import threading
import time
import unicodedata
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HOME = Path.home()
def _roots():
    """Dossiers de projets : DASH_ROOTS (séparés par « : », « ; » sous Windows), sinon dossiers.txt à côté de ce fichier
    (un chemin par ligne, # pour un commentaire), sinon ~/Projets. Chaque sous-dossier est un repo de la carte."""
    env = os.environ.get("DASH_ROOTS")
    lines = env.split(os.pathsep) if env else []
    if not lines:
        try:
            lines = (Path(__file__).resolve().parent / "dossiers.txt").read_text(encoding="utf-8").splitlines()
        except OSError:
            lines = []
    roots = []
    for line in lines:
        line = line.split("#", 1)[0].strip()
        if line:
            p = Path(os.path.expanduser(line))
            if p not in roots:
                roots.append(p)
    return roots or [HOME / "Projets"]


ROOTS = _roots()
ROOT = ROOTS[0]                  # le premier dossier gagne si deux projets ont le même nom
CLAUDE = HOME / ".claude"
TRANSCRIPTS = CLAUDE / "projects"
PORT = int(os.environ.get("DASH_PORT", "8765"))
HERE = Path(__file__).resolve().parent

HISTORY_HOURS = 48          # ce que la page peut rejouer
TAIL_BYTES = 3_000_000      # au démarrage, on ne lit que la fin de chaque transcript
ACTIVE_S = 120              # une session est active si son transcript a bougé depuis 2 min
ELSEWHERE = "Ailleurs"      # sessions ouvertes hors des dossiers de projets
WAIT_S = 2 * 3600           # au-delà de 2 h sans réponse, la session est considérée comme en pause, pas « en attente »

ROOT_S = str(ROOT).replace("\\", "/")
HOME_S = str(HOME).replace("\\", "/")


def nfc(s):
    s = unicodedata.normalize("NFC", s or "")
    return s.replace("\\", "/") if os.name == "nt" else s   # Windows : C:\\x\\y -> C:/x/y


def _isabs(p):
    """Chemin absolu : /… (Mac, Linux) ou C:/… (Windows)."""
    return p.startswith("/") or bool(re.match(r"^[A-Za-z]:/", p))


# --------------------------------------------------------------------------
# Noms propres des serveurs MCP
# --------------------------------------------------------------------------
MCP_NAMES = {
    "Claude_Browser": "Navigateur", "claude-in-chrome": "Chrome",
    "plugin_pdf-viewer_pdf": "PDF", "terminal": "Terminal", "visualize": "Visualize",
    "scheduled-tasks": "Tâches planifiées", "mcp-registry": "Registre MCP",
    "Claude_Code_iOS_Simulator": "Simulateur iOS",
    # Connecteurs du compte Claude : leur identifiant change d'un compte à l'autre. S'ils s'affichent « MCP xxxx »
    # sur la carte, ajouter ici "xxxxxxxx": "Nom" (voir INSTALLER.md).
}
MCP_KEYWORDS = [("figma", "Figma"), ("eleven", "ElevenLabs"), ("vercel", "Vercel"),
                ("gmail", "Gmail"), ("drive", "Google Drive"), ("slack", "Slack"),
                ("notion", "Notion"), ("github", "GitHub"), ("linear", "Linear"),
                ("adobe", "Adobe"), ("canva", "Canva"), ("miro", "Miro")]
APP_TOOLS = {"ToolSearch", "AskUserQuestion", "SendMessage", "ListAgents", "SendUserFile",
             "TaskStop", "Monitor", "SubagentHandback", "TodoWrite", "TaskCreate",
             "TaskUpdate", "TaskList", "TaskGet", "ExitPlanMode", "EnterPlanMode",
             "ScheduleWakeup", "CronCreate", "CronDelete", "CronList", "Workflow"}


def mcp_name(server, tool):
    if server in MCP_NAMES:
        return MCP_NAMES[server]
    if server[:8] in MCP_NAMES:
        return MCP_NAMES[server[:8]]
    low = (server + " " + tool).lower()
    for k, v in MCP_KEYWORDS:
        if k in low:
            return v
    if re.match(r"^[0-9a-f]{8}-", server):
        return "MCP " + server[:4]
    return server.replace("_", " ").replace("-", " ").strip().title()


# --------------------------------------------------------------------------
# Structure d'un projet (seulement 2 niveaux de dossiers, en cache)
# --------------------------------------------------------------------------
_struct_cache = {}
KIND_RULES = [
    (r"brief|source|transcript|research|recherche|insight|interview|00_", "sources"),
    (r"deliver|livrable|present|deck|slide|rendu|export|1-site|site$", "livrables"),
    (r"design|brand|marque|ui|kit|template|gabarit", "design"),
    (r"script|src|code|outil|tool|automati|fabrication|evals?", "code"),
    (r"doc|vision|knowledge|governance|guide|cas-usage|cadrage", "docs"),
    (r"archive|ancien|old", "archive"),
]


def block_kind(name):
    low = name.lower()
    for pat, kind in KIND_RULES:
        if re.search(pat, low):
            return kind
    return "dossier"


def is_subproject(d):
    return any((d / n).exists() for n in ("CLAUDE.md", "AGENTS.md", ".claude", ".git"))


def visible_dirs(d):
    try:
        return sorted(nfc(e.name) for e in os.scandir(d) if e.is_dir()
                      and not e.name.startswith((".", "_", "~")) and e.name != "node_modules")
    except OSError:
        return []


def structure(project):
    hit = _struct_cache.get(project)
    if hit and time.time() - hit[0] < 60:
        return hit[1]
    proj = project_dir(project)
    subs, blocks, locals_ = set(), [], []
    for name in visible_dirs(proj):
        d = proj / name
        if is_subproject(d):
            subs.add(name)
            kids = visible_dirs(d)
            blocks += [name + "/" + k for k in kids] or [name]
        else:
            blocks.append(name)
    blocks.append("racine")

    def add_locals(base, prefix):
        for n in ("CLAUDE.md", "AGENTS.md"):
            if (base / n).exists():
                locals_.append({"id": "rules", "label": (prefix + n), "kind": "rules"})
        for sub, kind in (("skills", "skill"), ("agents", "agent")):
            try:
                for e in sorted(os.scandir(base / ".claude" / sub), key=lambda e: e.name.lower()):
                    # un skill est un dossier avec son SKILL.md, un agent est un fichier .md : le reste n'est ni l'un ni l'autre
                    ok = os.path.isfile(os.path.join(e.path, "SKILL.md")) if kind == "skill" else e.name.endswith(".md")
                    nm = nfc(e.name[:-3] if e.name.endswith(".md") else e.name)
                    if ok and not nm.startswith("."):
                        locals_.append({"id": kind + ":" + nm, "label": nm, "kind": kind})
            except OSError:
                pass
    add_locals(proj, "")
    for s in sorted(subs):
        add_locals(proj / s, s + "/")
    seen, uniq = set(), []
    for l in locals_:
        if l["id"] in seen:
            continue
        seen.add(l["id"])
        uniq.append(l)
    data = {"name": project, "subs": sorted(subs),
            "blocks": [{"id": b, "label": b.split("/")[-1], "parent": b.split("/")[0] if "/" in b else "",
                        "kind": block_kind(b.split("/")[-1])} for b in blocks],
            "locals": uniq}
    _struct_cache[project] = (time.time(), data)
    return data


def project_dirs():
    """Nom du projet -> dossier, pour tous les dossiers de projets (le premier gagne en cas de doublon)."""
    out = {}
    for root in ROOTS:
        try:
            for p in root.iterdir():
                # un dossier de projets rangé dans un autre (~/Projets et ~/Projets/Clients) n'est pas lui-même un projet
                if p.is_dir() and not p.name.startswith((".", "_")) and p not in ROOTS:
                    out.setdefault(nfc(p.name), p)
        except OSError:
            pass
    return out


def projects():
    return sorted(project_dirs())


def project_dir(name):
    known_projects()
    return _proj_cache[2].get(name) or ROOT / name


_proj_cache = [0, [], {}]


def known_projects():
    if time.time() - _proj_cache[0] > 30:
        dirs = project_dirs()
        _proj_cache[:] = [time.time(), sorted(dirs), dirs]
    return _proj_cache[1]


def split_project(path):
    """Chemin -> (projet, chemin relatif dans le projet), ou None hors des dossiers de projets."""
    path = nfc(path)
    for root in ROOTS:
        rs = nfc(str(root))
        if path.startswith(rs + "/"):
            name, _, rel = path[len(rs) + 1:].partition("/")
            if name in known_projects() and nfc(str(project_dir(name))) == rs + "/" + name:
                return name, rel
    return None


def project_of(path):
    hit = split_project(path or "")
    return hit[0] if hit else None


def local_hit(project, rel):
    """Chemin relatif dans un projet -> bloc (dossier clé) ou élément local (règles, skill, agent)."""
    parts = [p for p in rel.split("/") if p]
    if not parts:
        return {"block": "racine"}
    st = structure(project)
    if parts[0] in st["subs"] and len(parts) > 1:
        head, parts = parts[0] + "/", parts[1:]
    else:
        head = ""
    if parts[0] in ("CLAUDE.md", "AGENTS.md"):
        return {"local": "rules"}
    if parts[0] == ".claude" and len(parts) > 2 and parts[1] in ("skills", "agents"):
        nm = parts[2][:-3] if parts[2].endswith(".md") else parts[2]
        return {"local": ("skill:" if parts[1] == "skills" else "agent:") + nm}
    if parts[0] == ".claude":
        return {"local": "rules"}
    if len(parts) == 1:
        return {"block": head.rstrip("/") or "racine"} if head else {"block": "racine"}
    return {"block": head + parts[0]}


# --------------------------------------------------------------------------
# Classement d'un appel d'outil
# --------------------------------------------------------------------------
def abs_path(p, cwd):
    if not p:
        return None
    if p.startswith("~/"):
        p = HOME_S + p[1:]
    elif not _isabs(p):
        if not cwd:
            return None
        p = os.path.normpath(os.path.join(cwd, p))
    return nfc(p)


def classify_path(p, project, cwd):
    """-> (cible globale, catégorie, étiquette, impact local) pour un chemin de fichier."""
    if not p:
        return None
    if not _isabs(p):
        if p.startswith("~/"):
            p = HOME_S + p[1:]
        elif cwd:
            p = os.path.normpath(os.path.join(cwd, p))
        else:
            return None
    p = nfc(p)
    fname = p.rstrip("/").split("/")[-1]
    cl = str(CLAUDE).replace("\\", "/") + "/"
    if p.startswith(cl):
        rest = p[len(cl):]
        m = re.search(r"(?:^|/)skills/([^/]+)", rest)
        if m and not any(ch in m.group(1) for ch in "*?[{$"):     # pas un motif de recherche (« skills/* »)
            return ("skill:" + m.group(1), "skill", m.group(1), None, fname)
        m = re.search(r"(?:^|/)agents/([^/]+?)(?:\.md)?$", rest)
        if m and not any(ch in m.group(1) for ch in "*?[{$"):
            return ("sub:" + m.group(1), "sub", m.group(1), None, fname)
        if "/memory/" in "/" + rest:
            return ("rule:memory", "rule", "Mémoire", None, fname)
        if rest.startswith("CLAUDE.md"):
            return ("rule:claude", "rule", "CLAUDE.md global", None, fname)
        if rest.startswith("settings"):
            return ("rule:settings", "rule", "Réglages", None, fname)
        if rest.startswith("plugins"):
            return ("rule:plugins", "rule", "Plugins", None, fname)
        if rest.startswith("projects/"):
            return ("rule:transcripts", "rule", "Transcripts", None, fname)
        return None
    if p.startswith(ROOT_S + "/") and not project_of(p):
        return ("shared:Racine des projets", "shared", "Racine des projets", None, fname)
    sp = split_project(p)
    if sp:
        other, rel = sp
        rel = rel.lstrip("/")
        hit = dict(local_hit(other, rel), project=other, file=fname)
        if other == project:
            return (None, "local", None, hit, fname)
        return ("proj:" + other, "proj", other, hit, fname)
    if p.startswith(("/tmp", "/private/", "/var/", "/dev/", "/usr/", "/bin", "/opt", "/Library/Developer")):
        return None
    if p.startswith(HOME_S + "/Library/Application Support/Claude"):
        return None
    if p.startswith(HOME_S + "/"):
        parts = p[len(HOME_S) + 1:].split("/")
        if parts[0] == "Library" and len(parts) > 2 and parts[1] == "CloudStorage":
            # un autre dossier OneDrive/Box : on garde le dossier de 1er niveau (« Documents »…)
            if len(parts) <= 4:
                return None
            label, depth = parts[3], 4
        elif parts[0] in ("Projets", "Documents", "Desktop", "Downloads", "code"):
            if len(parts) <= 2:
                return None
            label, depth = parts[1], 2
        elif len(parts) <= 1:
            return None
        else:
            label, depth = parts[0], 1
        # seulement un vrai dossier : pas un motif de recherche (« * ») ni un chemin inventé dans une commande
        if any(ch in label for ch in "*?[{$") or not os.path.isdir(os.path.join(HOME_S, *parts[:depth])):
            return None
        if Path(HOME_S, *parts[:depth]) in ROOTS:      # le dossier qui range les projets n'est pas un « dossier partagé »
            return None
        label = nfc(re.sub(r"^\d+\.\s*", "", label))
        if label.startswith((".", "_")) or label in ("Library", "Applications", "bin"):
            return None
        return ("shared:" + label, "shared", label, None, fname)
    return None


PATH_TOKEN = re.compile(r'"([^"]+)"|\'([^\']+)\'|([^\s"\'|;&<>()]+)')


def bash_paths(cmd, cwd):
    """Chemins cités dans une commande : absolus, ou relatifs commençant par un vrai dossier du projet."""
    out = []
    proj = project_of(cwd or "")
    names = set()
    if proj:
        base = Path(cwd)
        names = set(visible_dirs(base)) | {".claude", "CLAUDE.md", "AGENTS.md"}
    for m in PATH_TOKEN.finditer(cmd or ""):
        tok = m.group(1) or m.group(2) or m.group(3) or ""
        if "/" not in tok or "$" in tok or tok.startswith(("-", "http")) or len(tok) > 400:
            continue
        if tok.startswith(("/", "~/")):
            out.append(tok)
        elif proj and tok.lstrip("./").split("/")[0] in names:
            out.append(tok)
        if len(out) >= 6:
            break
    return out


BASH_SKIP = re.compile(r"^(#|\(|\{|\w+=|(cd|mkdir|export|set|echo|printf|sleep|source|for|while|if|do|then|else|fi|done|true|wait|exec|time|sudo|test|\[)\b)")


def bash_word(cmd):
    """Une commande sans description : le premier programme qui compte (« cd …; S=…; python3 x.py » -> python3)."""
    for part in re.split(r"[\n;|]|&&", cmd or ""):
        part = part.strip()
        if part and not BASH_SKIP.match(part):
            word = part.split()[0].strip("\"'").split("/")[-1]
            if re.match(r"^[A-Za-z][\w.+-]*$", word):
                return word
    return "commande"


def classify(name, inp, cwd, project):
    """Un appel d'outil -> liste de cibles {tgt, cat, label, hit, what}."""
    inp = inp if isinstance(inp, dict) else {}
    out = []

    def add(tgt, cat, label, what, hit=None, path=None):
        out.append({"tgt": tgt, "cat": cat, "label": label, "what": what, "hit": hit, "path": path})

    def add_path(p, verb):
        r = classify_path(p, project, cwd)
        if not r:
            return False
        tgt, cat, label, hit, fname = r
        ap = abs_path(p, cwd)
        if cat == "local":
            add(None, "local", None, f"{verb} {fname}", hit, ap)
        else:
            add(tgt, cat, label, f"{verb} {fname}", hit, ap)
        return True

    if name.startswith("mcp__"):
        parts = name.split("__")
        server, tool = parts[1], (parts[2] if len(parts) > 2 else "")
        if server.startswith("ccd_"):
            add("core:app", "core", "Coordination", "App · " + tool)
        else:
            nm = mcp_name(server, tool)
            add("mcp:" + nm, "mcp", nm, f"{nm} · {tool}")
    elif name == "Skill":
        sk = str(inp.get("skill") or inp.get("name") or "skill").split(":")[-1]
        st = structure(project) if project and project != ELSEWHERE else None
        if st and any(l["id"] == "skill:" + sk for l in st["locals"]):
            add(None, "local", None, "Skill · " + sk, {"project": project, "local": "skill:" + sk})
        else:
            add("skill:" + sk, "skill", sk, "Skill · " + sk)
    elif name in ("Agent", "Task"):
        typ = str(inp.get("subagent_type") or "general-purpose")
        what = "Sous-agent · " + str(inp.get("description") or typ)[:60]
        st = structure(project) if project and project != ELSEWHERE else None
        if st and any(l["id"] == "agent:" + typ for l in st["locals"]):      # agent du projet : il n'est pas à la racine
            add(None, "local", None, what, {"project": project, "local": "agent:" + typ})
        else:
            add("sub:" + typ, "sub", typ, what)
    elif name in ("Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "Glob", "Grep", "LS"):
        verb = {"Read": "Lit", "Glob": "Cherche", "Grep": "Cherche", "LS": "Liste"}.get(name, "Écrit")
        p = inp.get("file_path") or inp.get("notebook_path") or inp.get("path") or ""
        if not add_path(p, verb):
            add("core:" + ("read" if verb != "Écrit" else "write"), "core",
                "Lecture" if verb != "Écrit" else "Écriture", f"{verb} {p.split('/')[-1] or p}")
    elif name == "Bash":
        cmd = str(inp.get("command") or "")
        desc = str(inp.get("description") or "")[:70] or "Terminal · " + bash_word(cmd)
        add("core:bash", "core", "Terminal", desc)
        seen = set()
        for tok in bash_paths(cmd, cwd):
            r = classify_path(tok, project, cwd)
            if not r:
                continue
            key = (r[0], json.dumps(r[3], sort_keys=True))
            if key in seen:
                continue
            seen.add(key)
            tgt, cat, label, hit, fname = r
            add(tgt, cat, label, desc, hit, abs_path(tok, cwd))
            if len(seen) >= 3:
                break
    elif name in ("WebSearch", "WebFetch"):
        q = str(inp.get("query") or inp.get("url") or "")
        add("core:web", "core", "Web", "Web · " + q[:60])
    elif name == "Artifact":
        add("mcp:Artifacts", "mcp", "Artifacts", "Artifact · " + str(inp.get("action") or "publish"))
    elif name in APP_TOOLS:
        add("core:app", "core", "Coordination", name)
    else:
        add("core:app", "core", "Coordination", name)
    return out


# --------------------------------------------------------------------------
# Lecture incrémentale des transcripts
# --------------------------------------------------------------------------
def ts_of(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return time.time()


class Tail:
    def __init__(self, path):
        self.path = path
        self.offset = 0
        self.buf = b""
        self.mtime = 0
        self.cwd = None
        self.title = None
        self.what = ""
        self.said = ""
        self.touch = collections.Counter()   # projets réellement touchés (sessions hors projet)
        self.home = None
        self.turn = 0                        # heure de ton dernier message : début de la tâche en cours                     # projet de rattachement, gardé tant qu'un autre ne le dépasse pas nettement
        if path.parent.name == "subagents":
            self.sid = path.parent.parent.name
            self.aid = path.stem.replace("agent-", "")
            self.key = self.sid + ":" + self.aid
            self.parent = self.sid
            try:
                meta = json.loads(path.with_name(path.stem + ".meta.json").read_text(encoding="utf-8"))
            except Exception:
                meta = {}
            self.title = meta.get("description") or meta.get("agentType") or "Sous-agent"
            self.agent_type = meta.get("agentType") or ""
        else:
            self.sid = path.stem
            self.aid = None
            self.key = self.sid
            self.parent = None
            self.agent_type = ""

    @property
    def project(self):
        p = project_of(self.cwd or "")
        if p:
            return p
        if self.touch:
            # Rattachement stable : une session hors projet va dans le projet où elle travaille surtout
            # (au moins 5 fichiers et les deux tiers de ce qu'elle touche). Une fois rattachée, elle n'en change
            # que si un autre projet compte deux fois plus de fichiers ; elle ne saute plus d'un repo à l'autre.
            top, n = self.touch.most_common(1)[0]
            if self.home is None:
                if n >= 5 and n * 3 >= sum(self.touch.values()) * 2:
                    self.home = top
            elif top != self.home and n >= 2 * self.touch[self.home]:
                self.home = top
            if self.home:
                return self.home
        return ELSEWHERE if self.cwd else None


class Hub:
    def __init__(self):
        self.tails = {}
        self.history = []          # événements des dernières 48 h
        self.seen_ids = set()
        self.lock = threading.Lock()
        self.listeners = []
        self.registry = {}
        self.last_agents = None

    def broadcast(self, msg):
        data = json.dumps(msg, default=str)
        with self.lock:
            for q in list(self.listeners):
                try:
                    q.put_nowait(data)
                except queue.Full:
                    pass


HUB = Hub()


def discover(initial):
    cutoff = time.time() - HISTORY_HOURS * 3600
    try:
        dirs = [d for d in TRANSCRIPTS.iterdir() if d.is_dir()]
    except OSError:
        return
    for d in dirs:
        files = []
        try:
            files += list(d.glob("*.jsonl"))
            files += list(d.glob("*/subagents/agent-*.jsonl"))
        except OSError:
            continue
        for f in files:
            k = str(f)
            if k in HUB.tails:
                continue
            try:
                st = f.stat()
            except OSError:
                continue
            if st.st_mtime < cutoff:
                continue
            t = Tail(f)
            if initial or st.st_size > TAIL_BYTES:
                t.offset = max(0, st.st_size - TAIL_BYTES)
            HUB.tails[k] = t


def read_new(t, live):
    try:
        st = t.path.stat()
    except OSError:
        return []
    if st.st_mtime == t.mtime and st.st_size == t.offset:
        return []
    t.mtime = st.st_mtime
    if st.st_size < t.offset:          # fichier réécrit
        t.offset, t.buf = 0, b""
    try:
        with open(t.path, "rb") as fh:
            fh.seek(t.offset)
            chunk = fh.read(min(st.st_size - t.offset, 8_000_000))
    except OSError:
        return []
    first = t.offset > 0 and not t.buf and t.mtime and not live
    t.offset += len(chunk)
    data = t.buf + chunk
    lines = data.split(b"\n")
    t.buf = lines.pop()               # dernière ligne peut-être incomplète
    if first and lines:
        lines = lines[1:]             # on a commencé au milieu d'une ligne
    events = []
    now = time.time()
    for raw in lines:
        if not raw:
            continue
        said_line = b'"type":"assistant"' in raw and b'"type":"text"' in raw
        prompt_line = b'"type":"user"' in raw and b'"tool_result"' not in raw and b'"isMeta":true' not in raw
        if prompt_line and not t.aid:
            try:
                o = json.loads(raw)
                c = (o.get("message") or {}).get("content")
                txt = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text") if isinstance(c, list) else ""
                if txt.strip() and not txt.lstrip().startswith("<"):
                    t.turn = ts_of(o.get("timestamp") or "")
            except Exception:
                pass
            continue
        if not said_line and b'"tool_use"' not in raw and b'"customTitle"' not in raw and (t.cwd or b'"cwd"' not in raw):
            continue
        try:
            o = json.loads(raw)
        except Exception:
            continue
        if o.get("cwd"):
            t.cwd = nfc(o["cwd"])
        if o.get("customTitle") and not t.aid:
            t.title = o["customTitle"]
        if o.get("type") != "assistant":
            continue
        content = (o.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        ts = ts_of(o.get("timestamp") or "")
        # la dernière phrase écrite par l'agent : c'est souvent la question qu'il te pose quand il attend
        for b in content:
            if isinstance(b, dict) and b.get("type") == "text" and str(b.get("text", "")).strip():
                txt = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", str(b["text"]))
                txt = " ".join(txt.replace("*", "").replace("`", "").split())
                phrases = [p for p in re.split(r"(?<=[.!?…])\s+", txt) if len(p) > 3]
                question = [p for p in phrases[-4:] if p.rstrip().endswith("?")]
                best = (question or phrases or [txt])[-1]
                t.said = best if len(best) <= 200 else best[:197].rsplit(" ", 1)[0] + "…"
        for b in content:
            if not isinstance(b, dict) or b.get("type") != "tool_use":
                continue
            bid = b.get("id") or ""
            if bid in HUB.seen_ids:
                continue
            HUB.seen_ids.add(bid)
            proj = t.project or ELSEWHERE
            calls = classify(b.get("name", ""), b.get("input"), t.cwd, proj)
            if not project_of(t.cwd or ""):
                # session ouverte hors des dossiers de projets : on la rattache au projet qu'elle touche
                for c in calls:
                    hp = (c.get("hit") or {}).get("project")
                    if hp:
                        t.touch[hp] += 1
                if t.project != proj and t.project:
                    proj = t.project
                    calls = classify(b.get("name", ""), b.get("input"), t.cwd, proj)
            for i, c in enumerate(calls):
                ev = {"id": f"{bid}:{i}", "ts": ts, "agent": t.key, "parent": t.parent,
                      "project": proj, "tool": b.get("name", ""), **c}
                events.append(ev)
                if i == 0 and c["tgt"] != "core:app":
                    t.what = c["what"]
    cutoff = now - HISTORY_HOURS * 3600
    events = [e for e in events if e["ts"] >= cutoff]
    return events


def registry():
    out = {}
    try:
        files = list((CLAUDE / "sessions").glob("*.json"))
    except OSError:
        return out
    for f in files:
        try:
            o = json.loads(f.read_text(encoding="utf-8"))
            os.kill(int(o.get("pid")), 0)
        except Exception:
            continue
        out[o.get("sessionId")] = {"name": o.get("name"), "status": o.get("status"),
                                   "since": (o.get("statusUpdatedAt") or o.get("updatedAt") or 0) / 1000}
    return out


PROMPT_TS = re.compile(rb'"timestamp":"([^"]+)"')


def last_prompt(path, limit=64_000_000):
    """Heure de ton dernier message, en remontant le transcript par blocs (les images le rendent énorme)."""
    try:
        size = path.stat().st_size
        with open(path, "rb") as fh:
            end, tail = size, b""
            while end > 0 and size - end < limit:
                start = max(0, end - 4_000_000)
                fh.seek(start)
                block = fh.read(end - start) + tail
                lines = block.split(b"\n")
                tail = lines.pop(0) if start > 0 else b""
                for raw in reversed(lines):
                    if (b'"promptId"' in raw and b'"type":"user"' in raw and b'"tool_result"' not in raw
                            and b'"isMeta":true' not in raw and b'"type":"text"' in raw):
                        m = PROMPT_TS.search(raw)
                        if m:
                            return ts_of(m.group(1).decode())
                end = start
    except OSError:
        pass
    return 0


def agents_now():
    now = time.time()
    reg = HUB.registry
    out = []
    for t in HUB.tails.values():
        r = reg.get(t.sid) if not t.aid else None
        busy = bool(r and r.get("status") == "busy")
        # session ouverte, tour terminé : elle attend ta réponse
        waiting = bool(r and r.get("status") == "idle" and now - (r.get("since") or 0) < WAIT_S)
        if now - t.mtime > ACTIVE_S and not busy and not waiting:
            continue
        if not t.cwd:
            continue
        title = (r or {}).get("name") or t.title or "Session"
        if busy and not t.turn and not t.aid and not getattr(t, "turn_scanned", False):
            t.turn_scanned = True          # une seule fois : le dernier message est plus loin que la fin relue
            t.turn = last_prompt(t.path)
        out.append({"key": t.key, "parent": t.parent, "project": t.project or ELSEWHERE,
                    "title": title, "what": t.what, "last": t.mtime,
                    "status": "busy" if busy or (now - t.mtime < 20 and not waiting) else
                              "waiting" if waiting else "idle",
                    "sub": bool(t.aid), "type": t.agent_type,
                    "since": (r or {}).get("since") or t.mtime, "said": t.said, "turn": t.turn})
    out.sort(key=lambda a: a["key"])
    return out


def titles():
    reg = HUB.registry
    return {t.key: ((reg.get(t.sid) or {}).get("name") if not t.aid else None) or t.title or "Session"
            for t in HUB.tails.values()}


def watcher():
    discover(initial=True)
    for t in list(HUB.tails.values()):
        HUB.history += read_new(t, live=False)
    HUB.history.sort(key=lambda e: e["ts"])
    HUB.registry = registry()
    print(f"Historique : {len(HUB.history)} appels dans {len(HUB.tails)} transcripts", flush=True)
    tick = 0
    while True:
        time.sleep(0.7)
        tick += 1
        try:
            if tick % 6 == 0:
                discover(initial=False)
                HUB.registry = registry()
            fresh = []
            for t in list(HUB.tails.values()):
                fresh += read_new(t, live=True)
            if fresh:
                fresh.sort(key=lambda e: e["ts"])
                HUB.history += fresh
                cutoff = time.time() - HISTORY_HOURS * 3600
                if HUB.history and HUB.history[0]["ts"] < cutoff:
                    HUB.history = [e for e in HUB.history if e["ts"] >= cutoff]
                live = [e for e in fresh if time.time() - e["ts"] < 120]
                if live:
                    HUB.broadcast({"type": "calls", "events": live})
            ag = agents_now()
            sig = json.dumps([(a["key"], a["status"], a["what"], a["title"]) for a in ag] + sorted(HUB.registry))
            if sig != HUB.last_agents or tick % 8 == 0:
                HUB.last_agents = sig
                HUB.broadcast({"type": "agents", "agents": ag, "open": sorted(HUB.registry), "now": time.time()})
        except Exception as e:     # le serveur ne doit jamais tomber
            print("watch error:", repr(e), flush=True)


# --------------------------------------------------------------------------
# Ouvrir un fichier ou un dossier, retrouver le fichier d'un skill
# --------------------------------------------------------------------------
SKILL_ROOTS = [CLAUDE / "skills", CLAUDE / "plugins",
               HOME / "Library/Application Support/Claude/local-agent-mode-sessions"]
def SHARED_BASES():
    """Dossiers où vivent les « dossiers partagés » (premier niveau seulement)."""
    cloud = []
    try:
        cloud = [Path(e.path) for e in os.scandir(HOME / "Library/CloudStorage") if e.is_dir()]
    except OSError:
        pass
    return [HOME / d for d in ("Projets", "Documents", "Desktop", "Downloads", "code")] + cloud


OPEN_ROOTS = ROOTS + [CLAUDE, HOME / "Projets", HOME / "Documents", HOME / "Desktop", HOME / "Downloads",
              HOME / "Library/CloudStorage"] + SKILL_ROOTS[2:]
DOC_EXT = {".md", ".pdf", ".pptx", ".docx", ".xlsx", ".key", ".html", ".png", ".jpg", ".jpeg", ".svg", ".mp4", ".mov", ".txt"}
_skill_index = [0, {}]


def skill_index():
    """nom -> chemin du SKILL.md le plus récent, pour les skills installés hors des repos."""
    if time.time() - _skill_index[0] < 600:
        return _skill_index[1]
    idx = {}
    for base in SKILL_ROOTS:
        for dirpath, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "projects", "sessions", "cache")]
            if dirpath.count(os.sep) - str(base).count(os.sep) > 9:
                dirs[:] = []
            if "SKILL.md" in files:
                p = os.path.join(dirpath, "SKILL.md")
                name = os.path.basename(dirpath)
                try:
                    mt = os.path.getmtime(p)
                except OSError:
                    continue
                if name not in idx or mt > idx[name][0]:
                    idx[name] = (mt, p)
    _skill_index[:] = [time.time(), {k: v[1] for k, v in idx.items()}]
    return _skill_index[1]


def locate(kind, name, project):
    """Fichier à ouvrir pour un élément : skill, agent, mémoire, CLAUDE.md, repo."""
    proj = project_dir(project) if project and project in known_projects() else None
    bases = []
    if proj:
        bases = [proj] + [proj / s for s in structure(project)["subs"]]
    # en dernier recours, les skills et agents propres aux autres repos (premier niveau de chaque repo)
    others = [project_dir(p) for p in known_projects()]
    if kind == "skill":
        for b in bases:
            p = b / ".claude/skills" / name / "SKILL.md"
            if p.exists():
                return str(p)
        hit = skill_index().get(name)
        if hit:
            return hit
        for b in others:
            p = b / ".claude/skills" / name / "SKILL.md"
            if p.exists():
                return str(p)
        return None
    if kind == "agent":
        for b in bases + [CLAUDE] + others:
            p = b / ".claude/agents" / (name + ".md") if b != CLAUDE else CLAUDE / "agents" / (name + ".md")
            if p.exists():
                return str(p)
        return None
    if kind == "rules":
        for b in bases:
            for n in ("CLAUDE.md", "AGENTS.md"):
                if (b / n).exists():
                    return str(b / n)
        g = CLAUDE / "CLAUDE.md"
        if not g.exists():
            return None
        # le CLAUDE.md global peut n'être qu'un renvoi (« @~/…/CLAUDE-global.md ») : on ouvre le vrai fichier
        try:
            for line in g.read_text(encoding="utf-8").splitlines():
                if line.startswith("@"):
                    t = Path(os.path.expanduser(line[1:].strip()))
                    if t.exists():
                        return str(t)
        except OSError:
            pass
        return str(g)
    if kind == "shared":
        if name == "Racine des projets":
            return str(ROOT)
        for base in SHARED_BASES():
            try:
                for e in os.scandir(base):
                    if e.is_dir() and nfc(re.sub(r"^\d+\.\s*", "", e.name)) == name:
                        return e.path
            except OSError:
                pass
        return None
    if kind == "memory" and proj:
        d = TRANSCRIPTS / encode_path(proj) / "memory"
        return str(d / "MEMORY.md") if (d / "MEMORY.md").exists() else (str(d) if d.exists() else None)
    if kind == "repo" and proj:
        return str(proj)
    if kind == "block" and proj:
        p = proj / name
        return str(p) if p.exists() else str(proj)
    return None


def encode_path(p):
    return re.sub(r"[^A-Za-z0-9]", "-", str(p))


def open_path(path):
    p = Path(nfc(path)).resolve()
    if not any(p == r.resolve() or r.resolve() in p.parents for r in OPEN_ROOTS):
        return False
    if not p.exists():
        p = p.parent
        if not p.exists():
            return False
    import subprocess, sys
    doc = p.is_dir() or p.suffix.lower() in DOC_EXT
    if sys.platform == "darwin":
        subprocess.Popen(["open", str(p)] if doc else ["open", "-R", str(p)])   # code : montré dans le Finder
    elif os.name == "nt":
        if doc:
            os.startfile(str(p))
        else:
            subprocess.Popen(["explorer", "/select,", str(p)])                  # code : montré dans l'Explorateur
    else:
        subprocess.Popen(["xdg-open", str(p if doc else p.parent)])
    return True


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_body(self, code, ctype, body):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, obj):
        self.send_body(200, "application/json", json.dumps(obj, default=str).encode())

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            self.send_body(200, "text/html; charset=utf-8", (HERE / "index.html").read_bytes())
        elif u.path == "/history":
            self.send_json({"now": time.time(), "projects": projects(), "events": HUB.history,
                            "titles": titles(), "agents": agents_now(), "open": sorted(HUB.registry)})
        elif u.path.startswith("/maquettes/"):
            # maquettes statiques (fichiers du dossier maquettes/ uniquement)
            name = u.path[len("/maquettes/"):] or "index.html"
            f = (HERE / "maquettes" / name).resolve()
            if (HERE / "maquettes").resolve() not in f.parents or not f.is_file():
                return self.send_body(404, "text/plain", b"not found")
            ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                     ".css": "text/css", ".svg": "image/svg+xml"}.get(f.suffix, "application/octet-stream")
            self.send_body(200, ctype, f.read_bytes())
        elif u.path == "/project":
            name = nfc((parse_qs(u.query).get("name") or [""])[0])
            if name not in projects():
                return self.send_body(404, "text/plain", b"unknown project")
            self.send_json(structure(name))
        elif u.path in ("/icon.svg", "/manifest.webmanifest", "/favicon.ico"):
            f = HERE / ("icon.svg" if u.path == "/favicon.ico" else u.path[1:])
            ct = "application/manifest+json" if f.suffix == ".webmanifest" else "image/svg+xml"
            self.send_body(200, ct, f.read_bytes())
        elif u.path.startswith("/logos/"):
            # les vrais logos des outils (fichiers du dossier logos/ uniquement)
            f = HERE / "logos" / u.path[len("/logos/"):]
            ctype = {".svg": "image/svg+xml", ".png": "image/png", ".webp": "image/webp"}.get(f.suffix)
            if f.resolve().parent != (HERE / "logos").resolve() or not ctype or not f.is_file():
                return self.send_body(404, "text/plain", b"not found")
            self.send_body(200, ctype, f.read_bytes())
        elif u.path == "/inventory":
            # tout ce qui est installé : skills de Claude, connecteurs connus, et ce que chaque repo déclare
            names = sorted(n for n in skill_index() if not n.startswith((".", "_")))
            repos = {p: structure(p)["locals"] for p in known_projects()}
            try:   # tes agents (~/.claude/agents)
                mine = sorted(nfc(e.name[:-3]) for e in os.scandir(CLAUDE / "agents") if e.name.endswith(".md"))
            except OSError:
                mine = []
            self.send_json({"skills": names, "mcp": sorted(set(v for v in MCP_NAMES.values())),
                            "agents": ["general-purpose", "Explore", "Plan"] + mine, "repos": repos})
        elif u.path == "/audit/sonde.js":
            self.send_body(200, "text/javascript; charset=utf-8", (HERE / "audit" / "sonde.js").read_bytes())
        elif u.path == "/locate":
            q = parse_qs(u.query)
            g = lambda k: nfc((q.get(k) or [""])[0])
            self.send_json({"path": locate(g("kind"), g("name"), g("project"))})
        elif u.path == "/events":
            self.stream()
        else:
            self.send_body(404, "text/plain", b"not found")

    def do_POST(self):
        # en-tête maison obligatoire : un autre site ne peut pas l'envoyer sans autorisation
        if self.headers.get("X-Dash") != "1":
            return self.send_body(403, "text/plain", b"forbidden")
        u = urlparse(self.path)
        if u.path == "/audit/mesure":
            # la sonde d'audit enregistre sa mesure dans audit/rapports/<dossier>/mesures/<nom>.json
            q = parse_qs(u.query)
            clean = lambda v: re.sub(r"[^A-Za-z0-9_.-]", "-", (q.get(v) or [""])[0])[:60]
            d, nom = clean("dir"), clean("nom")
            if not d or not nom or ".." in d:
                return self.send_body(400, "text/plain", b"dir et nom requis")
            out = HERE / "audit" / "rapports" / d / "mesures"
            out.mkdir(parents=True, exist_ok=True)
            n = int(self.headers.get("Content-Length", "0"))
            (out / (nom + ".json")).write_bytes(self.rfile.read(n))
            return self.send_json({"ok": True, "fichier": str(out / (nom + ".json"))})
        if u.path != "/open":
            return self.send_body(404, "text/plain", b"not found")
        try:
            n = int(self.headers.get("Content-Length", "0"))
            o = json.loads(self.rfile.read(n) or b"{}")
            ok = open_path(o.get("path") or "")
            self.send_json({"ok": ok})
        except Exception as e:
            self.send_body(400, "text/plain", str(e).encode())

    def stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        q = queue.Queue(maxsize=200)
        with HUB.lock:
            HUB.listeners.append(q)
        try:
            self.wfile.write(b"data: " + json.dumps(
                {"type": "agents", "agents": agents_now(), "open": sorted(HUB.registry), "now": time.time()}).encode() + b"\n\n")
            self.wfile.flush()
            while True:
                try:
                    data = q.get(timeout=15)
                    self.wfile.write(b"data: " + data.encode() + b"\n\n")
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            with HUB.lock:
                if q in HUB.listeners:
                    HUB.listeners.remove(q)


def main():
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        print("Le dashboard tourne déjà sur ce port.", flush=True)
        return
    threading.Thread(target=watcher, daemon=True).start()
    srv.daemon_threads = True
    print(f"Carte mère prête : http://localhost:{PORT} ", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
