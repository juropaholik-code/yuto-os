"""Čo ukážu Návrat, Denník a Vitaj: čistá práca s údajmi bez okien, aby sa dala overiť testom."""
import datetime
import itertools
import json
import re
import unicodedata
from pathlib import Path
from .jazyk import preklad, tvar
from .verzie import rod

tr = preklad("prehlady")

MESIACE = tr("januára februára marca apríla mája júna júla augusta septembra októbra novembra decembra").split()
TYZDEN = tr("Pondelok Utorok Streda Štvrtok Piatok Sobota Nedeľa").split()

# ---------------------------------------------------------------- čas
def datum(d, dnes): return tr("{}. {}", d.day, MESIACE[d.month - 1]) + ("" if d.year == dnes.year else f" {d.year}")
def nazov_dna(d, dnes):
    r = (dnes - d).days
    return tr("Dnes") if r == 0 else tr("Včera") if r == 1 else TYZDEN[d.weekday()] if 1 < r < 7 else datum(d, dnes)
HODINY = "%H:%M"      # okná to zmenia tomu, kto má v Nastaveniach 12-hodinový čas (okno.vzhlad)
def hodiny(cas):
    """čas z denníka „20:10:18“ tak, ako ho ukazuje lišta"""
    try: return datetime.time.fromisoformat(cas).strftime(HODINY)
    except ValueError: return cas[:5]
def kedy(cas, teraz):
    c, dnes = datetime.datetime.fromtimestamp(cas), datetime.datetime.fromtimestamp(teraz).date()
    return f"{nazov_dna(c.date(), dnes)} {c.strftime(HODINY)}" if 0 <= (dnes - c.date()).days < 2 else datum(c.date(), dnes)

# ---------------------------------------------------------------- po výmene Fedory
ULOHA_PROGRAMY = (tr("Vo Fedore, ktorá tu bola predtým, boli programy, ktoré v YUTO OS chýbajú. Zoznam je v /var/lib/yuto/fedora/programy.txt, za názvom je repozitár, a zapnuté služby sú vedľa v sluzby.txt. "
                  "Roztrieď ich na tie, ktoré tu už majú náhradu, na tie, čo sú na Flathube, a na tie, čo patria do receptu systému. Krátko mi to napíš a počkaj, čo si vyberiem. Zatiaľ nič neinštaluj."))
def spoj(veci): return tr("{} a {}", ", ".join(veci[:-1]), veci[-1]) if len(veci) > 1 else "".join(veci)
def _veta(veci): t = spoj(veci); return t[:1].upper() + t[1:] + ". "      # capitalize() by z Dockera spravil dockera
def z_fedory(s):
    """čo ukázať človeku, ktorému YUTO OS nahradil Fedoru: (úvod, programy, čo ostalo); každý bod je (symbol, nadpis, text)"""
    n, p, zle, u = s["aplikacie"], len(s["programy"]), [x["co"] for x in s["neprenieslo"]], [x["co"] for x in s["udaje"]]
    uvod = tr("Súbory, heslo, siete aj prihlásenia ostali, ako boli.") + (" " + tr("{} aj {} {} z Flathubu.", tvar(n, "Prišla", "Prišli", "Prišlo"), n, tvar(n, "aplikácia", "aplikácie", "aplikácií")) if n else "")
    programy = ("package-x-generic-symbolic", f"{p} {tvar(p, 'program tu ešte nie je', 'programy tu ešte nie sú', 'programov tu ešte nie je')}", tr("Claude ich prejde, navrhne ti, čo pridať, a počká na teba")) if p else None
    return uvod, programy, [*([("dialog-warning-symbolic", tr("Niečo sa neprenieslo"), _veta(zle) + tr("V starej Fedore to ostalo"))] if zle else []),
        ("drive-harddisk-symbolic", tr("Stará Fedora ostala na disku"), (tr("Spustíš ju z ponuky pri štarte.") + " " if s["v_ponuke"] else "") + tr("Keď ju už nebudeš chcieť, povedz Claudovi, nech ju zmaže")),
        *([("folder-symbolic", tr("Ostali v nej aj tieto údaje"), _veta(u) + tr("Keď ich budeš potrebovať, Claude ich prenesie"))] if u else [])]

# ---------------------------------------------------------------- Návrat
def prechod(verzie, n):
    """čo sa zmení pri prechode z bežiacej verzie na verziu n: (zmizne, pribudne), najnovšie prvé; ráta sa len to, z čoho verzie naozaj vznikli"""
    t = next((v["verzia"] for v in verzie if v["teraz"]), None)
    if t is None: return [], []
    a, b, p = rod(verzie, t), rod(verzie, n), {v["verzia"]: v["popis"] for v in verzie}
    return [p[x] for x in a if x not in b], [p[x] for x in b if x not in a]
def vymenuj(veci, n=2):
    z = len(veci) - n
    return ", ".join(veci[:n]) + ("" if z < 1 else " " + (tr("a ešte jedna zmena") if z == 1 else tr("a ešte {} {}", z, tvar(z, "zmena", "zmeny", "zmien"))))
def co_sa_stane(verzie, n):
    """(symbol, nadpis, text) pre pravú stranu okna"""
    zmizne, pribudne = prechod(verzie, n)
    return [*([("user-trash-symbolic", tr("Zmizne"), vymenuj(zmizne))] if zmizne else []), *([("list-add-symbolic", tr("Pribudne"), vymenuj(pribudne))] if pribudne else []),
            ("object-select-symbolic", tr("Ostane"), tr("Tvoje súbory, projekty aj nastavenia aplikácií")), ("view-refresh-symbolic", tr("Dá sa vziať späť"), tr("Dnešná verzia ostane uložená. Keby sa nová nespustila, vyberieš si ju hneď pri zapnutí") if pribudne else tr("Dnešná verzia ostane uložená, vrátiš sa do nej rovnako"))]
