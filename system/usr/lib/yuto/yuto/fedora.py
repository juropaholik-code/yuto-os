#!/usr/bin/python3 -I
"""Výmena Fedory za YUTO OS.

Starý systém sa nemaže. Inštalátor ho tesne pred prvou zmenou na disku odloží vedľa nového (odloz), po inštalácii z neho prenesie účet,
siete, aplikácie z Flathubu a nastavenia (prenes) a nechá ho v ponuke pri štarte. Súbory v domovskom priečinku sa nehýbu a rozdelenie
disku sa nemení. Cesta späť je jedna (vrat): použije ju živé médium, keď sa výmena preruší, aj Fedora sama, keď sa k nej človek vráti.

Súbor si vystačí bez zvyšku YUTO OS, lebo jeho kópia ostáva v odloženej Fedore ako príkaz naspat-na-fedoru (anglicky back-to-fedora).
Preto má obe reči priamo v sebe a slovník systému nepotrebuje.
"""
import collections
import contextlib
import copy
import fcntl
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import traceback
from pathlib import Path

NAZOV, KDE = "fedora-pred-yuto", "/var/stara-fedora"      # časť disku s odloženou Fedorou a kde ju v YUTO OS vidno
ZAPIS = "etc/yuto-navrat.json"                            # v odloženej Fedore: kam čo patrí, keby sa vracala
PRIKAZ, ALIAS = "usr/local/bin/naspat-na-fedoru", "usr/local/bin/back-to-fedora"      # tamže príkaz na návrat, v oboch rečiach
ZOZNAMY = "var/lib/yuto/fedora"                           # v YUTO OS: čo sa prenieslo a čo nie
UPRAVENE = ("etc/fstab", "etc/dconf/profile/user")        # tieto dva súbory sa v odloženej Fedore menia, pôvodné ostanú vedľa
ODLOZENA = Path("/run/yuto-odlozena.json")                # odkaz z jednej polovice inštalácie do druhej
ZAMOK = Path("/run/anaconda/liveinst.lock")               # drží ho inštalátor, kým beží
TREBA = 30 << 30
Clovek = collections.namedtuple("Clovek", "meno uid gid popis dom shell priecinok")
class Chyba(Exception): """veta, ktorú uvidí človek"""

# ---------------------------------------------------------------- drobnosti
def vrav(sk, en, p=os.environ):
    """veta v reči človeka; rozhoduje rovnako ako jazyk.zisti, ktorý v odloženej Fedore nie je"""
    l = next((p[k] for k in ("LC_ALL", "LC_MESSAGES", "LANG") if p.get(k)), "C")
    if l.split(".")[0] not in ("C", "POSIX"): l = p.get("LANGUAGE") or l
    return sk if re.match(r"sk(?![a-z])", p.get("YUTO_JAZYK") or l) else en
def rec_systemu(n): return (re.search(r'^LANG="?([\w@]+)', precitaj(n / "etc/locale.conf"), re.M) or ("", "sk_SK"))[1]
def beh(*a, **k):
    """spustí príkaz a vráti, čo vypísal; keď zlyhá, chyba je jeho posledná veta"""
    r = subprocess.run([str(x) for x in a], stdin=subprocess.DEVNULL, capture_output=True, text=True, **k)
    if r.returncode: raise Chyba(f"{Path(str(a[0])).name}: {(r.stderr.strip() or vrav(f'skončil s kódom {r.returncode}', f'exited with code {r.returncode}')).splitlines()[-1]}")
    return r.stdout

@contextlib.contextmanager
def pripojene(zdroj, volby="ro"):
    d = tempfile.mkdtemp(prefix="yuto-", dir="/run")
    try:
        beh("mount", "-o", volby, zdroj, d)
        try: yield Path(d)
        finally:
            for pokus in range(6):                        # disk si môže na okamih držať niekto, kto si ho len prezerá
                try: beh("umount", d); break
                except Chyba:
                    if pokus == 5: raise
                    time.sleep(1)
    finally: os.rmdir(d)

def precitaj(p): return p.read_text(encoding="utf-8", errors="surrogateescape") if p.is_file() else ""
def prepis(p, text):
    """mení obsah na mieste, aby súboru ostali práva aj značka SELinux"""
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "r+" if p.exists() else "x", encoding="utf-8", errors="surrogateescape") as f: f.write(text); f.truncate()
def riadky(p): return [x.split(":") for x in precitaj(p).splitlines() if x.count(":") > 1]
def fstab(text): return {x[1]: (x[0], x[2], x[3]) for x in (r.split() for r in text.splitlines()) if len(x) > 3 and not x[0].startswith("#")}
def podzvazok(volby): m = re.search(r"(?:^|,)subvol=/?([^,]+)", volby); return m[1] if m else ""
def zapis(o):
    try: return json.loads(precitaj(o / ZAPIS) or "{}")
    except ValueError: return {}
def zmaz_priecinok(p): shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
def nova_cast(p): beh("btrfs", "subvolume", "create", p)
def zmaz_cast(p): beh("btrfs", "subvolume", "delete", "-R", "-c", p)
def oddiel(zdroj):
    """čo treba o oddiele vedieť, aby sa dal neskôr nájsť a obnoviť; číslo PARTUUID prežije aj naformátovanie"""
    x = json.loads(beh("lsblk", "-dnJo", "PARTUUID,UUID,LABEL,FSTYPE", beh("findfs", zdroj).strip()))["blockdevices"][0]
    return {"cast": x["partuuid"], "uuid": x["uuid"], "meno": x["label"] or "", "typ": x["fstype"]}
def naformatuj(x):
    beh("mkfs.ext4", "-q", "-F", "-U", x["uuid"], *(["-L", x["meno"]] if x["meno"] else []), beh("findfs", f"PARTUUID={x['cast']}").strip()); beh("udevadm", "settle")

def kopia(zdroj, ciel, bez=(), verne=True):
    """skopíruje obsah priečinka a presvedčí sa, že na druhej strane je všetko a rovnaké; na FAT sa práva a značky zapísať nedajú"""
    ciel.mkdir(parents=True, exist_ok=True); co = [x for x in zdroj.iterdir() if x.name not in (*bez, "lost+found")]
    if co: beh("cp", "-a" if verne else "-r", "--reflink=auto", "-t", ciel, *co)
    if verne: shutil.copystat(zdroj, ciel)
    for x in co:
        for f in [x] if x.is_symlink() or not x.is_dir() else [Path(k) / m for k, _p, subory in os.walk(x) for m in subory]:
            c = ciel / f.relative_to(zdroj)
            if not (c.is_symlink() and os.readlink(f) == os.readlink(c) if f.is_symlink() else filecmp.cmp(f, c, shallow=False)): raise Chyba(vrav(f"Kópia súboru {f.name} nesedí.", f"The copy of {f.name} does not match."))

