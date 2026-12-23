#!/usr/bin/python3 -I
"""Naučí inštalátor vymeniť Fedoru za YUTO OS tak, aby Windows štartoval ďalej a stará Fedora ostala na disku.

Inštalátor na to nemá nastavenie, preto sa mení jeho kód. Samotnú prácu robí yuto/fedora.py, tu sú len miesta, z ktorých sa volá. Keď také
miesto nová verzia inštalátora nemá, stavba skončí: médium bez týchto zmien by zmazalo oddiel, cez ktorý štartuje Windows. Vety na obrazovke
také dôležité nie sú, bez nich stavba len upozorní.
"""
import gzip
import importlib
import re
import sys
from pathlib import Path

LOG = "log = get_module_logger(__name__)\n"
KOD = {
    # voľba „nahradiť a nechať domov“: štartovací oddiel sa nemaže a /boot sa len naformátuje; rovnaký plán potom ukáže aj posledná stránka
    "modules/storage/partitioning/automatic/automatic_module.py": [("        self._request = request\n        self.request_changed.emit()\n", "        self._request = yuto_fedora.setrne(request)\n        self.request_changed.emit()\n")],
    # pri výmene nevzniká žiadny nový oddiel, takže naň netreba ani voľné miesto; inštalátor by inak skončil s tým, že sa na plný disk nezmestí
    "modules/storage/partitioning/automatic/automatic_partitioning.py": [("        disks = get_candidate_disks(storage)\n", """        disks = []
        if create_implicit_partitions or any(r.is_partition(scheme) for r in requests):
            disks = get_candidate_disks(storage)
""")],
    # systém sa hľadá len tam, kde naozaj býva, nie v celom domovskom priečinku
    "modules/storage/devicetree/root.py": [("        chroot_path = _find_root_from_fstab(sysroot) or sysroot\n", "        chroot_path = yuto_fedora.koren_systemu(sysroot) or os.devnull\n")],
    # posledná chvíľa pred prvou zmenou na disku: Fedora sa odloží; keď sa to nedá, inštalácia skončí a na disku je všetko, ako bolo
    "modules/storage/installation.py": [("        storage.devicetree.teardown_all()\n        storage.do_it(callbacks)\n", """        storage.devicetree.teardown_all()
        try:
            yuto_fedora.pred_zmenou(storage)
        except (yuto_fedora.Chyba, OSError) as e:
            raise StorageError(str(e)) from e
        storage.do_it(callbacks)
""")],
}
# Fedora sa tu nepreinštaluje, ale nahradí; iný jazyk než slovenčina dostane anglickú vetu, pôvodný preklad by klamal
ANGLICKY = {
    "Reinstall Fedora": "Replace Fedora",
    "Replace current installation, but keep files in home.": "Your files, account and Flathub apps stay. Fedora is not deleted and you can go back to it.",
}
VETY = {
    "Replace Fedora": "Nahradiť Fedoru",
    "Your files, account and Flathub apps stay. Fedora is not deleted and you can go back to it.": "Súbory, účet a aplikácie z Flathubu ostanú. Fedora sa nezmaže, dá sa k nej vrátiť.",
    "$0 will be set aside on the same disk and stay in the boot menu": "$0 ostane odložená na tom istom disku a dá sa spustiť z ponuky pri štarte",
    "I understand that YUTO OS will start instead of Fedora": "Rozumiem, že namiesto Fedory bude štartovať YUTO OS",
    "Deletion of certain partitions may prevent $0 from booting: $1": "Po zmazaní týchto oddielov sa $0 už nemusí spustiť: $1",
}

def vymen(text, stare, nove, kde):
    if text.count(stare) != 1: sys.exit(f"CHYBA: inštalátor sa zmenil, v {kde} nie je práve raz:\n{stare}")
    return text.replace(stare, nove)

def kod(balik, jadro):
    """zmeny v Pythone; po nich sa každý súbor načíta, aby chyba skončila stavbu a nie inštaláciu"""
    (balik / "yuto_fedora.py").unlink(missing_ok=True); (balik / "yuto_fedora.py").symlink_to(jadro)
    for subor, zmeny in KOD.items():
        t = (balik / subor).read_text()
        if any("yuto_fedora" in nove for _stare, nove in zmeny): t = vymen(t, LOG, "from pyanaconda import yuto_fedora\n\n" + LOG, subor)
        for stare, nove in zmeny: t = vymen(t, stare, nove, subor)
        (balik / subor).write_text(t)