def stitok(v): return (tr("Teraz"), "hotovo") if v["teraz"] else (tr("Po reštarte"), "ty") if v["dalsia"] else (tr("Stavia sa"), "claude") if v["stav"] == "stavia" else (tr("Zrušená"), "nic") if v.get("zrusena") else (tr("Nepostavená"), "zlyhalo") if v["stav"] == "zlyhala" else None
def vychodzia(verzie):
    """ktorú verziu ukázať po otvorení: rozostavanú, tú po reštarte, inak bežiacu"""
    for p in (lambda v: v["stav"] == "stavia", lambda v: v["dalsia"], lambda v: v["teraz"], lambda v: True):
        for v in verzie:
            if p(v): return v["verzia"]
    return 0
def chvost(text, n):
    r = re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", text).replace("\r", "").rstrip().split("\n"); return "\n".join(r[-n:])

# ---------------------------------------------------------------- Denník
_KROKY = ("prikaz", "subor", "web", "nastroj", "povolenie", "spravca")
def tahy(zaznamy):
    """záznamy dňa poskladá do ťahov: zadanie, čo Claude cestou urobil a ako to dopadlo"""
    o, podla_relacie, podla_projektu = [], {}, {}
    for x in zaznamy:
        x = {k: x.get(k) if isinstance(x.get(k), str) else "" for k in ("cas", "projekt", "relacia", "druh", "text", "detail", "vysledok")}; d, r, p = x["druh"], x["relacia"], x["projekt"]
        t = podla_relacie.get(r) if r else podla_projektu.get(p)
        if d == "zadanie" or d in (*_KROKY, "hotovo") and not t or d in ("pauza", "system") and not (r and t):
            t = {"cas": x["cas"], "projekt": p, "relacia": r, "zadanie": x["text"] if d == "zadanie" else "", "kroky": [], "koniec": None, "samo": x if d in ("pauza", "system") else None}; o.append(t)
            if not t["samo"]: podla_projektu[p] = t
            if r and not t["samo"]: podla_relacie[r] = t
            if t["samo"]: continue
        if d in _KROKY: t["kroky"].append(x)
        elif d == "pauza" and t["koniec"]: t["kroky"].append(x)            # čo už Claude dopovedal, to pauza neprepíše
        elif d in ("hotovo", "pauza"): t["koniec"] = x
    for t in o: t["sumar"] = sumar(t["kroky"])
    return o
def sumar(kroky):
    n = {d: sum(k["druh"] == d for k in kroky) for d in _KROKY}; n["subor"] = len({k["detail"] for k in kroky if k["druh"] == "subor"}); zle, nie = (sum(k["druh"] == "prikaz" and k["vysledok"] == v for k in kroky) for v in ("chyba", "zamietnute")); o = []
    if n["subor"]: o.append(tr("upravil {} {}", n["subor"], tvar(n["subor"], "súbor", "súbory", "súborov")))
    if n["prikaz"]: o.append(tr("spustil {} {}", n["prikaz"], tvar(n["prikaz"], "príkaz", "príkazy", "príkazov")) + (f", {zle} {tvar(zle, 'sa nepodaril', 'sa nepodarili', 'sa nepodarilo')}" if zle else "") + (", " + tr("{} si nepovolil", nie) if nie else ""))
    if n["web"]: o.append(tr("otvoril {} {}", n["web"], tvar(n["web"], "stránku", "stránky", "stránok")))
    if n["nastroj"]: o.append(tr("použil {} {}", n["nastroj"], tvar(n["nastroj"], "nástroj", "nástroje", "nástrojov")))
    if s := n["spravca"] + n["povolenie"]: o.append(tr("{}× práva správcu", s))
    t = ", ".join(o); return t[:1].upper() + t[1:]
def _bez(s): return "".join(c for c in unicodedata.normalize("NFD", s.casefold()) if not unicodedata.combining(c))
def hladaj(t, text):
    slova = _bez(text).split()
    def sedi(x): h = _bez(" ".join([x["zadanie"], x["projekt"], *(f"{k['text']} {k['detail']}" for k in [*x["kroky"], x["koniec"], x["samo"]] if k)])); return all(s in h for s in slova)
    return [x for x in t if sedi(x)]

# ---------------------------------------------------------------- Vitaj
def adresa(text):
    """stránka, na ktorej Claude Code čaká na potvrdenie; iná než od Anthropicu sa neotvorí"""
    m = re.search(r"https://(?:claude\.ai|claude\.com|platform\.claude\.com|console\.anthropic\.com)/[\w./?=&%+~:#-]+", text); return m.group(0) if m else ""

# ---------------------------------------------------------------- staršie práce
def kde_bezala(dom, relacia):
    """priečinok, v ktorom sa práca viedla, podľa prepisu Claude Code; bez prepisu sa už otvoriť nedá"""
    if not re.fullmatch(r"[\w-]{8,80}", relacia or ""): return ""
    for f in Path(dom, ".claude/projects").glob(f"*/{relacia}.jsonl"):
        try:
            with open(f, encoding="utf-8", errors="replace") as o:
                for r in itertools.islice(o, 60):
                    try: x = json.loads(r)
                    except ValueError: continue
                    if isinstance(x, dict) and isinstance(x.get("cwd"), str) and x["cwd"].startswith("/"): return x["cwd"]
        except OSError: pass
    return ""
