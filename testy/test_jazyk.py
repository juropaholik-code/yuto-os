"""Dve reči: slovník je úplný, jazyk sa všade vyberie rovnako a aplikácie, príkaz, lišta aj spúšťače hovoria tou istou."""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
import xml.etree.ElementTree as E
from pathlib import Path
import pomoc
import texty_jazyka as T
from yuto import fedora as F, jazyk as J, prikaz
S = json.loads((pomoc.KOREN / "system/usr/share/yuto/jazyk/en.json").read_text(encoding="utf-8"))
LISTA = pomoc.KOREN / "system/usr/share/gnome-shell/extensions/yuto@yuto.os/jazyk.js"; FEDORA = pomoc.KOREN / "system/usr/lib/yuto/yuto/fedora.py"
REC = ("YUTO_JAZYK", "LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")

def prostredie(**p): return {**{k: v for k, v in os.environ.items() if k not in REC}, "PYTHONPATH": str(pomoc.KOREN / "system/usr/lib/yuto"), **p}
def anglicky(kod):
    """spustí kúsok Pythonu tak, ako beží v anglickom systéme; vráti, čo vypísal"""
    r = subprocess.run([sys.executable, "-c", kod], env=prostredie(LANG="en_US.UTF-8"), capture_output=True, text=True)
    if r.returncode: raise AssertionError(r.stderr)
    return r.stdout

class Slovnik(unittest.TestCase):
    def test_nic_nechyba_ani_nezvysuje(self):
        v = T.vsetky(); self.assertGreater(len(v), 500)
        self.assertEqual([(c, x) for c, x in sorted(v) if x not in S.get(c, {}) and x not in S[""]], [])
        pouzite = {(c if x in S.get(c, {}) else "", x) for c, x in v}; self.assertEqual([(c, x) for c in S for x in S[c] if (c, x) not in pouzite], [])
    def miesta(self, sk, en):
        """„{}“ sedia počtom; očíslované smú zmeniť poradie alebo vynechať slovo, ktoré angličtina netreba"""
        a, b = (re.findall(r"\{([^{}]*)\}", x) for x in (sk, en))
        if any(b): self.assertLessEqual({int(x.partition(":")[0]) for x in b}, set(range(len(a))), en)
        else: self.assertEqual(len(a), len(b), en)
    def test_preklad_ma_vsetko_co_original(self):
        for c in S:
            for sk, en in S[c].items():
                with self.subTest(sk):
                    self.assertTrue(en.strip()); self.assertIsNone(T.SK.search(en), en); self.miesta(sk, en)
                    self.assertEqual(en.count("|"), 1 if sk.count("|") == 2 else sk.count("|")); self.assertEqual((sk[:1].isspace(), sk[-1:].isspace()), (en[:1].isspace(), en[-1:].isspace()))
    def test_prikazy_v_navodoch_naozaj_existuju(self):
        """kto si prečíta „run yuto update“, ten príkaz musí aj mať"""
        for c in S:
            for sk, en in S[c].items():
                for t, mena in ((sk, set(prikaz.PRIKAZY) | {"pomoc"}), (en, set(prikaz.ANGLICKY) | {"fedora"})):
                    for m in re.findall(r"\byuto ([a-z]{3,})", t): self.assertIn(m, mena, t)

class Vyber(unittest.TestCase):
    P = [({"LANG": "sk_SK.UTF-8"}, "sk"), ({"LANG": "en_US.UTF-8"}, "en"), ({"LANG": "de_DE.UTF-8"}, "en"), ({"LANG": "skr_PK.UTF-8"}, "en"), ({}, "en"), ({"LANG": "C.UTF-8"}, "en"), ({"LANG": "en_US.UTF-8", "LANGUAGE": "sk:en"}, "sk"),
         ({"LANG": "sk_SK.UTF-8", "LANGUAGE": "en_GB:en"}, "en"), ({"LANG": "en_US.UTF-8", "LC_MESSAGES": "sk_SK.UTF-8"}, "sk"), ({"LANG": "sk_SK.UTF-8", "LC_ALL": "C"}, "en"), ({"LANG": "en_US.UTF-8", "YUTO_JAZYK": "sk"}, "sk")]
    def test_aplikacie_a_odlozena_fedora(self):
        for p, r in [*self.P, ({"LANG": "C", "LANGUAGE": "sk"}, "en")]:
            with self.subTest(p): self.assertEqual(J.zisti(p), r); self.assertEqual(F.vrav("sk", "en", p), r)
    def test_navrat_do_fedory_pozna_obe_mena(self):
        """príkaz v odloženej Fedore si musí vystačiť sám, bez slovníka aj bez zvyšku YUTO OS"""
        with tempfile.TemporaryDirectory() as d:
            for meno in (F.PRIKAZ, F.ALIAS):
                p = Path(d) / Path(meno).name; shutil.copyfile(FEDORA, p)
                for lang, veta in (("sk_SK.UTF-8", "Na toto treba práva správcu."), ("en_US.UTF-8", "This needs admin rights.")):
                    r = subprocess.run([sys.executable, "-I", p], env=prostredie(LANG=lang), capture_output=True, text=True, cwd=d); self.assertEqual((r.returncode, r.stderr.strip(), r.stdout), (1, veta, ""))