def stranka(js): return zlyhanie(vety(js))
def vety(js):
    """Dve vety, ktoré pri výmene neplatia: že Fedora možno nenaštartuje a že sa niečo vymaže. Platí to len pre voľbu „Nahradiť Fedoru“, pri každej
    inej sa Fedora naozaj maže a pôvodné vety ostanú. Mená premenných mení každé zostavenie, preto sa hľadajú."""
    g = re.search(r'(\w+)\("I understand that some existing data will be erased"\)', js); h = re.search(r'\{getButtonLabel:(\w+)\}=(\w+)\(\),(\w+)=\1\?\.\(\),(\w+)=(\w+\(\))(,\w+=\4==="")', js)
    v = re.search(r'(\w+)\.format\((\w+)\("Deletion of certain partitions may prevent \$0 from booting: \$1"\),(\w+)\["os-name"\]\.v,\w+\(\3\)\)', js); z = [m.end() for m in re.finditer(r'=\(\{type:\w+\}\)=>\{let ', js[:v.start()])][-1:] if v else []
    if not (g and h and z): print("UPOZORNENIE: v inštalátore ostali pôvodné vety o mazaní Fedory, jeho stránka vyzerá inak ako doteraz.", file=sys.stderr); return js
    nove_vety = [(h.start(5), h.end(5), f'(v=>v&&{h[3]}==={g[1]}("Reinstall Fedora")?{g[1]}("I understand that YUTO OS will start instead of Fedora"):v)({h[5]})'),
            (v.start(), v.end(), f'(yutoVymena&&{v[3]}["os-name"].v.includes("Fedora")?{v[1]}.format({v[2]}("$0 will be set aside on the same disk and stay in the boot menu"),{v[3]}["os-name"].v):{v[0]})'),
            (z[0], z[0], f'yutoVymena={h[2]}().getButtonLabel?.()==={v[2]}("Reinstall Fedora"),')]
    for od, po, nove in sorted(nove_vety, reverse=True): js = js[:od] + nove + js[po:]
    for stare, nove in ANGLICKY.items():
        if f'"{stare}"' not in js: print(f"UPOZORNENIE: v inštalátore sa nenašla veta: {stare}", file=sys.stderr)
        js = js.replace(f'"{stare}"', f'"{nove}"')
    return js
def zlyhanie(js):
    """Keď inštalácia zlyhá, okno má povedať prečo. Pôvodné to bez internetu nepovie vôbec a s internetom pýta kľúč do Bugzilly Fedory, kde
    o YUTO OS nič nevedia; hlásenie tam preto neponúka ani ponuka vpravo hore."""
    o = re.search(r'return (?=\w+\?(\w+)\?((\w+)\.default\.createElement)\(\w+,\{buttons:(\w+),exception:\1,idPrefix:(\w+)\}\):\2\(\3\.default\.Fragment,null,\2\((\w+),null,\2\((\w+),null,[^;]+?\2\((\w+),null,\4\)\))', js)
    p = re.search(r'(\w+)=\(\{exception:\w+,idPrefix:\w+\}\)=>', js); m = re.search(r',\w+\.default\.createElement\(\w+,\{id:"about-modal-dropdown-item-report",[^{}]*\},\w+\("Report Issue"\)\)', js)
    if not (o and p and m): print("UPOZORNENIE: okno inštalátora o zlyhaní vyzerá inak ako doteraz, ostalo pôvodné a bez internetu nepovie dôvod.", file=sys.stderr); return js
    vyjimka, e, r, tlacidla, ident, telo, formular, pata = o.groups()
    nove = f'{vyjimka}?{e}({r}.default.Fragment,null,{e}({telo},null,{e}({formular},null,{e}({p[1]},{{exception:{vyjimka},idPrefix:{ident}}}))),{e}({pata},null,{tlacidla})):'
    for od, po, text in sorted([(o.end(), o.end(), nove), (m.start(), m.end(), "")], reverse=True): js = js[:od] + text + js[po:]
    return js

def slovencina(js):
    for k, v in VETY.items():
        nova = f'"{k}": [\n  null,\n  "{v}"\n ]'; js, n = re.subn(re.escape(f'"{k}": [') + r"\n  null,\n  \"[^\n]*\"\n \]", lambda m: nova, js)
        if not n: js = js.replace("cockpit.locale({\n", f"cockpit.locale({{\n {nova},\n", 1)
        if nova not in js: print(f"UPOZORNENIE: v inštalátore chýba slovenská veta: {v}", file=sys.stderr)
    return js

def web(priecinok):
    for meno, uprav in (("index.js.gz", stranka), ("po.sk.js.gz", slovencina)): p = priecinok / meno; p.write_bytes(gzip.compress(uprav(gzip.decompress(p.read_bytes()).decode()).encode(), mtime=0))

if __name__ == "__main__":
    import pyanaconda
    kod(Path(pyanaconda.__file__).parent, "/usr/lib/yuto/yuto/fedora.py"); web(Path("/usr/share/cockpit/anaconda-webui"))
    for subor in KOD: importlib.import_module("pyanaconda." + subor.removesuffix(".py").replace("/", "."))
