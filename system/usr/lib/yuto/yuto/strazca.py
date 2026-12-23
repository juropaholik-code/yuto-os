"""Rozpozná príkaz, ktorý si pýta práva správcu mimo YUTO OS (sudo, su, pkexec…)."""
import re
import shlex
from .jazyk import preklad
from .projekty import Projekty

tr = preklad("strazca")

SPRAVCA = {"sudo", "su", "pkexec", "doas", "run0"}
_OBAL = {"env", "time", "nohup", "exec", "command", "builtin", "nice", "ionice", "setsid", "stdbuf", "xargs", "timeout", "then", "do", "else", "elif", "if", "while", "until", "!", "{", "eval"}
_SHELL = {"sh", "bash", "zsh", "dash", "ksh", "fish"}
_DELI = re.compile(r"^[;&|()\n<>]+$")
NAVOD = (tr("V YUTO OS sa práva správcu pýtajú inak, aby človek videl dôvod aj presný príkaz. Spusti: yuto spravca --dovod \"jedna veta po slovensky, prečo to treba\" -- príkaz argumenty. Človek dostane okno a potvrdí ho svojím heslom. Programy sa neinštalujú cez dnf install do bežiaceho systému: uprav {}/System/Containerfile a spusti yuto postav.", Projekty().koren))

def _slova(s):
    """rozdelí príkaz na slová a oddeľovače, úvodzovky rešpektuje"""
    l = shlex.shlex(s, posix=True, punctuation_chars=";&|()\n<>"); l.whitespace = " \t\r"; l.whitespace_split = True; l.commenters = ""
    o = []
    try:
        for t in l: o.append(t)
    except ValueError: pass            # nedokončené úvodzovky: stačí, čo sa prečítalo
    return o

def chce_spravcu(prikaz, hlbka=0):
    if not isinstance(prikaz, str) or hlbka > 4: return None
    s = re.sub(r"\$\(|`|<\(|>\(", "\n", prikaz) if hlbka == 0 else prikaz
    zaciatok, obal, shell, c = True, False, False, False
    for t in _slova(s):
        if _DELI.match(t): zaciatok = not set(t) <= {"<", ">"} or zaciatok; obal = shell = c = False; continue
        if c: # bash -c '…'
            n = chce_spravcu(t, hlbka + 1)
            if n: return n
            c = shell = False; continue
        if shell:
            if re.fullmatch(r"-\w*c", t): c = True
            elif not t.startswith("-"): shell = False
            continue
        if not zaciatok: continue
        if re.match(r"^[A-Za-z_]\w*\+?=", t): continue
        m = t.rsplit("/", 1)[-1]
        if m in SPRAVCA: return m
        if m in _OBAL: obal = True; continue
        if obal and (t.startswith("-") or re.fullmatch(r"[\d.]+[smhd]?", t)): continue
        if m in _SHELL: shell = True
        zaciatok = obal = False
    return None