def ludia(o, vrch):
    """ľudské účty Fedory, ktorých domovský priečinok na disku naozaj je"""
    h = podzvazok(fstab(precitaj(o / "etc/fstab.pred-yuto") or precitaj(o / "etc/fstab")).get("/home", ("", "", ""))[2]); von = []
    for x in riadky(o / "etc/passwd") if h else []:
        if len(x) == 7 and x[2].isdigit() and 1000 <= int(x[2]) < 60000 and x[5].startswith("/home/") and (d := Path(vrch) / h / x[5][6:]).is_dir(): von.append(Clovek(x[0], int(x[2]), int(x[3]), x[4], x[5], x[6], d))
    return von

def ako(kto, f, *a):
    """spustí f s právami majiteľa domova; správca do cudzieho priečinka nezapisuje, mohol by v ňom byť odkaz inam"""
    sys.stdout.flush(); sys.stderr.flush(); p = os.fork()
    if not p:
        k = 1
        try:
            os.setgroups([]); os.setgid(kto.gid); os.setuid(kto.uid); os.environ.clear(); os.environ.update(PATH="/usr/bin:/usr/sbin", HOME=str(kto.priecinok), LC_ALL="C.UTF-8"); f(*a); k = 0
        except BaseException: traceback.print_exc()      # noqa: BLE001  toto je samostatný proces, rodič sa dozvie len výsledok
        finally: sys.stdout.flush(); sys.stderr.flush(); os._exit(k)
    if os.waitstatus_to_exitcode(os.waitpid(p, 0)[1]): raise Chyba(vrav(f"nastavenia v domovskom priečinku {kto.meno}", f"settings in the home folder of {kto.meno}"))

# ---------------------------------------------------------------- 1. čo si vypýta úprava inštalátora
def setrne(p):
    """Voľbu „nahradiť a nechať domov“ robí inštalátor tak, že zmaže aj oddiel, cez ktorý štartuje Windows. Tu sa žiadny oddiel nemaže:
    štartovací ostane so všetkým, čo na ňom je, a /boot sa len naformátuje."""
    if "/home" not in p.reused_mount_points: return p
    p, z = copy.deepcopy(p), list(p.removed_mount_points); p.removed_mount_points = [x for x in z if x not in ("bootloader", "/boot")]
    if "bootloader" in z: p.reused_mount_points = [*p.reused_mount_points, "/boot/efi"]
    if "/boot" in z: p.reformatted_mount_points = [*p.reformatted_mount_points, "/boot"]
    return p

def koren_systemu(k):
    """Kde na pripojenom disku leží /etc/fstab. Inštalátor ho hľadal v celom strome, takže prešiel celý domov a za systém pokladal aj vrstvu
    kontajnera v ňom. Odložená Fedora sa nepočíta, tá má výmenu za sebou."""
    return next((str(x) for x in (Path(k), *Path(k).glob("ostree/deploy/*/deploy/*")) if (x / "etc/fstab").is_file() and not (x / ZAPIS).exists()), None)

def pred_zmenou(storage):
    """Volá sa tesne pred prvou zmenou na disku. Keď chce inštalátor zmazať koreň Fedory z disku, na ktorom inak všetko ostáva, najprv sa odloží."""
    ODLOZENA.unlink(missing_ok=True)                      # zvyšok po pokuse, ktorý sa nedokončil
    prec = {a.device.id: a.device for a in storage.devicetree.actions.find(action_type="destroy", object_type="device")}; zvazky = {}
    for d in prec.values():
        if d.type == "btrfs subvolume" and d.volume.id not in prec: zvazky.setdefault(d.volume.id, (d.volume, []))[1].append(d.name)
    for zvazok, casti in zvazky.values():
        zvazok.setup()
        with pripojene(f"UUID={zvazok.uuid}", "subvolid=5") as v: nazov = odloz(v, casti)
        if nazov: ODLOZENA.write_text(json.dumps({"nazov": nazov, "uuid": zvazok.uuid}))
    if zvazky: storage.devicetree.teardown_all()

