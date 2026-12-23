"""Zadanie: z vety a príloh poskladá príkaz pre Claude Code. Čistá logika, aby sa dala overiť testom."""
import re
from pathlib import Path
from . import texty
from .jazyk import preklad
from .projekty import domovsky

tr = preklad("zadanie")

def argumenty(text, dom, cesta, subory=(), pozadie=True):
    """vráti (argv, priečinok); text ide ako samostatný argument, nikdy cez shell"""
    t = (text or "").strip()
    if not t: raise ValueError(tr("Zadanie je prázdne."))
    prilohy = [str(s) for s in subory if Path(s).is_absolute()]
    if prilohy: t += tr("\n\nSúbory, ktorých sa to týka:\n") + "\n".join(f"- {s}" for s in prilohy)
    argv = ["claude", "--bg", "--name", texty.skrat(texty.veta(text, 60) or text, 60)] if pozadie else ["claude"]
    if Path(cesta) == Path(dom): cwd = domovsky(dom); argv += ["--add-dir", str(dom)]
    else: cwd = Path(cesta); argv += [x for s in sorted({str(Path(s).parent) for s in prilohy if not _v(s, cesta)}) for x in ("--add-dir", s)]
    return argv + ["--", t], cwd

def _v(s, cesta):
    try: Path(s).relative_to(cesta); return True
    except ValueError: return False

def vysledok(kod, von, chyba):
    """preloží odpoveď claude --bg: ('ok', id) | ('dovera', '') | ('ucet', '') | ('chyba', text)"""
    v = re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", f"{von}\n{chyba}")
    m = re.search(r"backgrounded\s*·\s*([0-9a-f]{6,})", v)
    if m: return "ok", m.group(1)
    if re.search(r"not trusted|trust (this|the) (folder|workspace|files)", v, re.I): return "dovera", ""
    if re.search(r"/login|not logged in|log in|authenticat|api key", v, re.I): return "ucet", ""
    r = [x.strip() for x in v.splitlines() if x.strip()]
    return "chyba", texty.bezpecny(r[-1] if r else tr("Claude Code sa skončil s kódom {}", kod), 200)
