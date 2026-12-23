"""Jazyk YUTO OS. Texty sú v kóde po slovensky, slovník /usr/share/yuto/jazyk/en.json ich prekladá do angličtiny.

Po slovensky hovorí systém tomu, kto si vybral slovenčinu, každému inému po anglicky. Ten istý slovník používa aj lišta (jazyk.js).
"""
import functools
import json
import os
import re
from pathlib import Path

SLOVNIK = Path(__file__).resolve().parents[3] / "share/yuto/jazyk/en.json"

def zisti(p=os.environ):
    """ako gettext: LANGUAGE má prednosť, ak preklady nie sú vypnuté úplne (C)"""
    l = next((p[k] for k in ("LC_ALL", "LC_MESSAGES", "LANG") if p.get(k)), "C")
    if l.split(".")[0] not in ("C", "POSIX"): l = p.get("LANGUAGE") or l
    return "sk" if re.match(r"sk(?![a-z])", p.get("YUTO_JAZYK") or l) else "en"

JAZYK = zisti()

@functools.cache
def slovnik():
    if JAZYK == "sk": return {}
    try: return json.loads(SLOVNIK.read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}

def preklad(cast=""):
    """tr("Upravuje {}", subor) pre jednu časť systému; tá môže mať pre text vlastný preklad, inak platí spoločný"""
    d = {**slovnik().get("", {}), **slovnik().get(cast, {})}
    def tr(text, *a): t = d.get(text, text); return t.format(*a) if a else t
    return tr
_tr = preklad()

def tvar(n, jeden, dva, pat):
    """tvar slova podľa počtu: 1 práca, 2 práce, 5 prác; angličtina má v slovníku len dva, „task|tasks“"""
    f = _tr(f"{jeden}|{dva}|{pat}").split("|"); return f[0] if n == 1 else f[1] if len(f) == 2 or 1 < n < 5 else f[2]

def prijate(text):
    """správa od služby systému. Tá beží pre všetkých naraz, preto hovorí vždy po slovensky a preloží sa až tu, u toho, kto ju číta"""
    d = slovnik().get("spravca", {})
    if not text or text in d: return d.get(text, text)
    for sk, en in d.items():
        m = "{}" in sk and re.fullmatch("(.*)".join(map(re.escape, sk.split("{}"))), text, re.S)
        if m: return en.format(*(d.get(x, x) for x in m.groups()))
    return text
