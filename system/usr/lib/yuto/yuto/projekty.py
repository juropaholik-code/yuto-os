"""Projekt je priečinok v ~/Projekty (kto prišiel s anglickými priečinkami, má ~/Projects) a zároveň plocha s kartou v hornej lište."""
import json
import os
from pathlib import Path
from .jazyk import preklad

tr = preklad("projekty"); DOMOV, SYSTEM = tr("Domov"), tr("Systém")
class ZlyNazov(ValueError): pass

def domovsky(dom):
    """kde beží zadanie bez projektu: čistý priečinok, v ktorom sa dôvera potvrdí raz; k domovu dostane prístup navyše"""
    return Path(dom) / ".local/share/yuto/domov"

class Projekty:
    def __init__(self, dom=None, koren=None):
        self.dom = Path(dom or Path.home()); self.koren = Path(koren) if koren else self._koren(); self.subor = self.dom / ".config/yuto/karty.json"
    def _koren(self):
        try:
            for r in (self.dom / ".config/user-dirs.dirs").read_text().splitlines():
                if r.startswith("XDG_PROJECTS_DIR="):
                    c = Path(r.split("=", 1)[1].strip().strip('"').replace("$HOME", str(self.dom)))
                    if c != self.dom: return c
        except OSError: pass
        return self.dom / tr("Projekty")
    def _zobraz(self, priecinok): return SYSTEM if priecinok in ("System", tr("Systém")) else priecinok
    def nazov(self, cwd):
        """v ktorom projekte leží cesta"""
        c = Path(os.path.normpath(cwd or self.dom)); prava = lambda x: Path(os.path.realpath(x))
        for c, dom, koren in ((c, self.dom, self.koren), (prava(c), prava(self.dom), prava(self.koren))):      # /home je odkaz na /var/home, Projekty môžu byť na inom disku
            if c in (dom, domovsky(dom)): return DOMOV
            try: d = c.relative_to(koren).parts
            except ValueError: continue
            if d: return self._zobraz(d[0])
        return c.name or DOMOV
    def cesta(self, nazov):
        if nazov == DOMOV: return self.dom
        n = "System" if self._zobraz(nazov) == SYSTEM else nazov
        if not self._dobry(n): return None
        c = self.koren / n
        return c if c.is_dir() else None
    @staticmethod
    def _dobry(n): return bool(n.strip()) and len(n.encode()) <= 120 and not n.startswith(".") and "/" not in n and n.isprintable()
    def novy(self, nazov):
        n = " ".join(nazov.split(" ")).strip()
        if not self._dobry(n) or n == DOMOV: raise ZlyNazov(tr("Názov projektu nesmie byť prázdny, začínať bodkou ani obsahovať lomku."))
        c = self.koren / ("System" if self._zobraz(n) == SYSTEM else n); c.mkdir(parents=True, exist_ok=True); return c
    def zaloz_system(self, vzor):
        """recept systému ako obyčajný projekt; vznikne raz a čo s ním človek urobí, to platí"""
        znak = self.dom / ".local/state/yuto/projekt-system"; c = self.koren / "System"
        if znak.exists() or not Path(vzor).is_dir(): return False
        novy = not c.exists()
        if novy:
            c.mkdir(parents=True)
            for f in Path(vzor).iterdir(): (c / f.name).write_bytes(f.read_bytes())
        znak.parent.mkdir(parents=True, exist_ok=True); znak.touch(); return novy
    def zalozka(self):
        """Projekty v bočnom paneli Súborov; pridajú sa raz, a kto si ich odstráni, tomu sa nevrátia"""
        znak = self.dom / ".local/state/yuto/zalozka-projekty"; f = self.dom / ".config/gtk-3.0/bookmarks"
        if znak.exists() or not f.is_file(): return False       # zoznam záložiek vzniká až po prvom prihlásení, dovtedy sa čaká
        r, u = f.read_text(errors="surrogateescape").splitlines(), self.koren.as_uri(); nova = not any(x.split(" ")[0].rstrip("/") == u for x in r)
        if nova: f.write_text("".join(x + "\n" for x in [u, *r]), errors="surrogateescape")
        znak.parent.mkdir(parents=True, exist_ok=True); znak.touch(); return nova
    def zoznam(self):
        """Domov a potom projekty od naposledy zmeneného"""
        try: p = [x for x in self.koren.iterdir() if x.is_dir() and not x.name.startswith(".")]
        except OSError: p = []
        def cas(x):
            try: return x.stat().st_mtime
            except OSError: return 0
        return [{"nazov": DOMOV, "cesta": str(self.dom)}] + [{"nazov": self._zobraz(x.name), "cesta": str(x)} for x in sorted(p, key=cas, reverse=True)]
    # ---- otvorené karty
    def karty(self):
        try: k = [self._zobraz(x) for x in json.loads(self.subor.read_text())["karty"] if isinstance(x, str)]
        except (OSError, ValueError, KeyError, TypeError): k = []
        return [DOMOV] + [x for i, x in enumerate(k) if x != DOMOV and x not in k[:i] and self.cesta(x)]
    def _uloz(self, k):
        self.subor.parent.mkdir(parents=True, exist_ok=True); t = self.subor.with_suffix(".tmp"); t.write_text(json.dumps({"karty": k}, ensure_ascii=False)); t.replace(self.subor)
    def otvor(self, nazov):
        k = self.karty()
        if nazov not in k and self.cesta(nazov): self._uloz(k + [nazov])
        return self.karty()
    def zavri(self, nazov):
        if nazov != DOMOV: self._uloz([x for x in self.karty() if x != nazov])
        return self.karty()
