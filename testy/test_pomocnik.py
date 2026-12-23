"""Pomocník: stránky sú platné, odkazy niekam vedú a je v nich všetko, na čo odkazujú aplikácie."""
import importlib.util, re, unittest
import xml.etree.ElementTree as E
from pathlib import Path
ZDROJ = Path(__file__).resolve().parent.parent
_s = importlib.util.spec_from_file_location("pomocnik", ZDROJ / "stavba/pomocnik.py"); P = importlib.util.module_from_spec(_s); _s.loader.exec_module(P)
N = "{http://projectmallard.org/1.0/}"
# strings gnome-control-center nautilus gnome-disks gnome-contacts | grep help:gnome-help (GNOME 51)
ODKAZY = "a11y accounts bluetooth color color-howtoimport color-whyimportant contacts disk files files-templates keyboard look-background media mouse net net-wireless power prefs prefs-display prefs-sharing printing privacy privacy-location privacy-screen-lock shell-notifications shell-wellbeing wacom wacom-tablet-unknown".split()

def nacitaj(jazyk): return {k: E.fromstring(v.encode()) for k, v in P.stranky((ZDROJ / f"stavba/pomocnik{'' if jazyk == 'sk' else '.' + jazyk}.md").read_text(encoding="utf-8"), jazyk).items()}

class Stranky(unittest.TestCase):
    JAZYK = "sk"
    def setUp(self): self.s = nacitaj(self.JAZYK)
    def test_kazda_ma_nazov_popis_a_miesto(self):
        oddiely = {x.get("id") for x in self.s["index"].iter(N + "section")}; self.assertEqual(len(oddiely), 3)
        for k, e in self.s.items():
            with self.subTest(k):
                self.assertTrue(e.find(N + "title").text); self.assertTrue(e.find(f"{N}info/{N}desc").text); self.assertEqual(e.get("id"), k); self.assertEqual(e.get("{http://www.w3.org/XML/1998/namespace}lang"), self.JAZYK)
                if k != "index": self.assertIn(e.find(f"{N}info/{N}link").get("xref").removeprefix("index#"), oddiely); self.assertGreater(len(list(e)), 2)
    def test_odkazy_vedu_na_stranky(self):
        for k, e in self.s.items():
            for l in e.iter(N + "link"):
                if l.get("xref"): self.assertIn(l.get("xref").split("#")[0], self.s, k)
    def test_je_v_nom_vsetko_na_co_odkazuju_aplikacie(self): self.assertEqual([x for x in ODKAZY if x not in self.s], [])
    def test_nezostali_znacky(self):
        for k, e in self.s.items(): self.assertNotRegex("".join(e.itertext()), r"\*\*|\[\[|`|\]\(", k)
    def test_klavesy(self):
        self.assertEqual(P.veta("[Super]+[Esc] a [Enter]"), "<keyseq><key>Super</key><key>Esc</key></keyseq> a <key>Enter</key>"); self.assertEqual(P.veta("[a](https://b.sk)"), '<link href="https://b.sk">a</link>')

class PoAnglicky(Stranky):
    JAZYK = "en"
    def test_nic_nechyba_oproti_slovenskemu(self):
        """tie isté stránky v tom istom poradí, v každej rovnako veľa krokov, tie isté odkazy, príkazy a klávesy"""
        sk = nacitaj("sk"); self.assertEqual(list(self.s), list(sk)); klaves = {"medzerník": "Space"}; prikaz = {"yuto pomoc": "yuto help", "yuto fedora zmaz": "yuto fedora delete", "sudo naspat-na-fedoru": "sudo back-to-fedora", "~/Projekty": "~/Projects", "~/Projekty/System": "~/Projects/System"}
        for k, e in self.s.items():
            with self.subTest(k):
                for z in ("item", "tr", "p", "section"): self.assertEqual(len(list(e.iter(N + z))), len(list(sk[k].iter(N + z))), z)
                odkazy = lambda x: sorted(l.get("xref") or l.get("href") for l in x.iter(N + "link")); self.assertEqual(odkazy(e), odkazy(sk[k]))
                self.assertEqual([x.text for x in e.iter(N + "key")], [klaves.get(x.text, x.text) for x in sk[k].iter(N + "key")])
                if k != "fedora": self.assertEqual([x.text for x in e.iter(N + "cmd")], [prikaz.get(x.text, x.text) for x in sk[k].iter(N + "cmd")])
                self.assertNotRegex("".join(e.itertext()), "[áäčďéíľĺňóôŕšťúýž]")

class Vzhlad(unittest.TestCase):
    X = '<xsl:stylesheet xmlns:xsl="http://www.w3.org/1999/XSL/Transform" version="1.0"><xsl:template name="html.css.custom"><xsl:text>h1 { }</xsl:text></xsl:template><xsl:template name="html.css.custom.x"/></xsl:stylesheet>'
    F = {"den": {"paper": "#FFFDF9", "ink": "#221B28"}, "noc": {"paper": "#1F1926", "ink": "#F3ECDF"}}
    def test_sablona_ostane_platna_a_druhy_raz_sa_nemeni(self):
        x = P.vzhlad(self.X, self.F, (ZDROJ / "stavba/pomocnik.css").read_text()); t = E.fromstring(x)[0]; self.assertIn("--paper: #1F1926", x); self.assertIn("var(--paper)", x); self.assertEqual(len(t), 3); self.assertEqual(P.vzhlad(x, self.F, "iné"), x)
    def test_ina_sablona_nahlas_zlyha(self):
        with self.assertRaises(AssertionError): P.vzhlad("<x/>", self.F, "")
    def test_kazda_farba_je_v_palete(self):
        import sys; sys.path.insert(0, str(ZDROJ / "vzhlad"))
        try: import farby
        finally: sys.path.pop(0)
        for f in re.findall(r"var\(--(\w+)\)", (ZDROJ / "stavba/pomocnik.css").read_text()): self.assertIn(f, farby.DEN); self.assertIn(f, farby.NOC)

if __name__ == "__main__": unittest.main()
