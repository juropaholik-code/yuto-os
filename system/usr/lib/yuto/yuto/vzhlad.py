"""Drží vzhľad pokope: aplikácie GTK, staršie GTK a Claude Code majú rovnaký deň aj noc ako systém."""
import json
from pathlib import Path
from .jazyk import preklad

tr = preklad("vzhlad")

ZDROJ = Path("/usr/share/yuto")
ZNACKA = "/* YUTO OS: "
HLAVICKA = ZNACKA + tr("tento súbor spravuje systém. Keď prvý riadok zmažeš, systém ho prestane prepisovať.") + " */\n"

def _zapis(c, t):
    try:
        if c.read_text() == t: return False
    except (OSError, UnicodeDecodeError): pass
    c.parent.mkdir(parents=True, exist_ok=True); n = c.with_name(c.name + ".yuto-tmp"); n.write_text(t); n.replace(c); return True

AKCENTY = {"blue": "#3584E4", "teal": "#2190A4", "green": "#3A944A", "yellow": "#C88800", "orange": "#ED5B00", "red": "#E62D42", "pink": "#D56199", "slate": "#6F8396"}
def _akcent(a):
    """fialová je z papiera YUTO OS; inú farbu zvýraznenia z Nastavení treba aplikáciám povedať zvlášť"""
    if a not in AKCENTY: return ""
    return "\n/* " + tr("farba zvýraznenia z Nastavení") + f" */\n@define-color accent_bg_color {AKCENTY[a]};\n@define-color accent_fg_color #FFFFFF;\n:root {{ --accent-bg-color: var(--accent-{a}); --accent-fg-color: #FFFFFF; --accent-color: oklab(from var(--accent-bg-color) var(--standalone-color-oklab)); }}\n@media (prefers-color-scheme: dark) {{ :root {{ --accent-bg-color: var(--accent-{a}); --accent-fg-color: #FFFFFF; --accent-color: oklab(from var(--accent-bg-color) var(--standalone-color-oklab)); }} }}\n"

def gtk4(dom, zdroj=ZDROJ, akcent="purple"):
    """~/.config/gtk-4.0/gtk.css prepíše, len kým nesie našu značku; vlastný súbor človeka nechá"""
    c = Path(dom) / ".config/gtk-4.0/gtk.css"
    try:
        if c.exists() and not c.read_text().startswith(ZNACKA): return False
    except (OSError, UnicodeDecodeError): return False
    prvy, dalej, zvysok = (t := (Path(zdroj) / "gtk/gtk4.css").read_text()).partition("\n")
    return _zapis(c, (HLAVICKA + zvysok if dalej and prvy.startswith(ZNACKA) else t) + _akcent(akcent))

def claude(dom, zdroj=ZDROJ, noc=False):
    """téma „Yuto“ pre Claude Code; bežiace relácie si zmenu načítajú samy"""
    c = Path(dom) / ".claude/themes/yuto.json"
    try:
        if c.exists() and json.loads(c.read_text()).get("name") != "Yuto": return False
    except (OSError, ValueError, AttributeError): pass
    return _zapis(c, (Path(zdroj) / f"claude/{'noc' if noc else 'den'}.json").read_text())
