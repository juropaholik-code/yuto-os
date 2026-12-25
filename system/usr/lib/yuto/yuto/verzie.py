"""Verzie systému: recept, jeho zmeny a zoznam toho, kam sa dá vrátiť. Bez D-Bus, aby sa to dalo overiť testom."""
import datetime
import difflib
import io
import json
import re
import shutil
import tarfile
from pathlib import Path
from . import texty

OBRAZ, ZAKLAD = "localhost/yuto-os", "localhost/yuto-os:zaklad"
MAX = 64 << 20
_BEZ = {".git", "CLAUDE.md", ".claude", ".gitignore", "README.md"}
VZOR = "/usr/share/yuto/projekt-system"                      # vedľa neho je ten istý recept po anglicky, končí sa na -en

def vzor_v(jazyk): return VZOR if jazyk == "sk" else VZOR + "-en"

class ZlyRecept(ValueError): pass

# ---------------------------------------------------------------- recept
def zabal(priecinok):
    """priečinok s receptom → tar; bez histórie gitu, poznámok a odkazov von"""
    p, b = Path(priecinok), io.BytesIO()
    with tarfile.open(fileobj=b, mode="w") as t:
        for f in sorted(p.rglob("*")):
            r = f.relative_to(p)
            if r.parts[0] in _BEZ or "__pycache__" in r.parts or f.is_symlink() or not f.is_file(): continue
            i = tarfile.TarInfo(str(r)); d = f.read_bytes(); i.size = len(d); i.mode = 0o755 if f.stat().st_mode & 0o100 else 0o644; t.addfile(i, io.BytesIO(d))
    if b.tell() > MAX: raise ZlyRecept("Recept je priveľký. Veľké súbory do neho nepatria.")
    return b.getvalue()

def rozbal(data, kam):
    """rozbalí recept; vezme len obyčajné súbory a len dovnútra"""
    if len(data) > MAX: raise ZlyRecept("Recept je priveľký.")
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as t:
            m = t.getmembers()
            for i in m:
                if not (i.isreg() or i.isdir()) or i.name.startswith("/") or ".." in Path(i.name).parts or not i.name.isprintable(): raise ZlyRecept(f"Recept obsahuje niečo, čo doň nepatrí: {texty.bezpecny(i.name, 80)}")
            if len(m) > 4000 or sum(i.size for i in m) > MAX: raise ZlyRecept("Recept je priveľký.")
            Path(kam).mkdir(parents=True, exist_ok=True); t.extractall(kam, members=m, filter="data")
    except tarfile.TarError as e: raise ZlyRecept("Recept sa nedá prečítať.") from e

def _subory(p):
    """súbory receptu v projekte Systém, tie isté, ktoré vezme zabal()"""
    o = {}
    for f in sorted(Path(p).rglob("*")) if Path(p).is_dir() else []:
        r = f.relative_to(p)
        if r.parts[0] not in _BEZ and "__pycache__" not in r.parts and f.is_file() and not f.is_symlink(): o[str(r)] = f.read_bytes()
    return o
def vrat_recept(projekt, sklad, n, vzor, zaloha):
    """recept v projekte Systém vráti na verziu n, aby ďalšia zmena nepriniesla späť to, čo človek práve odstránil; rozrobené úpravy odloží a vráti kam"""
    p, stare, nove, ciste = Path(projekt), _subory(projekt), _subory(sklad.zdroj(n)), [{c: t.encode() for c, t in x.items()} for x in _vzory(vzor)]
    if not nove or nove in ciste: nove = stare if stare in ciste else {c: t.encode() for c, t in v_reci(None, _text(stare), vzor).items()}
    if stare == nove: return None
    zname = [_subory(sklad.zdroj(x["verzia"])) for x in sklad.vsetky()] + ciste; kam = None
    if stare and stare not in zname:
        kam = Path(zaloha)
        for c, d in stare.items(): (kam / c).parent.mkdir(parents=True, exist_ok=True); (kam / c).write_bytes(d)
    for c in stare:
        if c not in nove:
            (p / c).unlink()
            for r in Path(c).parents:                    # prázdne priečinky po odstránených súboroch
                if str(r) != "." and not any((p / r).iterdir()): (p / r).rmdir()
    for c, d in nove.items():
        if stare.get(c) != d: (p / c).parent.mkdir(parents=True, exist_ok=True); (p / c).write_bytes(d)
    return kam

