"""Pozbiera všetky texty, ktoré YUTO OS ukazuje človeku, z Pythonu aj z lišty, aby sa dalo overiť, že slovník je úplný."""
import ast
import re
from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent
PY = KOREN / "system/usr/lib/yuto/yuto"
JS = KOREN / "system/usr/share/gnome-shell/extensions/yuto@yuto.os"
NAZIVO = KOREN / "nazivo/usr/lib/yuto/yuto/nazivo.py"
SLUZBA = ("spravca.py", "verzie.py")                 # hovoria vždy po slovensky, prekladá ten, kto ich číta
BEZ_DIAKRITIKY = {"Pripravuje na spustenie"}         # jediný text služby, ktorý sa nedá spoznať podľa mäkčeňa či dĺžňa
SK = re.compile("[áäčďéíľĺňóôŕšťúýžÁČĎÉÍĽĹŇÓŠŤÚÝŽ]")

class Neznamy(AssertionError): pass

def _hodnoty(n, kde):
    """čo všetko môže byť prvým argumentom tr(…): text, voľba z dvoch, hodnota zo slovníka"""
    if isinstance(n, ast.Constant) and isinstance(n.value, str): return [n.value]
    if isinstance(n, ast.IfExp): return _hodnoty(n.body, kde) + _hodnoty(n.orelse, kde)
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and isinstance(n.func.value, ast.Dict): return [x for v in [*n.func.value.values, *n.args[1:]] for x in _hodnoty(v, kde)]
    raise Neznamy(f"{kde}:{n.lineno}: tr() dostáva niečo, čo sa nedá nájsť v slovníku: {ast.unparse(n)}")

def z_pythonu(subor):
    """{(časť, text)}; tvary podľa počtu patria do spoločnej časti"""
    t, k = ast.parse(Path(subor).read_text(encoding="utf-8")), Path(subor).name; o = set(); casti = {}
    volanie = lambda n, m: isinstance(n, ast.Call) and (n.func.id if isinstance(n.func, ast.Name) else n.func.attr if isinstance(n.func, ast.Attribute) else "") in m
    for n in ast.walk(t):
        if isinstance(n, ast.Assign) and volanie(n.value, ("preklad",)): casti[n.targets[0].id] = n.value.args[0].value if n.value.args else ""
    for n in ast.walk(t):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in casti: o |= {(casti[n.func.id], x) for x in _hodnoty(n.args[0], k)}
        elif volanie(n, ("pocet", "tvar")) and len(n.args) == 4 and k != "jazyk.py" and all(isinstance(a, ast.Constant) for a in n.args[1:]): o.add(("", "|".join(a.value for a in n.args[1:])))
        elif volanie(n, ("pocet", "tvar")) and k not in ("jazyk.py", "texty.py"): raise Neznamy(f"{k}:{n.lineno}: {ast.unparse(n)}")
    return {(c, x) for c, x in o if x.strip("| ")}

def zo_sluzby():
    """vety, ktoré posiela služba správcu; premenné časti sú {}"""
    o = set()
    for s in SLUZBA:
        t = ast.parse((PY / s).read_text(encoding="utf-8")); nie = set()
        for n in ast.walk(t):
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr): nie.add(id(n.body[0].value))
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("tr", "print"): nie |= {id(x) for x in ast.walk(n)}
            if isinstance(n, ast.JoinedStr): nie |= {id(x) for x in n.values}
        for n in ast.walk(t):
            if id(n) in nie: continue
            if isinstance(n, ast.JoinedStr): x = "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values)
            elif isinstance(n, ast.Constant) and isinstance(n.value, str): x = n.value
            else: continue
            if SK.search(x) or x.startswith("yuto ") or x in BEZ_DIAKRITIKY: o.add(x)
    return o

_RET = r"'((?:\\.|[^'\\])*)'"
def z_lišty(subor):
    s = re.sub(r"(?m)^\s*(//|/?\*).*$", "", Path(subor).read_text(encoding="utf-8")); cast = re.search(r"const tr = preklad\('(\w*)'\)", s); o = set(); ciste = lambda x: re.sub(r"\\(.)", r"\1", x)
    if Path(subor).name == "jazyk.js": return o
    for m in re.finditer(r"\btr\(\s*(.)", s):
        r = re.compile(_RET).match(s, m.start(1))
        if not r: raise Neznamy(f"{Path(subor).name}: tr({s[m.start(1):m.start(1) + 40]}")
        o.add((cast[1], ciste(r[1])))
    for m in re.finditer(r"preklad\('(\w*)'\)\(" + _RET + r"\)", s): o.add((m[1], ciste(m[2])))
    for m in re.finditer(r"\b(?:tvar|pocet)\((?:[^(),']|\([^()]*\))+,\s*" + r",\s*".join([_RET] * 3) + r"\)", s): o.add(("", "|".join(m.groups())))
    return o

def vsetky():
    o = set()
    for f in [*sorted(PY.glob("*.py")), NAZIVO]:
        if f.name not in ("fedora.py", "jazyk.py"): o |= z_pythonu(f)
    for f in sorted(JS.glob("*.js")): o |= z_lišty(f)
    return o | {("spravca", x) for x in zo_sluzby()}
