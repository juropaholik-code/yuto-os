"""Príkaz yuto: to isté, čo ponúka plocha, ale z terminálu. Používa ho aj Claude."""
import datetime
import json
import os
import sys
import tempfile
from gi.repository import Gio, GLib
from . import VERZIA, texty, verzie
from .jazyk import JAZYK, preklad, prijate
from .projekty import DOMOV, SYSTEM as PROJEKT_SYSTEM, Projekty

tr = preklad("prikaz")

POMOC = """YUTO OS {v}

  yuto                               čo sa práve deje
  yuto zadaj "text" [--projekt X]    dá Claudovi prácu na pozadí
  yuto pauza | yuto pokracuj         zastaví alebo pustí všetko, čo Claude robí
  yuto dennik [2026-12-22]           čo Claude v daný deň urobil
  yuto novy "Názov"                  nový projekt

Systém:
  yuto spravca --dovod "prečo" -- príkaz…   spustí príkaz s právami správcu, po potvrdení heslom
  yuto postav "čo sa zmenilo"        postaví novú verziu z receptu v projekte System
  yuto verzie                        zoznam verzií systému
  yuto vrat 3                        vráti systém na verziu 3
  yuto obnov                         stiahne čerstvú Fedoru a postaví z nej novú verziu
  yuto fedora [zmaz]                 čo ostalo zo starej Fedory, ktorú YUTO OS nahradil, a ako ju zmazať
""" if JAZYK == "sk" else """YUTO OS {v}

  yuto                               what is going on right now
  yuto task "text" [--project X]     gives Claude a task in the background
  yuto pause | yuto resume           pauses or resumes everything Claude is doing
  yuto journal [2026-12-22]          what Claude did on a given day
  yuto new "Name"                    a new project

System:
  yuto admin --reason "why" -- command…  runs a command as admin once you type your password
  yuto build "what changed"          builds a new version from the System project recipe
  yuto versions                      list of system versions
  yuto rollback 3                    takes the system back to version 3
  yuto update                        downloads a fresh Fedora and builds a version from it
  yuto fedora [delete]               the old Fedora: what is left of it and how to delete it
"""
PRACA = (Gio.BusType.SESSION, "os.yuto.Praca", "/os/yuto/Praca", "os.yuto.Praca")
SYSTEM = (Gio.BusType.SYSTEM, "os.yuto.System", "/os/yuto/System", "os.yuto.System")
class Koniec(Exception):
    def __init__(self, text="", kod=1): super().__init__(text); self.kod = kod

def preloz(e):
    """chyba zo zbernice ako veta pre človeka; 126 = zamietnuté"""
    d = Gio.DBusError.get_remote_error(e) or ""; t = texty.z_dbus(e)
    if d.startswith("os.yuto."): return Koniec(t, 126 if d.endswith(".Nepovolene") else 1)
    return Koniec(tr("Služba YUTO OS neodpovedá: {}", texty.bezpecny(t, 200)))

def volaj(kam, metoda, arg=None, navrat=None, fdy=None, cas=-1):
    zb, meno, cesta, iface = kam
    try:
        b = Gio.bus_get_sync(zb, None); t = GLib.VariantType(navrat) if navrat else None
        r = b.call_with_unix_fd_list_sync(meno, cesta, iface, metoda, arg, t, 0, cas if cas > 0 else GLib.MAXINT, fdy, None)[0] if fdy else b.call_sync(meno, cesta, iface, metoda, arg, t, 0, cas if cas > 0 else GLib.MAXINT, None)
        return r.unpack()
    except GLib.Error as e: raise preloz(e) from e

def stav_json(): return json.loads(volaj((PRACA[0], PRACA[1], PRACA[2], "org.freedesktop.DBus.Properties"), "Get", GLib.Variant("(ss)", (PRACA[3], "Stav")), "(v)", cas=5000)[0])
def zapis(druh, text, detail, vysledok, projekt):
    try: volaj(PRACA, "Zapis", GLib.Variant("(sssss)", (druh, text, detail, vysledok, projekt)), cas=3000)
    except Koniec: pass