def _text(subory):
    o = {}
    for c, d in subory.items():
        try: o[c] = d.decode("utf-8")
        except UnicodeDecodeError: o[c] = None
    return o
def precitaj(priecinok):
    """všetky súbory receptu: cesta → text, pri binárnom None"""
    return _text({str(f.relative_to(priecinok)): f.read_bytes() for f in sorted(Path(priecinok).rglob("*")) if f.is_file() and not f.is_symlink()} if priecinok and Path(priecinok).is_dir() else {})

def povodny(vzor=VZOR):
    """recept, s ktorým sa systém nainštaloval: ten istý, čo človek dostal do projektu Systém"""
    return {c: t for c, t in precitaj(vzor).items() if c.split("/")[0] not in _BEZ} or {"Containerfile": f"FROM {ZAKLAD}\n"}
def _vzory(vzor=VZOR): return [povodny(x) for x in (vzor, f"{vzor}-en") if Path(x).is_dir()] or [povodny(vzor)]
def v_reci(recept, druhy, vzor=VZOR):
    """Recept, ktorý nikto nemenil, je v oboch rečiach ten istý. Vráti ho v tej, v ktorej je aj druhý, inak by boli zmenené všetky poznámky."""
    v = _vzory(vzor); return min(v, key=lambda x: len(zmeny(x, druhy))) if not recept or recept in v else recept

def zmeny(stary, novy, binarny="(binárny súbor)"):
    """úplný zoznam zmenených riadkov; nič sa neskracuje, neviditeľné znaky sa vypíšu"""
    o = []
    for n in sorted(set(stary) | set(novy), key=lambda x: (x != "Containerfile", x)):
        a, b = stary.get(n, ""), novy.get(n, ""); m = "" if n == "Containerfile" else f"[{texty.viditelne(n)}] "
        if a == b and (n in stary) == (n in novy): continue
        if a is None or b is None:
            if n in stary and n not in novy: o.append(f"- {m}{binarny}")
            else: o.append(f"+ {m}{binarny}")
            continue
        for r in difflib.unified_diff(a.split("\n"), b.split("\n"), lineterm="", n=0):
            if r.startswith(("---", "+++", "@@")) or not r[1:].strip(): continue
            o.append(f"{r[0]} {m}{texty.viditelne(r[1:])}")
    return o

def skontroluj(subory):
    """recept musí stáť na YUTO OS, inak by vznikol cudzí systém; vráti dôvod, prečo nie"""
    r = subory.get("Containerfile")
    if not r or not r.strip(): return "V projekte Systém chýba Containerfile."
    f = [x.split() for x in r.splitlines() if re.match(r"\s*FROM\s", x, re.I)]
    if not f: return f"Recept musí začínať riadkom FROM {ZAKLAD}."
    c = [x for x in f[-1][1:] if not x.startswith("--")]
    if not c or c[0] != ZAKLAD: return f"Posledný riadok FROM musí byť FROM {ZAKLAD}, inak by to už nebol YUTO OS."
    return None

def krok(riadok):
    m = re.match(r"STEP (\d+)/(\d+): (.*)", riadok); return (int(m[1]), int(m[2]), m[3].strip()) if m else None

# ---------------------------------------------------------------- stav z bootc a sklad verzií
def beziace(b):
    s = b.get("status") if isinstance(b, dict) else None; s = s if isinstance(s, dict) else {}
    def ref(k):
        x = s.get(k)
        for y in ("image", "image", "image"): x = x.get(y) if isinstance(x, dict) else None
        return x if isinstance(x, str) else ""
    spat = bool(s.get("rollbackQueued")); return {"teraz": ref("booted"), "dalsia": ref("rollback" if spat else "staged"), "predtym": ref("rollback"), "spat": spat}