class Anglicky(unittest.TestCase):
    """to isté, čo skúšajú ostatné testy po slovensky"""
    def test_tvary_a_spravy_sluzby(self):
        o = json.loads(anglicky("""import json
from yuto import texty; from yuto.jazyk import JAZYK, prijate, tvar
print(json.dumps([JAZYK, [tvar(n, "práca", "práce", "prác") for n in (0, 1, 2, 5)], prijate(""), prijate("Neznáma veta."), prijate("Prvá inštalácia")]))"""))
        self.assertEqual(o, ["en", ["tasks", "task", "tasks", "tasks"], "", "Neznáma veta.", "First install"])
    def test_kazda_sprava_sluzby_sa_prelozi_aj_vyplnena(self):
        v = {sk: sk.replace("{}", "7") for sk in S["spravca"]}; o = json.loads(anglicky(f"import json; from yuto.jazyk import prijate; print(json.dumps({{k: prijate(x) for k, x in json.loads({json.dumps(json.dumps(v))}).items()}}))"))
        for sk, en in o.items(): self.assertIsNone(T.SK.search(en), sk); self.assertNotIn("{", en); self.assertEqual(en.count("7"), S["spravca"][sk].count("{") + S["spravca"][sk].count("7"), sk)
    def test_prikaz(self):
        o = anglicky("""import json, sys
from yuto import prikaz
sys.stderr = sys.stdout
verzie = {"verzie": [{"verzia": 1, "cas": 0, "popis": "Prvá inštalácia", "teraz": True, "dalsia": False, "stav": "pripravena"}], "stavia": 0}
prikaz.volaj = lambda kam, metoda, *a, **k: {"Verzie": (json.dumps(verzie),), "Get": (json.dumps({"zhrnutie": "", "prace": []}),), "Zadaj": ("ok", "")}.get(metoda, ())
for a in (["help"], ["pomoc"], [], ["status"], ["versions"], ["rollback", "1"], ["rollback"], ["task", "fix it"], ["task"], ["admin"], ["pause"], ["resume"], ["fedora", "x"], ["nonsense"], ["journal", "2000-01-01"]): print(">", *a, prikaz.main(a))""")
        self.assertIsNone(T.SK.search(o), o); self.assertEqual(o.count("what is going on right now"), 3); self.assertRegex(o, "First install +← now\n(.*\n)?> versions 0"); self.assertIn("> rollback 1 0", o); self.assertIn("> rollback 2", o); self.assertIn("> task fix it 0", o); self.assertIn("> nonsense 2", o)
    def test_kedy_sa_obnovi_limit(self):
        """cudzinec dostane čas v tej istej podobe, v akej ho Claude povedal"""
        self.assertEqual(anglicky("from yuto import texty\nfor t in ('resets 3pm', 'resets 12:30am', 'reset at 9:05am', 'resets Dec 24'): print(texty.vypadok('rate_limit', t))").splitlines(),
            ["The account limit is used up. It resets at 3:00 PM.", "The account limit is used up. It resets at 12:30 AM.", "The account limit is used up. It resets at 9:05 AM.", "The account limit is used up."])
    def test_hlavicka_suboru_so_vzhladom(self):
        """v domovskom priečinku človeka stojí, kto súbor spravuje a ako to vypnúť"""
        with tempfile.TemporaryDirectory() as d:
            z = Path(d) / "gtk/gtk4.css"; z.parent.mkdir(); z.write_bytes((pomoc.KOREN / "vzhlad/hotove/usr/share/yuto/gtk/gtk4.css").read_bytes()); anglicky(f"from yuto import vzhlad; vzhlad.gtk4({d!r}, {d!r})")
            en, sk = ((Path(d) / x).read_text(encoding="utf-8").partition("\n") for x in (".config/gtk-4.0/gtk.css", "gtk/gtk4.css")); self.assertEqual(en[0], "/* YUTO OS: the system manages this file. Delete the first line and the system stops overwriting it. */"); self.assertEqual(en[2], sk[2])
    def test_kazdy_prikaz_ma_anglicke_meno(self):
        self.assertEqual(set(prikaz.ANGLICKY.values()) - {"pomoc", "verzia"}, set(prikaz.PRIKAZY) - {"fedora"}); self.assertFalse(set(prikaz.ANGLICKY) & set(prikaz.PRIKAZY))

