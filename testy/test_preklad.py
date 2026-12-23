"""Doplnená slovenčina: súbory .po, katalógy .mo a žiadosti o heslo."""
import contextlib, gettext, importlib.util, io, re, sys, tempfile, unittest
from pathlib import Path
ZDROJ = Path(__file__).resolve().parent.parent / "stavba"
_s = importlib.util.spec_from_file_location("preklad", ZDROJ / "preklad.py"); P = importlib.util.module_from_spec(_s); _s.loader.exec_module(P)
PO = '''msgid ""
msgstr "Language: sk\\n"

msgid "Open"
msgstr "Otvoriť"

msgctxt "menu"
msgid "Open"
msgstr "Otvoriť ponuku"

msgid "%d file"
msgid_plural "%d files"
msgstr[0] "%d súbor"
msgstr[1] "%d súbory"
msgstr[2] "%d súborov"

msgid "Line\\n\\"two\\""
msgstr "Riadok\\n"
"„dva“"

msgid "Untranslated"
msgstr ""
'''
def strom(kat): return gettext.GNUTranslations(io.BytesIO(P.zapis_mo(kat)))

class Katalog(unittest.TestCase):
    def test_precita_kontext_mnozne_cislo_aj_viac_riadkov(self):
        v = dict(P.nacitaj_po(PO)); self.assertEqual(v["Open"], ["Otvoriť"]); self.assertEqual(v["menu\4Open"], ["Otvoriť ponuku"])
        self.assertEqual(v["%d file\0%d files"], ["%d súbor", "%d súbory", "%d súborov"]); self.assertEqual(v['Line\n"two"'], ["Riadok\n„dva“"]); self.assertNotIn("Untranslated", v)
    def test_novy_katalog_precita_gettext(self):
        k = {}; self.assertEqual(P.dopln(k, P.nacitaj_po(PO)), 4); t = strom(k)
        self.assertEqual(t.gettext("Open"), "Otvoriť"); self.assertEqual(t.pgettext("menu", "Open"), "Otvoriť ponuku")
        self.assertEqual([t.ngettext("%d file", "%d files", n) for n in (1, 3, 5, 0)], ["%d súbor", "%d súbory", "%d súborov", "%d súborov"])
    def test_preklad_z_fedory_ma_prednost(self):
        k = {b"": P.HLAVICKA.encode(), "Open".encode(): "Otvor".encode()}; P.dopln(k, P.nacitaj_po(PO)); self.assertEqual(strom(k).gettext("Open"), "Otvor")
    def test_oprava_nahradi_aj_preklad_z_fedory(self):
        k = {b"": P.HLAVICKA.encode(), b"Open": "Otvor".encode()}; self.assertEqual(P.dopln(k, [("Open", ["Otvoriť"])], prepis=True), 1); self.assertEqual(strom(k).gettext("Open"), "Otvoriť"); self.assertEqual(P.dopln(k, [("Open", ["Otvoriť"])], prepis=True), 0)
    def test_mnozne_cislo_podla_poradia_v_katalogu(self):
        k = {b"": b"Content-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=3; plural=(n==1) ? 1 : (n>=2 && n<=4) ? 2 : 0;\n"}; P.dopln(k, P.nacitaj_po(PO)); t = strom(k)
        self.assertEqual([t.ngettext("%d file", "%d files", n) for n in (1, 3, 5)], ["%d súbor", "%d súbory", "%d súborov"])
    def test_katalog_je_zoradeny_a_vrati_sa_rovnaky(self):
        k = {}; P.dopln(k, P.nacitaj_po(PO)); self.assertEqual(P.nacitaj_mo(P.zapis_mo(k)), k)