def cesta_k(obraz, b, obrazy):
    """príkaz, po ktorom sa po reštarte spustí daný obraz; predošlá verzia je na disku celá, stačí ju prehodiť. None: už je to tak"""
    if obraz == b["teraz"]: return ["bootc", "rollback"] if b["spat"] else ["rpm-ostree", "cleanup", "-p"]
    if obraz and obraz == b["predtym"]: return None if b["spat"] else ["bootc", "rollback"]
    if obraz in obrazy: return ["bootc", "switch", "--transport", "containers-storage", obraz]
    raise ValueError("Táto verzia už na disku nie je.")

def rod(verzie, n):
    """z čoho verzia n vznikla: ona sama, tá, na ktorú nadväzuje, a tak ďalej až po prvú inštaláciu"""
    p = {x["verzia"]: x for x in verzie}; o = []
    while n in p and n not in o: o.append(n); n = p[n].get("na", max((k for k, x in p.items() if k < n and x["stav"] == "pripravena"), default=0))
    return o

class Sklad:
    def __init__(self, priecinok="/var/lib/yuto/verzie"): self.k = Path(priecinok)
    def _cisla(self): return sorted(int(x.name) for x in self.k.iterdir() if x.name.isdigit()) if self.k.is_dir() else []
    def dalsia(self): return max(self._cisla(), default=0) + 1
    def daj(self, n):
        try: x = json.loads((self.k / str(n) / "meta.json").read_text())
        except (OSError, ValueError): return None
        return x if isinstance(x, dict) and x.get("verzia") == n else None
    def _uloz(self, x): p = self.k / str(x["verzia"]); p.mkdir(parents=True, exist_ok=True); t = p / "meta.json.tmp"; t.write_text(json.dumps(x, ensure_ascii=False, indent=1)); t.replace(p / "meta.json")
    def uprav(self, n, **k): x = self.daj(n); x.update(k); self._uloz(x)
    def prva(self, obraz, cas, popis="Prvá inštalácia"):
        if not self._cisla(): self._uloz({"verzia": 1, "cas": cas, "popis": popis, "autor": "ty", "zmeny": [], "stav": "pripravena", "obraz": obraz, "na": 0})
    def nova(self, popis, autor, zm, cas, zdroj, na=0, obnov=False):
        n = self.dalsia(); (self.k / str(n)).mkdir(parents=True)
        if zdroj and Path(zdroj).is_dir(): shutil.move(str(zdroj), self.k / str(n) / "zdroj")
        self._uloz({"verzia": n, "cas": cas, "popis": texty.bezpecny(popis, 200) or "Zmena systému", "autor": autor, "zmeny": zm, "stav": "stavia", "obraz": f"{OBRAZ}:v{n}", "na": na, "obnov": obnov}); return n
    def zdroj(self, n): return self.k / str(n) / "zdroj"
    def nadvazuje(self, b):
        """verzia, na ktorú ďalšia zmena nadväzuje: tá po reštarte, inak bežiaca (po návrate to nie je tá naposledy postavená)"""
        h = [x for x in self.vsetky() if x["stav"] == "pripravena"]
        return next((x["verzia"] for o in (b["dalsia"], b["teraz"]) for x in h if o and x["obraz"] == o), h[0]["verzia"] if h else 0)
    def zaklad_zdroj(self, b): n = self.nadvazuje(b); return self.zdroj(n) if n else None
    def zaklad(self, n):
        """čistý YUTO OS, na ktorom sa recept verzie stavia; nový prinesie len aktualizácia a po návrate pred ňu platí zasa pôvodný"""
        v = self.vsetky(); p = {x["verzia"]: x for x in v}; return f"{ZAKLAD}-{next((k for k in rod(v, n) if p[k].get('obnov')), 1)}"
    def vsetky(self): return [x for x in (self.daj(n) for n in reversed(self._cisla())) if x]
    def prehlad(self, b, obrazy):
        o = []
        for x in self.vsetky():
            t, d = x["obraz"] == b["teraz"], x["obraz"] == b["dalsia"]
            o.append({**x, "teraz": t, "dalsia": d and not t, "da_sa": x["stav"] == "pripravena" and not t and not d and (x["obraz"] in obrazy or x["obraz"] == b["predtym"])})
        return o
    def stare(self, b, nechaj=10):
        """verzie, ktorých obraz sa dá zmazať: nie prvá, nie bežiaca, nie susedná a nie z posledných"""
        c = [x["verzia"] for x in self.vsetky() if x["stav"] == "pripravena" and x["verzia"] != 1]
        return sorted(n for n in c[nechaj:] if self.daj(n)["obraz"] not in b.values())
    def na_zmazanie(self, b, obrazy, nechaj=10):
        """obrazy, ktoré už netreba: staré verzie a základy, na ktorých žiadna z ponechaných nestojí"""
        s = self.stare(b, nechaj); treba = {self.zaklad(x["verzia"]) for x in self.vsetky() if x["stav"] == "pripravena" and x["verzia"] not in s}
        return [o for o in (self.daj(n)["obraz"] for n in s) if o in obrazy] + sorted(o for o in obrazy if re.fullmatch(re.escape(ZAKLAD) + r"-\d+", o) and o not in treba)

