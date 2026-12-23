"""Terminál: čo znamenajú jeho argumenty a čo sa má ukázať na štítku. Bez GTK, aby sa to dalo overiť testom."""
import os
import re
import shlex
from dataclasses import dataclass, field
from urllib.parse import unquote, urlsplit
from .jazyk import preklad

tr = preklad("rozkaz")

@dataclass
class Rozkaz:
    cwd: str = ""
    argv: list = field(default_factory=list)
    karta: bool = False
    titulok: str = ""
    drz: bool = False

def precitaj(a):
    r, i = Rozkaz(), 0
    while i < len(a):
        x = a[i]; i += 1
        if x in ("-e", "-x", "--"):
            r.argv = list(a[i:])
            if not r.argv: raise ValueError(tr("Za {} chýba príkaz.", x))
            break
        if x in ("--tab", "--hold"): r.karta, r.drz = r.karta or x == "--tab", r.drz or x == "--hold"; continue
        m, je, h = x.partition("=")
        if m not in ("--working-directory", "-w", "--title", "--class"): raise ValueError(tr("Neznáma voľba: {}", x))
        if not je:
            if i >= len(a): raise ValueError(tr("Za {} niečo chýba.", x))
            h = a[i]; i += 1
        if m in ("--working-directory", "-w"): r.cwd = h
        elif m == "--title": r.titulok = h
    return r

def priecinok(c, odkial):
    """cesta alebo adresa file:// → úplná cesta"""
    if c.startswith("file://"): c = unquote(urlsplit(c).path)
    return os.path.normpath(os.path.join(odkial or "/", os.path.expanduser(c))) if c else odkial

def zaciatok(c, odkial, dom, projekt):
    """kde sa terminál otvorí: kto nepovedal kam, začne v projekte, na ktorého ploche práve je"""
    if c or os.path.realpath(odkial or dom) != os.path.realpath(dom): return priecinok(c, odkial or dom)
    p = projekt(); return p if p and os.path.isdir(p) else dom

def skratena(c, dom):
    if c.startswith("/home/") and dom.startswith("/var/home/"): c = "/var" + c
    return "~" if c == dom else "~" + c[len(dom):] if c.startswith(dom.rstrip("/") + "/") else c
def uvodzovky(cesty): return "".join(shlex.quote(c) + " " for c in cesty)
def novy_riadok(klaves, drzi, vpredu):
    """Shift+Enter je v Claude Code nový riadok. Terminál ho programom posiela rovnaký ako Enter, správa by teda odišla.
    Claude dostane to isté, čo mu posielajú terminály po jeho príkaze /terminal-setup."""
    return b"\x1b\r" if klaves in ("Return", "KP_Enter") and set(drzi) == {"shift"} and vpredu == "claude" else b""
def len_obrazok(typy, vpredu):
    """v schránke je obrázok bez textu: do terminálu sa vložiť nedá, Claude si ho však vie vziať sám"""
    t = list(typy or ()); return vpredu == "claude" and any(x.startswith("image/") for x in t) and not any(x.startswith("text/") for x in t)
def pripojena(argv): return argv[2] if len(argv) == 3 and os.path.basename(argv[0]) == "claude" and argv[1] == "attach" else ""
def smie(u):
    """odkaz z výpisu smie otvoriť len web a poštu"""
    return bool(re.fullmatch(r"(https?://[^\s\x00-\x1f]+|mailto:[^\s\x00-\x1f]+@[^\s\x00-\x1f]+)", u or ""))

STAVY = {"pracuje": ("claude", tr("Claude pracuje")), "caka": ("ty", tr("Si na ťahu")), "hotovo": ("hotovo", tr("Hotovo")), "zlyhalo": ("zlyhalo", tr("Nepodarilo sa"))}
def stitok(stav, karta, bg):
    """čo robí Claude v tejto karte: (druh, text) alebo None"""
    for w in stav.get("prace") or []:
        if (karta and w.get("karta") == karta) or (bg and w.get("bg") == bg):
            return ("stoji", tr("Stojí")) if stav.get("pauza") and w.get("stav") in ("pracuje", "caka") else STAVY.get(w.get("stav"))
    return None