# ---------------------------------------------------------------- 2. odloženie a cesta späť
def odloz(vrch, casti, pripoj=pripojene, nova=nova_cast, zmaz=zmaz_cast, oddiel=oddiel, treba=TREBA):
    """vrch = pripojený vrchol btrfs, casti = čo z neho chce inštalátor zmazať. Koreň Fedory sa premenuje a na jeho mieste ostane prázdny,
    aby bolo čo zmazať. Vráti meno odloženej časti, alebo None, keď tam Fedora nie je. Pri chybe je všetko, ako bolo.

    Poradie: kým sa koreň nepremenuje, Fedora sa dá normálne spustiť; odvtedy sa dá vrátiť podľa zápisu v nej, aj keby vypadol prúd."""
    vrch = Path(vrch); koren = next((c for c in sorted(casti, key=len) if (vrch / c / "etc/fstab").is_file()), None)
    if not koren:
        if any(not re.search(r"^ID=yuto$", precitaj(x), re.M) for c in casti for x in (vrch / c).glob("ostree/deploy/*/deploy/*/usr/lib/os-release")): raise Chyba(vrav("Túto Fedoru odložiť neviem, je to vydanie Atomic. Nič sa nezmenilo.", "This Fedora can't be set aside, it is an Atomic edition. Nothing has changed."))
        return None
    casti = [c for c in casti if c == koren or c.startswith(koren + "/")]; s = vrch / koren; f = fstab(precitaj(s / "etc/fstab"))
    if not {"/", "/boot", "/boot/efi", "/home"} <= f.keys() or not podzvazok(f["/home"][2]): raise Chyba(vrav("Disk Fedory nie je rozdelený tak, ako ho delí jej inštalátor, preto ju neviem bezpečne odložiť. Nič sa nezmenilo.", "The Fedora disk is not partitioned the way its installer does it, so it can't be set aside safely. Nothing has changed."))
    if shutil.disk_usage(vrch).free < treba: raise Chyba(vrav(f"Na odloženie Fedory treba aspoň {treba >> 30} GB voľného miesta na disku. Uvoľni ho a skús to znova, nič sa nezmenilo.", f"Setting Fedora aside needs at least {treba >> 30} GB of free disk space. Free some up and try again, nothing has changed."))
    boot, efi = oddiel(f["/boot"][0]), oddiel(f["/boot/efi"][0])
    if boot["typ"] != "ext4": raise Chyba(vrav(f"Oddiel /boot má súborový systém {boot['typ']}, viem vrátiť len ext4. Nič sa nezmenilo.", f"The /boot partition uses {boot['typ']} and only ext4 can be restored. Nothing has changed."))
    nazov = next(n for n in (NAZOV, *(f"{NAZOV}-{i}" for i in range(2, 99))) if not (vrch / n).exists()); o, b, skryte, spat = vrch / nazov, s / "boot", s / ".boot-pred-yuto", []
    try:
        # jadro a zavádzač ležia na vlastných oddieloch, tie dostane nový systém; Fedora si ich odteraz nesie v sebe
        if skryte.exists(): shutil.rmtree(b, ignore_errors=True)      # odkladanie raz niečo prerušilo skôr, než sa stihlo
        else: b.rename(skryte)
        spat.append(lambda: (shutil.rmtree(b, ignore_errors=True), skryte.rename(b)))
        for x, kam in ((boot, b), (efi, b / "efi")):
            with pripoj(f"UUID={x['uuid']}") as d: kopia(d, kam)
        spat.append(lambda: (s / ZAPIS).unlink(missing_ok=True)); prepis(s / ZAPIS, json.dumps({"koren": koren, "vrchol": sorted(x.name for x in vrch.iterdir()), "boot": boot, "efi": efi, "kedy": time.strftime("%Y-%m-%d"), "hotovo": False}) + "\n"); beh("sync", "-f", s)
        s.rename(o); spat.append(lambda: o.rename(s))
        for p, uprav in zip(UPRAVENE, (lambda t: fstab_odlozenej(t, nazov), profil_odlozenej)):
            t = precitaj(o / p); spat.append(lambda p=p, t=t: (prepis(o / p, t), (o / f"{p}.pred-yuto").unlink(missing_ok=True))); prepis(o / f"{p}.pred-yuto", t); prepis(o / p, uprav(t))
        spat.append(lambda: s.exists() and zmaz(s))
        for c in sorted(casti, key=len): (vrch / c).parent.mkdir(parents=True, exist_ok=True); nova(vrch / c)
        beh("sync", "-f", vrch)
    except BaseException:
        for x in reversed(spat):
            with contextlib.suppress(OSError, Chyba): x()
        raise
    return nazov

def fstab_odlozenej(text, nazov):
    """koreň sa volá inak a štartovacie oddiely patria novému systému, Fedora na ne odteraz nesiaha"""
    r = []
    for x in text.splitlines():
        p = x.split()
        if len(p) > 3 and not p[0].startswith("#"):
            if p[1] == "/": x = re.sub(r"\bsubvol=[^,\s]+", f"subvol={nazov}", x)
            elif p[1] in ("/boot", "/boot/efi"): x = vrav(f"# YUTO OS: {p[1]} je teraz priamo v tomto systéme", f"# YUTO OS: {p[1]} is now inside this system") + f"\n#{x}"
        r.append(x)
    return "\n".join(r) + "\n"
def profil_odlozenej(text):
    """nastavenia plochy má každý systém svoje: Fedora ich odteraz číta zo súboru „fedora“, súbor „user“ patrí YUTO OS"""
    return re.sub(r"^user-db:\w+$", "user-db:fedora", text, count=1, flags=re.M) if re.search(r"^user-db:\w+$", text, re.M) else "user-db:fedora\n" + text

def novinky(vrch, nazov, z):
    """čo na vrchole disku pribudlo výmenou; po nej sa to zapíše, aby sa pri návrate nezmazalo nič, čo si tam neskôr dal človek"""
    return sorted(x.name for x in vrch.iterdir() if x.name not in (*z["vrchol"], nazov))
def vrat(vrch, nazov, pripoj=pripojene, zmaz=zmaz_cast, naformatuj=naformatuj):
    """Opak odloženia: Fedora dostane späť svoje meno, /boot aj zavádzač a YUTO OS, ktorý je na jej mieste, zmizne. Domov a Windows ostanú.
    Kým nie je na svojom mieste, dá sa to spustiť znova."""
    vrch = Path(vrch); o = vrch / nazov; z = zapis(o); k = vrch / z["koren"]; b = o / "boot"; nove = z["nove"] if "nove" in z else novinky(vrch, nazov, z)
    if not (b / "grub2").is_dir() or not (b / "efi/EFI/fedora").is_dir(): raise Chyba(vrav("V odloženej Fedore chýba jej zavádzač, takto by neštartovala. Nič sa nezmenilo.", "The Fedora that was set aside is missing its boot loader and would not start. Nothing has changed."))
    prepis(o / ZAPIS, json.dumps(z | {"hotovo": False}) + "\n"); beh("sync", "-f", o); naformatuj(z["boot"])
    with pripoj(f"PARTUUID={z['boot']['cast']}", "rw") as d: kopia(b, d, bez=("efi",)); (d / "efi").mkdir()
    with pripoj(f"PARTUUID={z['efi']['cast']}", "rw") as d:
        for x in ("fedora", "BOOT"):                       # iné priečinky, napríklad Microsoft, sa ani neotvoria
            if (b / "efi/EFI" / x).is_dir(): shutil.rmtree(d / "EFI" / x, ignore_errors=True); kopia(b / "efi/EFI" / x, d / "EFI" / x, verne=False)
    for p in UPRAVENE:
        pred = o / f"{p}.pred-yuto"
        if pred.exists(): prepis(o / p, precitaj(pred)); pred.unlink()
    for x in (k, *(vrch / x for x in nove)):
        if x.exists(): zmaz(x)
    o.rename(k)
    if (k / ".boot-pred-yuto").exists(): shutil.rmtree(k / "boot"); (k / ".boot-pred-yuto").rename(k / "boot")
    for p in (ZAPIS, PRIKAZ, ALIAS): (k / p).unlink(missing_ok=True)
    beh("sync", "-f", vrch)

