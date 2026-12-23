"""Denník: čo Claude naozaj urobil, deň po dni. Ostáva len v tomto počítači a vidí ho len jeho majiteľ."""
import collections
import datetime
import json
import os
import re
from pathlib import Path
from . import texty
from .jazyk import preklad

tr = preklad("dennik")

DNI = 180
_TAJNE = [
 (re.compile(r"(?i)(bearer|basic|token)\s+[\w.~+/=-]{8,}"), r"\1 •••"),
 (re.compile(r"\b(sk-[\w-]{8,}|gh[pousr]_\w{16,}|github_pat_\w{16,}|xox[abprs]-[\w-]{8,}|AKIA[0-9A-Z]{12,}|AIza[\w-]{20,}|glpat-[\w-]{12,}|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]*)"), "•••"),
 (re.compile(r"(\w+://[^\s:/@]+):[^\s@/]+@"), r"\1:•••@"),
 (re.compile(r"""(?i)\b([\w-]*(?:password|passwd|passphrase|secret|api[_-]?key|access[_-]?key|token|heslo)[\w-]*)(\s*[=:]\s*|\s+(?=["']))("[^"]*"|'[^']*'|[^\s"'&;|]+)"""), r"\1\2•••"),
]
def zakry(s):
    """heslá a kľúče do denníka nepatria"""
    for v, n in _TAJNE: s = v.sub(n, s)
    return s

_SPRAVCA = re.compile(r"\s*yuto (spravca|postav|obnov|vrat|admin|build|update|rollback)\b")          # tieto príkazy sa pýtajú človeka, 126 = nepovolil

class Dennik:
    def __init__(self, priecinok, projekty): self.k, self.p, self.videne = Path(priecinok), projekty, collections.deque(maxlen=200)
    def zapis(self, teraz, druh, text, detail="", vysledok="ok", projekt="", relacia=""):
        z = {"cas": datetime.datetime.fromtimestamp(teraz).strftime("%H:%M:%S"), "projekt": projekt, "relacia": relacia, "druh": druh, "text": zakry(texty.bezpecny(text, 400)), "detail": zakry(str(detail)[:4000]), "vysledok": vysledok}
        self.k.mkdir(parents=True, exist_ok=True, mode=0o700); os.chmod(self.k, 0o700)
        f = os.open(self.k / f"{datetime.date.fromtimestamp(teraz)}.jsonl", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(f, "w") as o: o.write(json.dumps(z, ensure_ascii=False) + "\n")
    def udalost(self, d, teraz):
        e, n = d.get("hook_event_name"), str(d.get("tool_name") or ""); v = d.get("tool_input") if isinstance(d.get("tool_input"), dict) else {}
        k = {"projekt": self.p.nazov(d["cwd"]) if isinstance(d.get("cwd"), str) else "", "relacia": str(d.get("session_id") or "")}
        if e == "UserPromptSubmit": self.zapis(teraz, "zadanie", texty.skrat(str(d.get("prompt") or ""), 300), **k)
        elif e in ("PostToolUse", "PostToolUseFailure"):
            c, r = d.get("tool_use_id"), d.get("tool_response")
            if c and c in self.videne: return              # k zlyhanému príkazu prídu dve udalosti
            if c: self.videne.append(c)
            ok = "chyba" if e != "PostToolUse" or isinstance(r, str) and r.startswith("Error: ") else "ok"; subor = str(v.get("file_path") or v.get("notebook_path") or "")
            if ok == "chyba" and _SPRAVCA.match(str(v.get("command") or "")) and re.match(r"(Error: )?Exit code 126\b", str(d.get("error") or r or "")): ok = "zamietnute"
            if n == "Bash": self.zapis(teraz, "prikaz", v.get("description") or texty.skrat(str(v.get("command") or ""), 120), v.get("command") or "", ok, **k)
            elif n in ("Edit", "MultiEdit", "NotebookEdit"): self.zapis(teraz, "subor", tr("Upravil {}", Path(subor).name), subor, ok, **k)
            elif n == "Write": self.zapis(teraz, "subor", tr("Zapísal {}", Path(subor).name), subor, ok, **k)
            elif n == "WebFetch": self.zapis(teraz, "web", tr("Otvoril stránku"), v.get("url") or "", ok, **k)
            elif n == "WebSearch": self.zapis(teraz, "web", tr("Hľadal na webe"), v.get("query") or "", ok, **k)
            elif n.startswith("mcp__"): self.zapis(teraz, "nastroj", tr("Použil {}", n.split("__")[1].replace("_", " ")), n.split("__")[-1], ok, **k)
        elif e == "Stop": self.zapis(teraz, "hotovo", texty.veta(str(d.get("last_assistant_message") or "")) or tr("Hotovo"), **k)
        elif e == "StopFailure": self.zapis(teraz, "hotovo", texty.veta(texty.vypadok(d.get("error"), d.get("last_assistant_message")) or tr("Práca sa skončila chybou")).rstrip("."), str(d.get("last_assistant_message") or d.get("error") or ""), "chyba", **k)
        elif e == "Interrupt": self.zapis(teraz, "pauza", tr("Prerušil si Clauda"), **k)
    def dni(self):
        try: return sorted((x.stem for x in self.k.glob("*.jsonl") if re.fullmatch(r"\d{4}-\d\d-\d\d", x.stem)), reverse=True)
        except OSError: return []
    def den(self, den):
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", den): return []
        o = []
        try:
            with open(self.k / f"{den}.jsonl", encoding="utf-8", errors="replace") as f:
                for r in f:
                    try: x = json.loads(r)
                    except ValueError: continue
                    if isinstance(x, dict): o.append(x)
        except OSError: pass
        return o
    def uprac(self, dnes):
        h = str(dnes - datetime.timedelta(days=DNI))
        for d in self.dni():
            if d < h: (self.k / f"{d}.jsonl").unlink(missing_ok=True)
