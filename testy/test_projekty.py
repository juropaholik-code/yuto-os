import tempfile
import unittest
from pathlib import Path
from pomoc import *  # noqa: F401,F403
from yuto.projekty import Projekty, ZlyNazov

class Zalozka(unittest.TestCase):
    """Projekty v bočnom paneli Súborov"""
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.dom = Path(self.d.name); self.p = Projekty(self.dom, self.dom / "Moje Projekty"); self.f = self.dom / ".config/gtk-3.0/bookmarks"
        self.u = f"file://{self.dom}/Moje%20Projekty"
    def tearDown(self): self.d.cleanup()
    def uloz(self, *r): self.f.parent.mkdir(parents=True, exist_ok=True); self.f.write_text("".join(x + "\n" for x in r))
    def riadky(self): return self.f.read_text().splitlines()
    def test_prida_navrch(self): self.uloz("file:///a", "file:///b Béčko"); self.assertTrue(self.p.zalozka()); self.assertEqual(self.riadky(), [self.u, "file:///a", "file:///b Béčko"])
    def test_zrusena_sa_nevrati(self): self.uloz("file:///a"); self.p.zalozka(); self.uloz("file:///a"); self.assertFalse(self.p.zalozka()); self.assertEqual(self.riadky(), ["file:///a"])
    def test_uz_tam_je(self): self.uloz("file:///a", self.u + " Práca"); self.assertFalse(self.p.zalozka()); self.assertEqual(self.riadky(), ["file:///a", self.u + " Práca"])
    def test_pocka_kym_zoznam_vznikne(self): self.assertFalse(self.p.zalozka()); self.assertFalse(self.f.exists()); self.uloz("file:///a"); self.assertTrue(self.p.zalozka())

class P(unittest.TestCase):
    def setUp(self): self.d = tempfile.TemporaryDirectory(); self.dom = Path(self.d.name); self.p = Projekty(self.dom, self.dom / "Projekty")
    def tearDown(self): self.d.cleanup()
    def test_patri_do_projektu(self):
        k = self.dom / "Projekty"
        for cesta, n in ((k / "Rozvrh", "Rozvrh"), (k / "Rozvrh/a/b", "Rozvrh"), (k / "System", "Systém"), (self.dom, "Domov"), (self.dom / "Stiahnuté/x", "x"), (k, "Projekty")): self.assertEqual(self.p.nazov(str(cesta)), n)
    def test_novy_a_zoznam(self):
        c = self.p.novy("Môj web"); self.assertTrue(c.is_dir()); self.assertIn("Môj web", [x["nazov"] for x in self.p.zoznam()]); self.assertEqual(self.p.zoznam()[0]["nazov"], "Domov"); (self.dom / "Projekty/.skryty").mkdir(); self.assertNotIn(".skryty", [x["nazov"] for x in self.p.zoznam()])
    def test_zly_nazov(self):
        for n in ("", "  ", "../x", "a/b", ".skryty", "x" * 200, "a\nb", "a\0b"):
            with self.assertRaises(ZlyNazov, msg=repr(n)): self.p.novy(n)
    def test_existujuci_sa_len_otvori(self): a = self.p.novy("X"); (a / "f").write_text("1"); self.assertEqual(self.p.novy("X"), a); self.assertEqual((a / "f").read_text(), "1")
    def test_otvorene_karty(self):
        self.p.novy("A"); self.p.novy("B"); self.assertEqual(self.p.karty(), ["Domov"]); self.p.otvor("A"); self.p.otvor("B"); self.p.otvor("A"); self.assertEqual(self.p.karty(), ["Domov", "A", "B"])
        self.p.zavri("A"); self.p.zavri("Domov"); self.assertEqual(self.p.karty(), ["Domov", "B"]); q = Projekty(self.dom, self.dom / "Projekty"); self.assertEqual(q.karty(), ["Domov", "B"])
        import shutil; shutil.rmtree(self.dom / "Projekty/B"); self.assertEqual(q.karty(), ["Domov"])
    def test_poskodeny_subor_kariet(self): self.p.subor.parent.mkdir(parents=True); self.p.subor.write_text("{nie json"); self.assertEqual(self.p.karty(), ["Domov"])
    def test_cesta(self): self.p.novy("A"); self.assertEqual(self.p.cesta("A"), self.dom / "Projekty/A"); self.assertEqual(self.p.cesta("Domov"), self.dom); self.assertIsNone(self.p.cesta("neexistuje")); self.assertIsNone(self.p.cesta("../.."))
if __name__ == "__main__": unittest.main()