def firmver_spat(cast):
    """v ponuke dosky bude Fedora zase prvá a záznam YUTO OS zmizne; záznamu Windows sa to netýka"""
    if not Path("/sys/firmware/efi").is_dir(): return
    def zaznamy(): z = [(m[1], m[2].strip()) for m in re.finditer(rf"^Boot([0-9A-F]{{4}})\*?\s+([^\t\n]*)\t[^\n]*{re.escape(cast)}[^\n]*\\EFI\\fedora\\shim", beh("efibootmgr"), re.M | re.I)]; return [c for c, n in z if not n.startswith("YUTO")], [c for c, n in z if n.startswith("YUTO")]
    fedora, yuto = zaznamy()
    if not fedora: d = beh("findfs", f"PARTUUID={cast}").strip(); disk, cislo = beh("lsblk", "-dnro", "PKNAME,PARTN", d).split(); beh("efibootmgr", "-c", "-d", f"/dev/{disk}", "-p", cislo, "-L", "Fedora", "-l", r"\EFI\fedora\shimx64.efi"); fedora, yuto = zaznamy()
    for c in yuto: beh("efibootmgr", "-b", c, "-B")
    p = re.search(r"^BootOrder: (\S+)", beh("efibootmgr"), re.M); beh("efibootmgr", "-o", ",".join([*fedora[:1], *(x for x in (p[1].split(",") if p else []) if x not in fedora[:1])]))

def vrat_vsetko(uuid, nazov):
    with pripojene(f"UUID={uuid}", "subvolid=5") as v:
        cast, kto = zapis(v / nazov)["efi"]["cast"], ludia(v / nazov, v); vrat(v, nazov)
        for x in kto:
            with contextlib.suppress(Chyba): ako(x, domov_spat, x.priecinok, x.dom)
    firmver_spat(cast)

# ---------------------------------------------------------------- 3. prenos, keď je nový systém na disku
def ucty(o, n, kto):
    """účty aj s heslami, číslami a právami správcu; tie, ktoré nový systém už má, nemení"""
    stare, nove = o / "etc", n / "etc"; ma = {x[0] for x in riadky(nove / "passwd")}; hesla = {x[0]: ":".join(x) for x in riadky(stare / "shadow")}; skupiny = {x[2]: x[0] for x in riadky(stare / "group")}
    spravcovia = next((x[3].split(",") for x in riadky(stare / "group") if x[0] == "wheel" and len(x) > 3), [])
    def dopis(subor, *r):
        t = precitaj(nove / subor); prepis(nove / subor, t + ("\n" if t and not t.endswith("\n") else "") + "".join(x + "\n" for x in r))
    def spravca(subor, m): prepis(nove / subor, re.sub(r"^(wheel:.*:)([^:\n]*)$", lambda r: r[1] + ",".join(dict.fromkeys([*filter(None, r[2].split(",")), m])), precitaj(nove / subor), flags=re.M))
    for x in kto:
        if x.meno in ma: continue
        shell = x.shell if (n / x.shell.lstrip("/")).exists() else "/bin/bash"; g = skupiny.get(str(x.gid), x.meno)
        dopis("passwd", f"{x.meno}:x:{x.uid}:{x.gid}:{x.popis}:/var{x.dom}:{shell}"); dopis("shadow", hesla.get(x.meno, f"{x.meno}:!:20000:0:99999:7:::"))
        if str(x.gid) not in {y[2] for y in riadky(nove / "group")}: dopis("group", f"{g}:x:{x.gid}:"); dopis("gshadow", f"{g}:!::")
        if x.meno in spravcovia: spravca("group", x.meno); spravca("gshadow", x.meno)
        for s in ("subuid", "subgid"):                    # podľa týchto čísel patria súbory v kontajneroch Podmanu
            r = [":".join(y) for y in riadky(stare / s) if y[0] == x.meno]
            if r: dopis(s, *r)

def poradie(v): return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", v)]
def jadro(boot):
    """čo Fedora štartuje: predvolené jadro, inak najnovšie, nikdy nie záchranné"""
    m = re.search(r"^saved_entry=(\S+)", precitaj(boot / "grub2/grubenv"), re.M); v = []
    for f in (boot / "loader/entries").glob("*.conf"):
        z = {p[0]: p[1].strip() for x in precitaj(f).splitlines() if len(p := x.split(None, 1)) == 2 and not x.startswith("#")}
        if "rescue" not in f.name and (boot / z.get("linux", "-").lstrip("/")).is_file(): v.append((bool(m) and m[1] == f.stem, poradie(z.get("version", f.stem)), z))
    return max(v, key=lambda x: x[:2])[2] if v else None
def vydanie(o): m = re.search(r'^PRETTY_NAME="?([^"\n]+)', precitaj(o / "usr/lib/os-release") or precitaj(o / "etc/os-release"), re.M); return m[1] if m else "Fedora"
def ponuka(o, nazov, uuid):
    """riadok do ponuky pri štarte; jadro sa číta priamo z odloženej Fedory, nový systém o ňom nemusí nič vedieť"""
    j = jadro(o / "boot") or {}; volby = [re.sub(r"\bsubvol=[^,]+", f"subvol={nazov}", x) if x.startswith("rootflags=") else x for x in j.get("options", "").split() if not x.startswith("$")]
    if not any(x.startswith("root=") for x in volby): raise Chyba(vrav("Fedora nemá jadro, ktoré by sa dalo spustiť.", "Fedora has no kernel that can be started."))
    if not any(x.startswith("rootflags=") for x in volby): volby.append(f"rootflags=subvol={nazov}")
    if not any(x.startswith("systemd.gpt_auto=") for x in volby): volby.append("systemd.gpt_auto=no")      # inak by si systemd sám pripojil oddiel, cez ktorý štartuje Windows
    q = lambda x: x if re.fullmatch(r"[A-Za-z0-9=.,:/@+%_-]+", x) else "'" + x.replace("'", "'\\''") + "'"
    return f"""# {vrav("Fedora, ktorá tu bola pred YUTO OS. Aj s týmto riadkom ju odstráni príkaz: yuto fedora zmaz", "The Fedora that was here before YUTO OS. This command removes it together with this line: yuto fedora delete")}
menuentry {q(vydanie(o))} --class fedora --id stara-fedora {{
  set yuto_start=dobry
  save_env yuto_start
  search --no-floppy --fs-uuid --set=root {uuid}
  linux {q(f"/{nazov}/boot{j['linux']}")} {" ".join(map(q, volby))}
  initrd {" ".join(q(f"/{nazov}/boot{x}") for x in j.get("initrd", "").split() if x.startswith("/"))}
}}
"""

