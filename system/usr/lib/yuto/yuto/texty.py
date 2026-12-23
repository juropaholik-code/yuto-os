"""Práca s textom: čo Claude napísal, sa má zmestiť do jedného riadku a nič nesmie klamať."""
import re
import shlex
import unicodedata
from .jazyk import JAZYK, preklad, prijate, tvar

tr = preklad("texty")

_SKRATKY = {"napr", "resp", "tzv", "atď", "apod", "č", "str", "cca", "min", "max", "t.j", "tj", "p", "ing", "mgr", "dr", "vs", "e.g", "i.e", "etc"}
_OTACACIE = set("\u200b\u200c\u200d\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2060\u2066\u2067\u2068\u2069\ufeff\u061c")

def bez_markdownu(s):
    s = re.sub(r"```.*?(```|\Z)", "", s or "", flags=re.S)
    s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"(?m)^\s{0,3}(#{1,6}\s+|>\s?|[-*+]\s+(?:\[[ xX]\]\s+)?)", "", s)
    s = re.sub(r"(\*\*|__|`)(.+?)\1", r"\2", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)([^*\n]+?)\*(?!\w)", r"\1", s)
    return re.sub(r"\n\s*\n+", "\n", s).strip()

def skrat(s, n):
    s = " ".join((s or "").split())
    if len(s) <= n: return s
    r = s[: n - 1].rsplit(" ", 1)[0] if " " in s[: n - 1] else s[: n - 1]
    return r.rstrip(" ,;:.") + "…"

def _vety(s):
    """rozdelí text na vety; bodka po skratke alebo v čísle vetu nekončí"""
    o, z = [], 0
    for m in re.finditer(r"[.!?…]+[\"'“”)]*(?=\s|$)", s):
        pred = re.search(r"([\w.]+)$", s[z:m.start()])
        if m.group(0) == "." and pred and (pred.group(1).lower() in _SKRATKY or (len(pred.group(1)) == 1 and pred.group(1).isalpha())): continue
        o.append(s[z:m.end()].strip()); z = m.end()
    if s[z:].strip(): o.append(s[z:].strip())
    return o

def veta(s, n=160):
    for r in bez_markdownu(s).splitlines():
        v = _vety(r.strip())
        if v: return skrat(v[0], n)
    return ""

def otazka(s, n=220):
    """otázka, na ktorej odpoveď Claude čaká: musí byť na konci správy (za ňou smú byť len možnosti)"""
    s = re.sub(r"```.*?(```|\Z)", "", s or "", flags=re.S)
    r = [x for x in s.strip().splitlines() if x.strip()]
    while r and re.match(r"\s*([-*+]|\d+[.)]|[a-zA-Z][.)])\s+", r[-1]) and not r[-1].rstrip().endswith("?"): r.pop()
    if not r: return ""
    v = _vety(bez_markdownu(r[-1]))
    return skrat(v[-1], n) if v and v[-1].rstrip("\"'“”)* ").endswith("?") else ""

def bezpecny(s, n=400):
    """jeden riadok bez riadiacich a smer otáčajúcich znakov"""
    s = "".join(" " if z in "\r\n\t" else z for z in str(s or "") if z in "\r\n\t" or (z not in _OTACACIE and unicodedata.category(z) not in ("Cc", "Cs", "Co", "Cn")))
    return skrat(s, n)

def viditelne(s):
    """riadiace, neviditeľné a smer otáčajúce znaky nahradí ich zápisom, inak text nezmení"""
    def z(c):
        if c == "\n": return "\\n"
        if c == "\t": return "\\t"
        if c in _OTACACIE or unicodedata.category(c) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"): return f"\\x{ord(c):02x}" if ord(c) < 256 else f"\\u{ord(c):04x}" if ord(c) < 65536 else f"\\U{ord(c):08x}"
        return c
    return "".join(z(c) for c in s)

def povolenie(claude, dovod, prikaz, projekt):
    """údaje pre okno Povolenie; kto, projekt a dôvod majú každý presne jeden riadok, všetko za nimi je príkaz, aj viacriadkový"""
    return {"polkit.message": "$(yuto.kto)\n$(yuto.projekt)\n$(yuto.dovod)\n$(yuto.prikaz)", "yuto.kto": "claude" if claude else "program", "yuto.projekt": bezpecny(projekt, 60), "yuto.dovod": bezpecny(dovod, 400), "yuto.prikaz": prikaz}

def prikaz(argv):
    """presný príkaz na jeden riadok, nikdy skrátený"""
    return viditelne(shlex.join([str(a) for a in argv]))

_CISLA = tr("žiadna jedna dve tri štyri päť šesť sedem osem deväť desať").split()
def pocet(n, jedna, dve, pat):
    """ženský rod: žiadna práca, jedna práca, dve práce, päť prác; angličtina má pri nule množné číslo"""
    c = _CISLA[n] if n < len(_CISLA) else str(n)
    return f"{c} {tvar(1 if JAZYK == 'sk' and not n else n, jedna, dve, pat)}"

def z_dbus(e):
    """text chyby zo zbernice bez technickej predpony"""
    return prijate(re.sub(r"^GDBus\.Error:[\w.]+: ", "", getattr(e, "message", None) or str(e)))

def prerusena(cim=""):
    """práca, ktorej proces zanikol bez slova; rozhovor ostal uložený"""
    return tr({"vypnutie": "Prácu prerušilo vypnutie počítača.", "odhlasenie": "Prácu prerušilo odhlásenie."}.get(cim, "Práca sa nečakane prerušila.")) + " " + tr("Nechaj Clauda pokračovať.")

_SPOJENIE = re.compile(r"connect|ECONN|ENOTFOUND|EAI_AGAIN|UNREACH|ETIMEDOUT|network|tim(?:ed|e) ?out|fetch failed|socket|certificate", re.I)
def vypadok(druh, text):
    """čo povedať, keď sa Claude nedovolal na server; None, keď sa práca skončila inou chybou"""
    t = text if isinstance(text, str) else ""
    if druh == "rate_limit":
        m = re.search(r"resets? (?:at )?(\d{1,2})(?::(\d\d))? ?([ap])m\b", t, re.I)
        if not m: return tr("Limit účtu je vyčerpaný.")
        h, minuty, p = int(m[1]) % 12, m[2] or "00", m[3].upper()
        return tr("Limit účtu je vyčerpaný.") + " " + tr("Obnoví sa o {}.", f"{h + 12 * (p == 'P')}:{minuty}" if JAZYK == "sk" else f"{h or 12}:{minuty} {p}M")
    if druh not in ("server_error", "overloaded", "unknown"): return None
    if _SPOJENIE.search(t): return tr("Spojenie s Claudom vypadlo. Keď bude internet v poriadku, nechaj ho pokračovať.")
    return None if druh == "unknown" else tr("Claude teraz neodpovedá, chyba je na strane servera. Nechaj ho pokračovať o chvíľu.")