# ---------------------------------------------------------------- vek systému
PRIPOMEN, ODLOZ = 14, 7        # dni
def zaklad_z(text):
    """deň, z ktorého je Fedora pod systémom, podľa os-release; None, keď sa to nedá zistiť"""
    m = re.search(r"""(?m)^OSTREE_VERSION=['"]?\d+\.(\d{4})(\d\d)(\d\d)\b""", text or "")
    try: return datetime.date(*map(int, m.groups())) if m else None
    except ValueError: return None
def den_zakladu(subor="/usr/lib/os-release"):
    try: return zaklad_z(Path(subor).read_text())
    except OSError: return None
def cas_obnovit(den, verzie, dnes, odlozene=None):
    """Je čas pripomenúť aktualizáciu? Systém sa sám nemení, bez nej by ostal starý aj prehliadač.
    Ráta sa aj aktualizácia, ktorá ešte len čaká na reštart alebo sa z nej človek vrátil."""
    if not den: return False
    posledna = max([den, *(datetime.date.fromtimestamp(x["cas"]) for x in verzie if x.get("obnov") and x["stav"] == "pripravena")])
    return (dnes - posledna).days >= PRIPOMEN and not (odlozene and 0 <= (dnes - odlozene).days < ODLOZ)

BEZ_SIETE = "Nepodarilo sa stiahnuť, čo treba. Skontroluj internet a skús to znova."
BEZ_OVLADACA = "Ovládač NVIDIA pre nové jadro ešte nevyšiel. Skús to o deň neskôr."
_SIET = re.compile(r"(?i)name resolution|no such host|could(?: not|n't) resolve|network is unreachable|no route to host|connection (?:refused|reset|timed out)|(?:i/o|handshake) timeout|curl error \((?:5|6|7|28|35|52|55|56)\)")
def pricina(text):
    """prečo stavba spadla: posledná veta záznamu, ktorá hovorí o chybe; hlásenie podmanu o kroku len ako núdza"""
    r = [re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", x).strip() for x in text[-20000:].splitlines()]; zle = [x for x in r if re.search(r"(?i)\b(error|failed|unable|cannot|no match|not found|no space|denied|chyba)\b", x) and not x.startswith("STEP ") and not x.endswith(":")]
    krok = [x for x in zle if "building at STEP" in x]; ine = [x for x in zle if x not in krok]
    v = re.sub(r"(?i)^error:\s*", "", (ine or krok or [""])[-1]); return BEZ_SIETE if _SIET.search(v) else BEZ_OVLADACA if re.search(r"akmods-nvidia.*manifest unknown", v) else v