# čo medzi programy človeka nepatrí: jadro, ovládače a nástroje samotnej Fedory
VLASTNE = re.compile(r"^(kernel|kmod-|akmod|anaconda|livesys|dracut|grub|shim|fedora-|generic-|rpmfusion-|xorg-x11-drv-|nvidia|isomd5sum|udisks2|langpacks-|glibc-|aajohan-)|-release$")
def programy(o, ma):
    """[(balík, zdroj)], ktoré si človek vo Fedore doinštaloval sám a nový systém ich nemá"""
    try: b, n = (tomllib.loads(precitaj(o / "usr/lib/sysimage/libdnf5" / f"{x}.toml")) for x in ("packages", "nevras"))
    except tomllib.TOMLDecodeError: return []
    zdroj = {m[1]: v.get("from_repo", "") for x, v in n.get("nevras", {}).items() if (m := re.fullmatch(r"(.+)-[^-]+-[^-]+\.\w+", x))}
    return [(x, zdroj.get(x, "")) for x in sorted({x.rsplit(".", 1)[0] for x, v in b.get("packages", {}).items() if v.get("reason") == "User"}) if x not in ma and not VLASTNE.search(x)]
def sluzby(vypis):
    """zapnuté služby, ktoré Fedora sama nezapína, takže si ich pridal človek"""
    return [x[0] for x in (r.split() for r in vypis.splitlines()) if len(x) == 3 and x[1:] == ["enabled", "disabled"] and "@" not in x[0] and not x[0].startswith("systemd-")]
UDAJE = (("var/lib/docker/volumes", "zväzky Dockera", "Docker volumes"), ("var/lib/containers/storage/volumes", "zväzky Podmana pre celý počítač", "system-wide Podman volumes"), ("var/lib/libvirt/images", "disky virtuálnych počítačov", "virtual machine disks"),
         ("var/lib/mysql", "databázy MariaDB", "MariaDB databases"), ("var/lib/pgsql/data", "databázy PostgreSQL", "PostgreSQL databases"), ("var/lib/jellyfin", "knižnica Jellyfin", "Jellyfin library"), ("usr/share/ollama/.ollama/models/manifests", "modely Ollama", "Ollama models"),
         ("var/spool/cron", "naplánované úlohy", "scheduled jobs"), ("srv", "priečinok /srv", "the /srv folder"), ("var/www/html", "web", "website files"))
def udaje(o): return [{"co": sk, "en": en, "kde": f"/{p}", "kolko": k} for p, sk, en in UDAJE if (o / p).is_dir() and (k := sum(x.is_dir() or "volumes" not in p for x in (o / p).iterdir()))]
# čo sa prenáša tak, ako je; veľké veci zdieľajú na disku to isté miesto, takže sa nič nezdvojí
CESTY = (("siete", "networks", "etc/NetworkManager/system-connections", None), ("spárované zariadenia", "paired devices", "var/lib/bluetooth", None), ("tlačiarne", "printers", "etc/cups/ppd", None),
         ("nástroje z /usr/local", "tools from /usr/local", "usr/local", "var/usrlocal"), ("aplikácie z Flathubu", "Flathub apps", "var/lib/flatpak", None))

