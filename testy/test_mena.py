"""Meno, ktoré nikto nezaviedol, sa inak ukáže až vtedy, keď sa ten riadok spustí. Pri chybových hláseniach je to neskoro."""
import ast
import builtins
import re
import symtable
import unittest
from pathlib import Path
from pomoc import KOREN

MODULY = KOREN / "system/usr/lib/yuto/yuto"
ROZSIRENIE = KOREN / "system/usr/share/gnome-shell/extensions/yuto@yuto.os"

def python():
    for f in sorted(p for d in ("system", "vzhlad", "nazivo", "testy") for p in (KOREN / d).rglob("*") if p.is_file() and not p.is_symlink() and "hotove" not in p.parts and "__pycache__" not in p.parts):
        if f.suffix == ".py": yield f
        elif not f.suffix:
            with open(f, "rb") as h:
                if b"python" in h.readline(80): yield f

def zavedene(t):
    """mená, ktoré modul má: priradené, importované, funkcie, triedy aj tie, čo mu dá funkcia cez global"""
    m = {s.get_name() for s in t.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
    def dalej(x): return {s.get_name() for s in x.get_symbols() if s.is_declared_global() and s.is_assigned()}.union(*map(dalej, x.get_children()))
    return m | dalej(t)

def bez_povodu(t, modul):
    for s in t.get_symbols():
        n = s.get_name()
        if s.is_referenced() and (t.get_type() == "module" or s.is_global()) and n not in modul and not hasattr(builtins, n) and n != "__file__": yield n, t.get_name(), t.get_lineno()
    for x in t.get_children(): yield from bez_povodu(x, modul)

class Python(unittest.TestCase):
    def test_kazde_meno_ma_povod(self):
        zle = []
        for f in python():
            z = f.read_text(); t = symtable.symtable(z, str(f), "exec")
            if re.search(r"^from \S+ import \*", z, re.M): continue          # testy si pomôcky berú hromadne
            zle += [f"{f.relative_to(KOREN)}: {n} v {kde} (riadok {r})" for n, kde, r in bez_povodu(t, zavedene(t))]
        self.assertEqual(zle, [])
    def test_moduly_maju_to_co_od_nich_ine_chcu(self):
        maju = {f.stem: zavedene(symtable.symtable(f.read_text(), str(f), "exec")) for f in MODULY.glob("*.py")}; zle = []
        for f in python():
            strom = ast.parse(f.read_text()); moje = {}
            for u in ast.walk(strom):
                if isinstance(u, ast.ImportFrom) and (u.level == 1 and not u.module or u.module == "yuto"): moje |= {a.asname or a.name: a.name for a in u.names if a.name in maju}
                elif isinstance(u, ast.ImportFrom) and (m := (u.module or "").removeprefix("yuto.")) in maju and (u.level == 1 or u.module != m): zle += [f"{f.name}: z modulu {m} chce {a.name}" for a in u.names if a.name != "*" and a.name not in maju[m]]
            lokalne = {a.arg for u in ast.walk(strom) if isinstance(u, ast.arguments) for a in [*u.posonlyargs, *u.args, *u.kwonlyargs]} | {u.id for u in ast.walk(strom) if isinstance(u, ast.Name) and isinstance(u.ctx, ast.Store)}
            zle += [f"{f.name}:{u.lineno}: {u.value.id}.{u.attr}" for u in ast.walk(strom) if isinstance(u, ast.Attribute) and isinstance(u.value, ast.Name) and u.value.id in moje and u.value.id not in lokalne and u.attr not in maju[moje[u.value.id]]]
        self.assertEqual(zle, [])

class Rozsirenie(unittest.TestCase):
    """to isté pre prostredie, aspoň pre vlastné pomôcky a knižnice GNOME"""
    def test_kazdy_import_existuje_a_nic_nechyba(self):
        z = {f.name: re.sub(r"/\*.*?\*/|(?<!:)//[^\n]*", "", f.read_text(), flags=re.S) for f in ROZSIRENIE.glob("*.js")}
        von = {n: set(re.findall(r"^export (?:default )?(?:async )?(?:class|function|const|let) (\w+)", t, re.M)) for n, t in z.items()}; zle = []
        kniznice = {m for t in z.values() for m in re.findall(r"^import (?:\* as )?(\w+) from ", t, re.M)}
        for n, t in z.items():
            brane = set()
            for zoznam, odkial in re.findall(r"^import \{([^}]*)\} from '([^']+)'", t, re.M):
                mena = {x.split(" as ")[0].strip() for x in zoznam.split(",") if x.strip()}; brane |= {x.split(" as ")[-1].strip() for x in zoznam.split(",")}
                if odkial.startswith("./"): zle += [f"{n}: {odkial} nemá {x}" for x in sorted(mena - von.get(odkial[2:], set()))]
            brane |= set(re.findall(r"^import (?:\* as )?(\w+) from ", t, re.M)); moje = set(re.findall(r"\b(?:class|function|const|let|var)\s+(\w+)", t)) | {x.strip().split(":")[-1].split("=")[0].strip() for s in re.findall(r"\b(?:const|let)\s+[{\[]([^}\]=]*)[}\]]\s*=", t) for x in s.split(",")}
            telo = re.sub(r"'(?:\\.|[^'\\\n])*'", "''", re.sub(r"^import [^;]*;", "", t, flags=re.M))
            zle += [f"{n}: chýba {k}" for k in sorted(kniznice) if re.search(rf"(?<![\w.$]){k}\.", telo) and k not in brane | moje]
            zle += [f"{n}: chýba {x}" for x in sorted(set().union(*von.values())) if re.search(rf"(?<![\w.$]){x}\(", telo) and x not in brane | moje and not re.search(rf"^\s+(?:async )?{x}\([^)]*\) \{{", telo, re.M)]
        self.assertEqual(zle, [])

if __name__ == "__main__": unittest.main()
