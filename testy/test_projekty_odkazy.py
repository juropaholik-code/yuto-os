import os
import tempfile
import unittest
from pathlib import Path
from pomoc import *
from yuto.projekty import Projekty

class Odkazy(unittest.TestCase):
    """/home je v YUTO OS odkaz na /var/home a priečinok projektov môže byť odkaz na iný disk"""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); k = Path(self.t.name).resolve(); (k / "var/home/ty").mkdir(parents=True); (k / "disk/projekty/Rozvrh/src").mkdir(parents=True)
        (k / "home").symlink_to(k / "var/home"); (k / "var/home/ty/Projekty").symlink_to(k / "disk/projekty"); self.k = k; self.p = Projekty(k / "var/home/ty")
    def tearDown(self): self.t.cleanup()
    def test_cez_home(self): self.assertEqual(self.p.nazov(str(self.k / "home/ty/Projekty/Rozvrh/src")), "Rozvrh")
    def test_na_inom_disku(self): self.assertEqual(self.p.nazov(str(self.k / "disk/projekty/Rozvrh/src")), "Rozvrh")
    def test_domov(self): self.assertEqual(self.p.nazov(str(self.k / "home/ty")), "Domov")
    def test_zmazany_priecinok(self): self.assertEqual(self.p.nazov(str(self.k / "disk/projekty/Rozvrh/uz-nie-je")), "Rozvrh")

class SystemovyProjekt(unittest.TestCase):
    """projekt Systém vznikne raz; kto ho zmaže alebo zmení, tomu sa nevráti"""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); k = Path(self.t.name); (k / "vzor").mkdir(); (k / "vzor/Containerfile").write_text("FROM x\n"); (k / "vzor/CLAUDE.md").write_text("ahoj\n"); (k / "ty").mkdir(); self.k = k; self.p = Projekty(k / "ty")
    def tearDown(self): self.t.cleanup()
    def test_vznikne_raz(self):
        self.assertTrue(self.p.zaloz_system(self.k / "vzor")); c = self.p.koren / "System"; self.assertEqual((c / "Containerfile").read_text(), "FROM x\n"); self.assertTrue((c / "CLAUDE.md").exists())
        c.rename(self.k / "odlozene"); self.assertFalse(self.p.zaloz_system(self.k / "vzor")); self.assertFalse(c.exists())
    def test_neprepise(self):
        c = self.p.koren / "System"; c.mkdir(parents=True); (c / "Containerfile").write_text("moje"); self.p.zaloz_system(self.k / "vzor"); self.assertEqual((c / "Containerfile").read_text(), "moje")
    def test_bez_vzoru(self): self.assertFalse(self.p.zaloz_system(self.k / "nie-je"))

if __name__ == "__main__": unittest.main()