def prenes(vrch, nazov, n, boot, uuid, ako=ako, beh=beh):
    """n = nový systém, boot = jeho /boot. Kroky sa navzájom nezastavia: systém už na disku je a čo sa neprenieslo, ostáva v odloženej Fedore."""
    vrch, n, boot, zle = Path(vrch), Path(n), Path(boot), []; o = vrch / nazov; kto = ludia(o, vrch)
    def krok(co, f, ak=None):
        try: return f()
        except Exception as e: zle.append({"co": co[0], "en": co[1], "preco": str(e) or repr(e)}); print(vrav("NEPRENIESLO SA", "NOT MOVED"), f"{vrav(*co)}: {e!r}", file=sys.stderr); return ak      # noqa: BLE001
    krok(("účty", "accounts"), lambda: ucty(o, n, kto)); v_ponuke = krok(("riadok v ponuke pri štarte", "boot menu entry"), lambda: prepis(boot / "grub2/yuto-fedora.cfg", ponuka(o, nazov, uuid)) or True, False)
    krok(("priečinok starej Fedory", "old Fedora folder"), lambda: prepis(n / "etc/fstab", f"{precitaj(n / 'etc/fstab').rstrip()}\n# {vrav('Fedora, ktorá tu bola pred YUTO OS, len na čítanie; odstráni ju príkaz: yuto fedora zmaz', 'The Fedora that was here before YUTO OS, read only; this command removes it: yuto fedora delete')}\nUUID={uuid} {KDE} btrfs subvol={nazov},ro,nosuid,nodev,noauto,nofail,x-systemd.automount,x-systemd.idle-timeout=120,x-gvfs-hide 0 0\n"))
    def pocitac():
        h, t = precitaj(o / "etc/hostname").strip(), o / "etc/localtime"
        if h and not re.match(r"fedora|localhost", h): prepis(n / "etc/hostname", h + "\n")
        if t.is_symlink() and re.fullmatch(r"(\.\./|/)usr/share/zoneinfo/[\w/+-]+", os.readlink(t)): (n / "etc/localtime").unlink(missing_ok=True); (n / "etc/localtime").symlink_to(os.readlink(t))
        if "LOCAL" in precitaj(o / "etc/adjtime"): prepis(n / "etc/adjtime", precitaj(o / "etc/adjtime"))        # hodiny počítača idú podľa Windows
    krok(("meno počítača a čas", "computer name and time"), pocitac)
    def klavesnica():                                     # prihlásenie má klávesy ako doteraz, inak by nesedelo heslo
        k = "etc/X11/xorg.conf.d/00-keyboard.conf"; m = re.findall(r"^(?:KEYMAP|XKB\w+)=.*$", precitaj(o / "etc/vconsole.conf"), re.M)
        if (o / k).is_file(): prepis(n / k, precitaj(o / k))
        if m: prepis(n / "etc/vconsole.conf", "\n".join([*m, *(x for x in precitaj(n / "etc/vconsole.conf").splitlines() if not re.match("KEYMAP=|XKB", x))]) + "\n")
    krok(("rozloženie klávesnice", "keyboard layout"), klavesnica)
    def zariadenia():                                     # pravidlá, ktoré si človek do /etc pridal sám, a tlačiarne; balíky Fedory majú svoje inde
        for f in [*(o / "etc/udev/rules.d").glob("*.rules"), *(o / "etc/cups").glob("printers.conf")]:
            c = n / f.relative_to(o); c.parent.mkdir(parents=True, exist_ok=True); beh("cp", "-a", f, c)
    krok(("zariadenia a tlačiarne", "devices and printers"), zariadenia)
    try: vzor = json.loads(precitaj(n / "etc/skel/.claude/settings.json") or "{}")
    except ValueError: vzor = {}
    for x in kto:
        def ucet(x=x, a=n / "var/lib/AccountsService"):
            if (f := o / "var/lib/AccountsService/icons" / x.meno).is_file():
                for p, prava in (("icons", 0o775), ("users", 0o700)): (a / p).mkdir(parents=True, exist_ok=True); (a / p).chmod(prava)
                shutil.copyfile(f, a / "icons" / x.meno); (a / "icons" / x.meno).chmod(0o644); prepis(a / "users" / x.meno, f"[User]\nIcon=/var/lib/AccountsService/icons/{x.meno}\nSystemAccount=false\n"); (a / "users" / x.meno).chmod(0o600)
            if (o / "var/lib/systemd/linger" / x.meno).exists(): (n / "var/lib/systemd/linger").mkdir(parents=True, exist_ok=True); (n / "var/lib/systemd/linger" / x.meno).touch()
        krok(("obrázok účtu", "account picture"), ucet); krok(("nastavenia v domovskom priečinku", "settings in the home folder"), lambda x=x: ako(x, domov, x.priecinok, x.dom, rec_systemu(n), vzor))
    p = krok(("zoznam programov", "list of programs"), lambda: programy(o, set(beh("rpm", "--root", n, "-qa", "--qf", "%{NAME}\\n").split())), []); s = krok(("zoznam služieb", "list of services"), lambda: sluzby(beh("systemctl", f"--root={o}", "list-unit-files", "--state=enabled", "--no-legend")), [])
    for sk, en, odkial, kam in CESTY:
        def cesta(z=o / odkial, c=n / (kam or odkial)):
            if z.is_dir() and any(f for _k, _p, f in os.walk(z)): c.mkdir(parents=True, exist_ok=True); beh("cp", "-a", "--reflink=auto", f"{z}/.", f"{c}/")
        krok((sk, en), cesta)
    a = n / "var/lib/flatpak/app"; z = {"nazov": nazov, "uuid": uuid, "vydanie": vydanie(o), "kedy": time.strftime("%Y-%m-%d"), "v_ponuke": v_ponuke, "ludia": [x.meno for x in kto], "aplikacie": len(list(a.iterdir())) if a.is_dir() else 0, "programy": [x for x, _z in p], "sluzby": s, "udaje": krok(("zoznam údajov", "list of data"), lambda: udaje(o), []), "neprenieslo": zle}
    prepis(n / ZOZNAMY / "programy.txt", "".join(f"{x}\t{y}\n" for x, y in p)); prepis(n / ZOZNAMY / "sluzby.txt", "".join(x + "\n" for x in s)); prepis(n / ZOZNAMY / "stav.json", json.dumps(z, ensure_ascii=False, indent=1) + "\n")
    (o / PRIKAZ).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(__file__, o / PRIKAZ); (o / PRIKAZ).chmod(0o755); (o / ALIAS).unlink(missing_ok=True); (o / ALIAS).symlink_to(Path(PRIKAZ).name)
    zz = zapis(o); prepis(o / ZAPIS, json.dumps(zz | {"hotovo": True, "nove": novinky(vrch, nazov, zz)}) + "\n"); return stav(n)

# ---------------------------------------------------------------- domovský priečinok, už s právami jeho majiteľa
# z nastavení plochy ostane to, na čo je človek zvyknutý (klávesnica, myš, napájanie, aplikácie); vzhľad, rozšírenia a skratky má YUTO OS vlastné
ZAHOD = tuple(f"org/gnome/{x}" for x in ("shell", "mutter", "desktop/wm", "desktop/interface", "desktop/background", "desktop/screensaver", "desktop/sound", "desktop/app-folders", "desktop/default-applications", "settings-daemon/plugins/media-keys"))
NECHAJ = {"org/gnome/desktop/interface": {"color-scheme", "clock-format", "clock-show-date", "clock-show-seconds", "clock-show-weekday", "text-scaling-factor", "cursor-size", "show-battery-percentage", "locate-pointer", "enable-animations", "gtk-enable-primary-paste", "toolkit-accessibility"},
          "org/gnome/desktop/screensaver": {"lock-enabled", "lock-delay"}, "org/gnome/desktop/sound": {"event-sounds", "allow-volume-above-100-percent"}}
BEZ = {"org/gnome/TextEditor": {"style-scheme", "style-variant"}}
def prebrat(vypis):
    """z výpisu dconf dump vyberie, čo má platiť aj v YUTO OS"""
    von = []
    for r in (x.strip().splitlines() for x in re.split(r"^(?=\[)", vypis, flags=re.M)):
        if not r: continue
        c = r[0].strip("[]/"); k = [x for x in r[1:] if "=" in x and x.split("=", 1)[0] not in BEZ.get(c, ())]
        if any(c == z or c.startswith(z + "/") for z in ZAHOD): k = [x for x in k if x.split("=", 1)[0] in NECHAJ.get(c, ())]
        if k: von.append("\n".join([r[0], *k]) + "\n")
    return "\n".join(von)
def nova_databaza(c):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); (t / "profil").write_text("user-db:user\n"); (t / "k").mkdir(); v = beh("dconf", "dump", "/", env=os.environ | {"DCONF_PROFILE": str(t / "profil"), "XDG_CONFIG_HOME": str(c), "XDG_RUNTIME_DIR": str(t)})
        (t / "k/z-fedory").write_text(prebrat(v)); beh("dconf", "compile", t / "nova", t / "k"); return (t / "nova").read_bytes()
def dopln(ma, vzor):
    """čo v nastavení chýba, doplní; čo si človek nastavil sám, to platí"""
    for k, v in vzor.items():
        if isinstance(v, dict) and isinstance(ma.setdefault(k, {}), dict): dopln(ma[k], v)
        elif isinstance(v, list) and isinstance(ma.setdefault(k, []), list): ma[k] += [x for x in v if x not in ma[k]]
        else: ma.setdefault(k, v)