class Hesla(unittest.TestCase):
    X = '''<policyconfig>
  <action id="a"><description>Install</description>
    <message>Authentication is required to install software</message>
    <message xml:lang="de">Legitimierung</message>
  </action>
  <action id="b">
    <message>Authentication is required to install software</message>
    <message xml:lang="sk">Už preložené</message>
  </action>
  <action id="c"><message>Other &amp; more</message></action>
</policyconfig>'''
    def test_doplni_len_co_chyba(self):
        x, n = P.pravidla(self.X, [("Authentication is required to install software", ["Heslo & inštalácia"]), ("Other & more", ["Iné"])])
        self.assertEqual(n, 2); self.assertEqual(x.count('xml:lang="sk"'), 3); self.assertIn("Heslo &amp; inštalácia", x); self.assertIn("Už preložené", x)
        import xml.etree.ElementTree as E; self.assertEqual(len(E.fromstring(x).findall(".//message")), 7)
    def test_druhy_raz_uz_nic_nemeni(self):
        v = [("Authentication is required to install software", ["Heslo"])]; x, _ = P.pravidla(self.X, v); self.assertEqual(P.pravidla(x, v), (x, 0))
    G = '<policyconfig>\n <action id="g">\n  <description gettext-domain="systemd">Time</description>\n  <message gettext-domain="systemd">Set \'$(x)\' &amp; time.</message>\n </action>\n <action id="h"><message gettext-domain="iné">Set time.</message></action>\n</policyconfig>'
    def test_polkit_z_katalogu_necita_preto_ide_text_do_pravidiel(self):
        k = lambda d: {"Set '$(x)' & time.": "Čas „$(x)“ & hodiny."} if d == "systemd" else {}
        x, n = P.pravidla(self.G, [], k); self.assertEqual(n, 1); self.assertIn('<message xml:lang="sk">Čas „$(x)“ &amp; hodiny.</message>', x); self.assertIn('<message gettext-domain="systemd">Set', x); self.assertEqual(P.pravidla(x, [], k), (x, 0))
    def test_cely_priechod_doplni_katalog_aj_pravidla(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); po, a = t / "po", t / "usr/share/polkit-1/actions"; po.mkdir(); a.mkdir(parents=True); (a / "s.policy").write_text(self.G)
            (po / "opravy").mkdir(); (po / "opravy/systemd.po").write_text('msgid "Zle"\nmsgstr "Dobre"\n'); (po / "polkit.po").write_text('msgid "Set time."\nmsgstr "Nastav čas."\n'); (po / "systemd.po").write_text('msgid "Set \'$(x)\' & time."\nmsgstr "Čas „$(x)“."\n')
            with contextlib.redirect_stdout(io.StringIO()) as v: P.main(["", str(po), str(t)])
            x = (a / "s.policy").read_text(); self.assertIn('xml:lang="sk">Čas „$(x)“.<', x); self.assertIn('xml:lang="sk">Nastav čas.<', x); self.assertEqual(P.nacitaj_mo((t / P.SK / "systemd.mo").read_bytes())[b"Zle"], b"Dobre"); self.assertIn("v žiadostiach o heslo 2", v.getvalue())

class Vety(unittest.TestCase):
    """samotné preklady: nesmie sa stratiť nič, čo program do vety dosádza"""
    def test_kazdy_preklad_ma_svoje_miesta(self):
        subory = sorted((ZDROJ / "preklad").rglob("*.po")); self.assertGreater(len(subory), 20)
        for f in subory:
            for k, v in P.nacitaj_po(f.read_text()):
                a = k.split("\0")[0].split("\4")[-1]
                for i, t in enumerate(v):
                    with self.subTest(f.name, veta=a):
                        zn = lambda s: sorted(re.findall(r"%(?:\d\$)?-?\d*l?[a-zA-Z]|\{\}|\$\([\w.]+\)", s.replace("%%", "")))
                        if len(v) == 1 or i: self.assertEqual(zn(k.split("\0")[-1].split("\4")[-1]), zn(t))
                        self.assertEqual(re.findall(r"</?[a-z]+[^>]*>", a), re.findall(r"</?[a-z]+[^>]*>", t)); self.assertEqual(a[-1:] == "…", t[-1:] == "…"); self.assertEqual(a[-1:] == " ", t[-1:] == " "); self.assertEqual(a[-1:] == ":", t[-1:] == ":")
                        self.assertEqual(bool(re.search(r"(?<!\w)_\w|\w_\w", a)) and "%_" not in a, bool(re.search(r"(?<!\w)_\w|\w_\w", t)))
                        holy = re.sub(r"<[^>]*>", "", t); self.assertNotRegex(holy, r"[\"“”](?=\w)", "slovenské úvodzovky sú „takéto“"); self.assertTrue("  " not in holy or "  " in a)

if __name__ == "__main__": unittest.main()
