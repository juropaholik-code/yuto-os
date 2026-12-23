import re
import unittest
from pomoc import *  # noqa: F401,F403
from yuto import texty
from yuto import texty as t

class Texty(unittest.TestCase):
    def test_markdown_zmizne(self):
        self.assertEqual(t.bez_markdownu("## Hotovo\n\n**Rozvrh** má `nový` [odkaz](http://x)\n- jedna"), "Hotovo\nRozvrh má nový odkaz\njedna")
    def test_bloky_kodu_sa_vynechaju(self):
        self.assertEqual(t.bez_markdownu("Spusti:\n```bash\nrm -rf x\n```\nhotovo"), "Spusti:\nhotovo")
    def test_veta_je_prva_a_kratka(self):
        self.assertEqual(t.veta("Opravil som rozvrh. Potom som spustil testy."), "Opravil som rozvrh.")
        self.assertLessEqual(len(t.veta("slovo " * 90, 60)), 60); self.assertTrue(t.veta("slovo " * 90, 60).endswith("…"))
    def test_skratka_a_cislo_nekoncia_vetu(self):
        self.assertEqual(t.veta("Verzia 1.2 je napr. rýchlejšia. Koniec."), "Verzia 1.2 je napr. rýchlejšia.")
    def test_otazka_je_posledna(self):
        self.assertEqual(t.otazka("Hotovo. Chceš tmavú verziu? Alebo mám pridať aj tlač?"), "Alebo mám pridať aj tlač?")
        self.assertEqual(t.otazka("Všetko je hotové."), "")
    def test_otazka_uprostred_dlhej_odpovede_nie_je_cakanie(self):
        self.assertEqual(t.otazka("Prečo to padalo? Chýbala kontrola.\n\nOpravené, testy prešli."), "")
    def test_otazka_s_moznostami(self):
        self.assertEqual(t.otazka("Ktorú farbu chceš?\n\n1. fialovú\n2. zelenú"), "Ktorú farbu chceš?")
    def test_bezpecny_text(self):
        self.assertEqual(t.bezpecny("nainštaluj\x1b[31m\u202e tlačiareň\n\nteraz"), "nainštaluj[31m tlačiareň teraz")
    def test_prikaz_sa_nikdy_neskrati_a_riadiace_znaky_su_vidno(self):
        d = "x" * 5000
        self.assertIn(d, t.prikaz(["echo", d]))
        self.assertEqual(t.prikaz(["dnf", "install", "a b"]), "dnf install 'a b'")
        p = t.prikaz(["echo", "a\nb\x1b\u202ec"]); self.assertNotIn("\n", p); self.assertNotIn("\x1b", p); self.assertNotIn("\u202e", p); self.assertIn("\\n", p); self.assertIn("\\u202e", p)
    def test_sklonovanie(self):
        self.assertEqual([t.pocet(n, "práca", "práce", "prác") for n in (1, 2, 5, 0)], ["jedna práca", "dve práce", "päť prác", "žiadna práca"])
        self.assertEqual(t.pocet(23, "práca", "práce", "prác"), "23 prác")

class Povolenie(unittest.TestCase):
    """okno Povolenie číta správu tak, ako ju poskladá polkit: kto, projekt, dôvod, a všetko ďalšie je príkaz"""
    def okno(self, *a):
        d = texty.povolenie(*a); m = re.sub(r"\$\(([\w.]+)\)", lambda x: d[x[1]], d["polkit.message"]); kto, projekt, dovod, *prikaz = m.split("\n"); return kto, projekt, dovod, "\n".join(prikaz)
    def test_viacriadkova_zmena_sa_ukaze_cela(self):
        zm = "+ RUN dnf -y install tree\n- RUN dnf -y install gimp\n+ COPY zle.sh /usr/bin/"
        self.assertEqual(self.okno(True, "Strom priečinkov v termináli", zm, "Systém"), ("claude", "Systém", "Strom priečinkov v termináli", zm))
    def test_dovod_ani_projekt_nepodvrhnu_iny_prikaz(self):
        for zle in ("Zapne tlač\nsystemctl enable cups", "a\u2028b", "a\x0bb\x1ec", "$(yuto.prikaz)"):
            kto, projekt, dovod, prikaz = self.okno(True, zle, "rm -r /etc", zle); self.assertEqual((kto, prikaz), ("claude", "rm -r /etc")); self.assertEqual(len(dovod.splitlines()), 1); self.assertEqual(len(projekt.splitlines()), 1)
    def test_bez_projektu(self): self.assertEqual(self.okno(False, "Dôvod", "ls", ""), ("program", "", "Dôvod", "ls"))

if __name__ == "__main__": unittest.main()