def odober(ma, pred, vzor):
    """opak dopln: zmizne len to, čo pribudlo zo vzoru a človek to odvtedy nezmenil"""
    for k, v in vzor.items():
        p = pred.get(k)
        if isinstance(v, dict) and isinstance(ma.get(k), dict): odober(ma[k], p if isinstance(p, dict) else {}, v)
        elif isinstance(v, list) and isinstance(ma.get(k), list): ma[k] = [x for x in ma[k] if x not in v or x in (p or ())]
        elif ma.get(k) == v and p != v: ma.pop(k); ma.update({k: p} if k in pred else {})
        if k not in pred and ma.get(k) in ({}, []): del ma[k]
def uprav_json(p, zmen):
    """pôvodný súbor si nechá vedľa; pokazený nemení"""
    t = precitaj(p)
    try: d = json.loads(t) if t.strip() else {}
    except ValueError: return
    if not isinstance(d, dict): return
    bolo = copy.deepcopy(d); zmen(d); nove = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
    if bolo == d: return
    if t: shutil.copy2(p, p.with_name(p.name + ".pred-yuto"))
    prepis(p, nove)
KLUC = lambda p: re.sub(r"[^A-Za-z0-9]", "-", p)          # takto si Claude Code pomenúva priečinok s históriou projektu
def domov(d, dom, jazyk, vzor):
    """d = domovský priečinok na disku, dom = ako sa volal vo Fedore (/home/meno), vzor = nastavenie Claude Code pre nové účty"""
    c, z = d / ".config", {}; db, stara = c / "dconf/user", c / "dconf/fedora"
    if db.is_file() and not stara.exists():
        try: b = nova_databaza(c)
        except (Chyba, OSError) as e: b = None; print(vrav("nastavenia plochy začnú odznova:", "desktop settings start fresh:"), e, file=sys.stderr)
        db.rename(stara)
        if b: db.write_bytes(b)
    if (c / "gtk-4.0").exists() and not (c / "gtk-4.0.fedora").exists(): (c / "gtk-4.0").rename(c / "gtk-4.0.fedora")
    g, g2 = c / "gtk-3.0", c / "gtk-3.0.fedora"
    if g.is_dir() and not g2.exists():
        for x in [x for x in g.iterdir() if x.name != "bookmarks"]: g2.mkdir(exist_ok=True); x.rename(g2 / x.name)
    (c / "yuto/vitaj-hotovo").unlink(missing_ok=True)     # ostal po predošlej výmene; čo sa neprenieslo, má človek vidieť po každej
    # priečinky ostanú pod menami, na ktoré je človek zvyknutý, a plocha sa nepýta, či ich premenovať
    if (l := c / "user-dirs.locale").is_file(): z["jazyk"] = precitaj(l).strip(); prepis(l, jazyk)
    # Claude Code si históriu, pamäť a dôveru drží podľa cesty k projektu a tá je tu o /var dlhšia
    p, stare, nove = d / ".claude/projects", KLUC(dom), KLUC("/var" + dom)
    for x in sorted(p.iterdir()) if p.is_dir() else []:
        if x.is_dir() and not x.is_symlink() and (x.name == stare or x.name.startswith(stare + "-")) and not (y := p / (nove + x.name[len(stare):])).exists(): x.rename(y); x.symlink_to(y.name)
    def cesty(j):
        if isinstance(m := j.get("projects"), dict): m.update({"/var" + k: copy.deepcopy(v) for k, v in m.items() if (k == dom or k.startswith(dom + "/")) and "/var" + k not in m})
    def nastavenie(j):
        if vzor.get("theme") and not str(j.get("theme", "")).startswith("custom:"): j.pop("theme", None)
        dopln(j, copy.deepcopy(vzor))
    uprav_json(d / ".claude.json", cesty)
    if vzor: z["vzor"] = vzor; uprav_json(d / ".claude/settings.json", nastavenie)
    prepis(c / "yuto/z-fedory.json", json.dumps(z, ensure_ascii=False) + "\n")
def domov_spat(d, dom):
    """vráti nastavenia plochy, ako ich mala Fedora; tie z YUTO OS ostanú vedľa pod menom yuto. Čo si človek medzitým v Claude Code zmenil, to ostane."""
    c = d / ".config"; z = c / "yuto/z-fedory.json"
    for stare, teraz, bokom in (("dconf/fedora", "dconf/user", "dconf/yuto"), ("gtk-4.0.fedora", "gtk-4.0", "gtk-4.0.yuto")):
        if (c / stare).exists():
            if (c / bokom).exists(): zmaz_priecinok(c / bokom)
            if (c / teraz).exists(): (c / teraz).rename(c / bokom)
            (c / stare).rename(c / teraz)
    if (g := c / "gtk-3.0.fedora").is_dir():
        for x in list(g.iterdir()):
            if (t := c / "gtk-3.0" / x.name).exists() or t.is_symlink(): zmaz_priecinok(t)
            t.parent.mkdir(exist_ok=True); x.rename(t)
        g.rmdir()
    p, stare, nove = d / ".claude/projects", KLUC(dom), KLUC("/var" + dom)
    for x in list(p.iterdir()) if p.is_dir() else []:
        if x.is_dir() and not x.is_symlink() and (x.name == nove or x.name.startswith(nove + "-")):
            y = p / (stare + x.name[len(nove):])
            if y.is_symlink(): y.unlink()
            if not y.exists(): x.rename(y)
    if not z.is_file(): return
    j = json.loads(precitaj(z)); z.unlink()
    if j.get("jazyk"): prepis(c / "user-dirs.locale", j["jazyk"])
    def cesty(s, _pred):
        if isinstance(m := s.get("projects"), dict):
            for k in [k for k in m if k == "/var" + dom or k.startswith(f"/var{dom}/")]: m[k[4:]] = (m.get(k[4:]) or {}) | (m.pop(k) or {})
    for f, zmen in ((d / ".claude.json", cesty), (d / ".claude/settings.json", lambda s, pred: odober(s, pred, j.get("vzor", {})))):
        zaloha = f.with_name(f.name + ".pred-yuto")
        try: pred, teraz = (json.loads(precitaj(x) or "{}") for x in (zaloha, f))
        except ValueError: continue                       # pokazený súbor sa nemení
        if not isinstance(pred, dict) or not isinstance(teraz, dict): continue
        zmen(teraz, pred)
        if teraz == pred and zaloha.exists(): f.write_bytes(zaloha.read_bytes())       # do posledného znaku; cez odkaz, keby bol súbor inde
        elif teraz: prepis(f, json.dumps(teraz, ensure_ascii=False, indent=2) + "\n")
        else: f.unlink(missing_ok=True)
        zaloha.unlink(missing_ok=True)