@unittest.skipUnless(shutil.which("gjs"), "nie je gjs")
class Lista(unittest.TestCase):
    """lišta má vlastný kód na to isté; musí povedať presne to, čo aplikácie"""
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name); s = LISTA.read_text(encoding="utf-8"); cesta = "/usr/share/yuto/jazyk/en.json"; self.assertEqual(s.count(cesta), 1)
        (self.d / "jazyk.js").write_text(s.replace(cesta, str(pomoc.KOREN / "system" / cesta[1:])), encoding="utf-8")
    def gjs(self, kod, **p):
        (self.d / "skuska.js").write_text("import {JAZYK, preklad, prijate, tvar} from './jazyk.js';\n" + kod, encoding="utf-8")
        r = subprocess.run(["gjs", "-m", self.d / "skuska.js"], env=prostredie(**p), capture_output=True, text=True); self.assertEqual((r.returncode, r.stderr), (0, "")); return r.stdout.strip()
    def test_vyber(self):
        for p, r in Vyber.P:
            with self.subTest(p): self.assertEqual(self.gjs("print(JAZYK)", **p), r)
    def test_rovnako_ako_aplikacie(self):
        casti = [[c, sk] for c in S for sk in S[c] if ":02}" not in S[c][sk]]; spravy = [x.replace("{}", "Web", 1).replace("{}", "3") for x in S["spravca"]] + ["Neznáma veta.", ""]
        (self.d / "vstup.json").write_text(json.dumps([casti, spravy]), encoding="utf-8")
        js = self.gjs(f"""import GLib from 'gi://GLib';
const [casti, spravy] = JSON.parse(new TextDecoder().decode(GLib.file_get_contents('{self.d}/vstup.json')[1]));
print(JSON.stringify([casti.map(([c, t]) => preklad(c)(t)), casti.map(([c, t]) => preklad(c)(t, 'a', 'b', 'c', 'd', 'e', 'f')), spravy.map(prijate), [0, 1, 2, 4, 5, 21].map(n => tvar(n, 'práca', 'práce', 'prác'))]));""", LANG="en_US.UTF-8")
        py = anglicky(f"""import json
from yuto.jazyk import preklad, prijate, tvar
casti, spravy = json.load(open({str(self.d / 'vstup.json')!r}))
def vypln(c, t): return preklad(c)(t, *"abcdef") if "{{" in preklad(c)(t) else preklad(c)(t)
print(json.dumps([[preklad(c)(t) for c, t in casti], [vypln(c, t) for c, t in casti], [prijate(x) for x in spravy], [tvar(n, "práca", "práce", "prác") for n in (0, 1, 2, 4, 5, 21)]]))""")
        self.assertEqual(json.loads(js), json.loads(py))
    def test_po_slovensky_sa_nic_nemeni(self): self.assertEqual(self.gjs("print(JSON.stringify([preklad('tah')('Pokračovať'), prijate('Prvá inštalácia'), ...[1, 2, 5].map(n => tvar(n, 'práca', 'práce', 'prác'))]))", LANG="sk_SK.UTF-8"), '["Pokračovať","Prvá inštalácia","práca","práce","prác"]')

class Subory(unittest.TestCase):
    """spúšťače, otázky na heslo a druhy súborov: základ je anglický, slovenčina je preklad vedľa neho"""
    def test_spustace(self):
        s = [p for d in ("system", "nazivo") for p in sorted((pomoc.KOREN / d).rglob("*.desktop"))]; self.assertGreater(len(s), 8)
        for p in s:
            r = p.read_text(encoding="utf-8").splitlines()
            for i, x in enumerate(r):
                if (m := re.match(r"(Name|GenericName|Comment|Keywords)=(.*)", x)) and m[2] != "YUTO OS":
                    with self.subTest(f"{p.name}: {x}"): self.assertIsNone(T.SK.search(m[2])); self.assertTrue(r[i + 1].startswith(f"{m[1]}[sk]="))
    def test_otazky_a_druhy_suborov(self):
        xml = "{http://www.w3.org/XML/1998/namespace}lang"
        for p, znacky in ((pomoc.KOREN / "system/usr/share/polkit-1/actions/os.yuto.System.policy", ("description", "message")), (pomoc.KOREN / "system/usr/share/mime/packages/yuto-kod.xml", ("{http://www.freedesktop.org/standards/shared-mime-info}comment",))):
            for rodic in E.parse(p).getroot():
                for z in znacky:
                    if not (v := rodic.findall(z)): continue
                    with self.subTest(rodic.attrib): self.assertEqual([x.get(xml) for x in v], [None, "sk"]); self.assertIsNone(T.SK.search(v[0].text)); self.assertNotEqual(v[0].text, v[1].text)

if __name__ == "__main__": unittest.main()