def stav(a):
    s = stav_json()
    if "--json" in a: print(json.dumps(s, ensure_ascii=False, indent=1)); return
    print(s["zhrnutie"] or tr("Ticho, nič nečaká."))
    stavy = {"caka": tr("si na ťahu"), "pracuje": tr("pracuje"), "hotovo": tr("hotovo"), "zlyhalo": tr("zlyhalo")}
    for w in s["prace"]: print(f"  {stavy[w['stav']]:<11} {w['projekt']:<14} {w['text'] or w['cinnost'] or w['nazov']}")
    if s.get("stary"): print(tr("Čas na aktualizáciu: Fedora pod systémom je z {}. Novú verziu postaví yuto obnov.", s['stary']))

def zadaj(a):
    p = ""
    a = ["--projekt" if x == "--project" else x for x in a]
    if "--projekt" in a: i = a.index("--projekt"); p = a[i + 1] if i + 1 < len(a) else ""; a = a[:i] + a[i + 2:]
    if not a: raise Koniec(tr('Napíš, čo treba: yuto zadaj "text"'), 2)
    v, x = volaj(PRACA, "Zadaj", GLib.Variant("(ssas)", (" ".join(a), p or Projekty().nazov(os.getcwd()) if p or Projekty().cesta(Projekty().nazov(os.getcwd())) else DOMOV, [])), "(ss)")
    if v == "chyba": raise Koniec(x)
    print({"ok": tr("Zadané. Ozve sa, keď skončí alebo ťa bude potrebovať."), "dovera": tr("V okne terminálu ešte potvrď, že tomuto priečinku dôveruješ."), "ucet": tr("Najprv sa prihlás do Claude Code.")}[v])

def spravca(a):
    d = ""
    m, je, h = (a[0] if a else "").partition("=")
    if m in ("--dovod", "--reason") and (je or len(a) > 1): d, a = (h, a[1:]) if je else (a[1], a[2:])
    if a[:1] == ["--"]: a = a[1:]
    if not d.strip() or not a: raise Koniec(tr('Použi: yuto spravca --dovod "jedna veta, prečo to treba" -- príkaz argumenty'), 2)
    l = Gio.UnixFDList.new(); sys.stdout.flush(); i = [l.append(1), l.append(2)]; projekt = Projekty().nazov(os.getcwd())
    try: k = volaj(SYSTEM, "Spusti", GLib.Variant("(assssah)", (a, os.getcwd(), d, projekt, i)), "(i)", l)[0]
    except Koniec as e: zapis("spravca", d, texty.prikaz(a), "zamietnute" if e.kod == 126 else "chyba", projekt); raise
    zapis("spravca", d, texty.prikaz(a), "ok" if k == 0 else "chyba", projekt); raise Koniec("", k)

def _sleduj(n, zaciatok):
    """vypisuje priebeh stavby, kým sa neskončí"""
    b = Gio.bus_get_sync(Gio.BusType.SYSTEM, None); loop = GLib.MainLoop(); v = {}
    def signal(_b, _s, _c, _i, _m, p):
        c, st, podiel, text = p.unpack()
        if v.get("cislo") not in (None, c): return
        print(f"[{round(podiel * 100):>3} %] {prijate(text)}", flush=True)
        if st in ("hotovo", "zlyhalo", "zrusene"): v["stav"] = st; loop.quit()
    s = b.signal_subscribe(None, "os.yuto.System", "Postup", "/os/yuto/System", None, 0, signal); v["cislo"] = n = zaciatok(); print(tr("Stavia sa verzia {}. Bežiaci systém sa nemení.", n)); loop.run(); b.signal_unsubscribe(s)
    if v["stav"] == "zrusene": raise Koniec(tr("Stavbu zrušil človek. Systém ostal, ako bol; sám ju znova nespúšťaj."))
    if v["stav"] == "zlyhalo":
        print(tr("\nPosledné riadky záznamu:"), file=sys.stderr)
        try: print("".join(open(f"/var/lib/yuto/verzie/{n}/postav.log", encoding="utf-8", errors="replace").readlines()[-40:]), file=sys.stderr)
        except OSError: pass
        raise Koniec(tr("Verzia {} sa nepostavila. Systém ostal, ako bol.", n), 3)
    print(tr("Verzia {} je pripravená a spustí sa po reštarte.", n))