# ---------------------------------------------------------------- 4. príkazy
def stav(k=Path("/")):
    """správa o výmene; mená vecí sú v nej v oboch rečiach, lebo jazyk si človek môže zmeniť aj po inštalácii"""
    try: z = json.loads(precitaj(k / ZOZNAMY / "stav.json") or "null")
    except ValueError: return None
    for x in [*z["udaje"], *z["neprenieslo"]] if z else (): x["co"] = vrav(x["co"], x.pop("en", x["co"]))
    return z
def instaluje_sa(kolko=5):
    """či je otvorený inštalátor; keď ho človek zavrie, posledné procesy mu ešte chvíľu dobiehajú, preto sa na ne čaká"""
    koniec = time.monotonic() + kolko
    while True:
        try:
            with open(ZAMOK) as f: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return False
        except FileNotFoundError: return False
        except BlockingIOError:
            if time.monotonic() > koniec: return True
            time.sleep(.2)
def prerusene():
    """odložené Fedory, ktoré na diskoch ostali po nedokončenej výmene: [{uuid, nazov, vydanie}]; kým inštalátor beží, nedokončená ešte nie je"""
    von = []
    if instaluje_sa(): return von
    for u in sorted({x["uuid"] for x in json.loads(beh("lsblk", "-lJo", "UUID,FSTYPE"))["blockdevices"] if x["fstype"] == "btrfs" and x["uuid"]}):
        with contextlib.suppress(Chyba), pripojene(f"UUID={u}", "ro,subvolid=5") as v: von += [{"uuid": u, "nazov": x.name, "vydanie": vydanie(x)} for x in sorted(v.glob(f"{NAZOV}*")) if zapis(x).get("hotovo") is False]
    return von
def uvolni(mounts=Path("/proc/self/mounts")):
    """odpojí, čo po sebe na disku nechala inštalácia, ktorá zlyhala; inak by sa /boot nedal obnoviť"""
    for x in reversed([r.split()[1] for r in precitaj(mounts).splitlines() if re.match(r"\S+ (/var)?/mnt/sys(image|root)[/ ]", r)]): subprocess.run(["umount", x], capture_output=True)
def bezi(): return beh("findmnt", "-no", "FSROOT", "/").strip().lstrip("/")
def naspat():
    z, nazov = zapis(Path("/")), bezi()
    if not z or not nazov.startswith(NAZOV): raise Chyba(vrav("Toto sa spúšťa v starej Fedore: reštartuj počítač, v ponuke pri štarte vyber Fedoru a v jej termináli napíš sudo naspat-na-fedoru",
                                                                  "This runs in the old Fedora: restart the computer, choose Fedora in the boot menu and type sudo back-to-fedora in its terminal"))
    vrat_vsetko(beh("findmnt", "-no", "UUID", "/").strip(), nazov); print(vrav("Hotovo. Po reštarte sa spustí Fedora, ako keby tu YUTO OS nikdy nebol.", "Done. After a restart Fedora starts as if YUTO OS had never been here."))
def zmaz():
    s = stav()
    if not s: raise Chyba(vrav("Stará Fedora tu už nie je.", "The old Fedora is no longer here."))
    if bezi().startswith(s["nazov"]): raise Chyba(vrav("Práve z nej beží počítač.", "The computer is running from it right now."))
    j = beh("systemd-escape", "-p", KDE).strip(); subprocess.run(["systemctl", "stop", f"{j}.automount", f"{j}.mount"], capture_output=True)
    with pripojene(f"UUID={s['uuid']}", "subvolid=5") as v:
        if (v / s["nazov"]).is_dir(): zmaz_cast(v / s["nazov"])
    prepis(Path("/etc/fstab"), "".join(x for x in precitaj(Path("/etc/fstab")).splitlines(True) if KDE not in x and not re.search("yuto fedora (zmaz|delete)", x))); beh("systemctl", "daemon-reload")
    beh("unshare", "--mount", "sh", "-c", "mount -o remount,rw $(findmnt -no TARGET -T /boot/grub2) && rm -f /boot/grub2/yuto-fedora.cfg && sync -f /boot"); shutil.rmtree(f"/{ZOZNAMY}")
    with contextlib.suppress(OSError): Path(KDE).rmdir()
    print(vrav("Stará Fedora je zmazaná aj s riadkom v ponuke pri štarte. Miesto na disku sa uvoľní v priebehu niekoľkých minút.", "The old Fedora is deleted, along with its line in the boot menu. The disk space will free up within a few minutes."))

def main(a):
    p = a[0] if a else "naspat" if Path(sys.argv[0]).name in (Path(PRIKAZ).name, Path(ALIAS).name) else "stav"
    try:
        if p != "stav" and os.geteuid(): raise Chyba(vrav("Na toto treba práva správcu.", "This needs admin rights."))
        if p == "prenes" and ODLOZENA.exists():           # keď sa nič neodložilo, nie je čo prenášať
            z = json.loads(ODLOZENA.read_text()); os.environ["YUTO_JAZYK"] = rec_systemu(Path(a[1]))      # inštalátor spúšťa skripty bez jazyka, platí ten, ktorý si človek vybral
            with pripojene(f"UUID={z['uuid']}", "subvolid=5") as v: print(json.dumps(prenes(v, z["nazov"], a[1], a[2], z["uuid"]), ensure_ascii=False, indent=1))
        elif p == "prerusene": print(json.dumps(prerusene(), ensure_ascii=False))
        elif p == "oprav":
            if instaluje_sa(): raise Chyba(vrav("Inštalátor ešte beží. Najprv ho zavri.", "The installer is still running. Close it first."))
            uvolni()
            for x in prerusene(): vrat_vsetko(x["uuid"], x["nazov"])
        elif p == "zmaz": zmaz()
        elif p == "naspat": naspat()
        elif p == "stav": print(json.dumps(stav(), ensure_ascii=False, indent=1))
        return 0
    except (Chyba, OSError) as e: print(e, file=sys.stderr); return 1
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