def postav(a):
    p = Projekty().koren / "System"
    if not (p / "Containerfile").is_file(): raise Koniec(tr("Chýba {}/Containerfile.", p))
    f = tempfile.TemporaryFile(); f.write(verzie.zabal(p)); f.flush(); l = Gio.UnixFDList.new(); i = l.append(f.fileno()); popis = " ".join(a) or tr("Zmena systému")
    try: _sleduj(None, lambda: volaj(SYSTEM, "Postav", GLib.Variant("(sh)", (popis, i)), "(u)", l)[0])
    except Koniec as e:                     # koniec stavby si do denníka zapíše služba relácie sama
        if e.kod == 126: zapis("system", tr("Nová verzia: {}", popis), "", "zamietnute", PROJEKT_SYSTEM)
        raise

def _den(d): return tr("{}. {}. {}", d.day, d.month, d.year)
def obnov(_a): _sleduj(None, lambda: volaj(SYSTEM, "Obnov", None, "(u)")[0])
def zoznam(a):
    d = json.loads(volaj(SYSTEM, "Verzie", None, "(s)")[0])
    if "--json" in a: print(json.dumps(d, ensure_ascii=False, indent=1)); return
    for x in d["verzie"]:
        cas = datetime.datetime.fromtimestamp(x["cas"]).strftime(tr("%d. %m. %Y %H:%M")); stav = tr("← teraz") if x["teraz"] else tr("← po reštarte") if x["dalsia"] else tr("(nepostavila sa)") if x["stav"] == "zlyhala" else tr("(stavia sa)") if x["stav"] == "stavia" else ""
        print(f"{x['verzia']:>3}  {cas}  {prijate(x['popis'])}{'  ' * bool(stav)}{stav}")
    if d := verzie.den_zakladu(): print(tr("Fedora pod systémom je z {}.", _den(d)))
def vrat(a):
    if not a or not a[0].isdigit(): raise Koniec(tr("Použi: yuto vrat 3 (čísla ukáže yuto verzie)"), 2)
    volaj(SYSTEM, "Vrat", GLib.Variant("(u)", (int(a[0]),))); print(tr("Po reštarte sa spustí verzia {}. Tvoje súbory ostanú, ako sú.", a[0]))
def dennik(a):
    from .dennik import Dennik
    d = Dennik(os.path.join(GLib.get_user_data_dir(), "yuto/dennik"), Projekty()); den = a[0] if a else str(datetime.date.today()); z = d.den(den)
    if not z: print(tr("{}: žiadny záznam.", den))
    vysledky = {"chyba": "  " + tr("(chyba)"), "zamietnute": "  " + tr("(zamietnuté)")}
    for x in z: print(f"{x.get('cas', '')}  {x.get('projekt', ''):<12} {x.get('text', '')}{vysledky.get(x.get('vysledok'), '')}")
def novy(a):
    e = volaj(PRACA, "NovyProjekt", GLib.Variant("(s)", (" ".join(a),)), "(s)")[0]
    if e: raise Koniec(e)
    print(Projekty().koren / " ".join(a))

def fedora(a):
    from . import fedora as f, prehlady
    s = f.stav()
    if not s: raise Koniec(tr("V tomto počítači nie je odložená žiadna Fedora."))
    if a[:1] in (["zmaz"], ["delete"]):
        if os.geteuid() == 0:
            try: f.zmaz(); return
            except (f.Chyba, OSError) as e: raise Koniec(tr("Starú Fedoru sa nepodarilo zmazať: {}", e)) from e
        u = [x["co"] for x in s["udaje"]]; return spravca(["--dovod", tr("Natrvalo zmazať starú Fedoru, vrátiť sa k nej už nepôjde.") + (" " + tr("Zmizne aj to, čo ostalo len v nej: {}.", prehlady.spoj(u)) if u else ""), "--", *tr("yuto fedora zmaz").split()])
    if a: raise Koniec(tr("Použi: yuto fedora alebo yuto fedora zmaz"), 2)
    print(tr("{} je odložená na tom istom disku od {}. Jej súbory sú v {}, len na čítanie.", s["vydanie"], _den(datetime.date.fromisoformat(s["kedy"])), f.KDE) + "\n")
    print(tr("Prenieslo sa: súbory, účet, siete, nastavenia a aplikácie z Flathubu ({})", s["aplikacie"]) if s["aplikacie"] else tr("Prenieslo sa: súbory, účet, siete, nastavenia"))
    for x in s["neprenieslo"]: print(tr("Nepodarilo sa preniesť: {} ({})", x['co'], x['preco']))
    if s["programy"]: print(tr("Programy, ktoré tu ešte nie sú ({}): /{}/programy.txt", len(s['programy']), f.ZOZNAMY))
    if s["sluzby"]: print(tr("Služby, ktoré v nej bežali: {}", ', '.join(x.removesuffix('.service') for x in s['sluzby'])))
    for x in s["udaje"]: print(tr("Ostalo len v nej: {} ({}): {}", x["co"], x["kolko"], f"{f.KDE}{x['kde']}"))
    print("\n" + tr("Späť k nej: reštartuj počítač, v ponuke pri štarte vyber Fedoru a v termináli napíš sudo naspat-na-fedoru" if s["v_ponuke"] else "Späť k nej: spusti počítač z USB kľúča YUTO OS a v termináli napíš sudo naspat-na-fedoru") + "\n" + tr("Zmazať ju: yuto fedora zmaz"))

PRIKAZY = {"stav": stav, "zadaj": zadaj, "pauza": lambda a: volaj(PRACA, "Pozastav"), "pokracuj": lambda a: volaj(PRACA, "Pokracuj"), "spravca": spravca, "postav": postav, "verzie": zoznam, "vrat": vrat, "obnov": obnov, "dennik": dennik, "novy": novy, "fedora": fedora}
# anglické mená platia v každom jazyku, slovenské tiež
ANGLICKY = {"status": "stav", "task": "zadaj", "pause": "pauza", "resume": "pokracuj", "admin": "spravca", "build": "postav", "versions": "verzie", "rollback": "vrat", "update": "obnov", "journal": "dennik", "new": "novy", "help": "pomoc", "version": "verzia"}
def main(argv):
    argv = [ANGLICKY.get(argv[0], argv[0]), *argv[1:]] if argv else []
    if argv[:1] and argv[0] in ("-h", "--help", "pomoc"): print(POMOC.format(v=VERZIA)); return 0
    if argv[:1] in (["--version"], ["verzia"]): print(f"YUTO OS {VERZIA}"); return 0
    f = PRIKAZY.get(argv[0] if argv else "stav")
    if not f: print(f"{tr('Neznámy príkaz: {}', argv[0])}\n\n{POMOC.format(v=VERZIA)}", file=sys.stderr); return 2
    try: f(argv[1:]); return 0
    except Koniec as e:
        if str(e): print(str(e), file=sys.stderr)
        return e.kod
    except (verzie.ZlyRecept, OSError) as e: print(prijate(str(e)), file=sys.stderr); return 1
    except KeyboardInterrupt: return 130
