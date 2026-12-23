import os
import unittest
from pomoc import *
from yuto import rozkaz

class Terminal(unittest.TestCase):
    def test_priecinok_a_prikaz(self):
        r = rozkaz.precitaj(["--working-directory=/tmp/a b", "-e", "claude", "--", "sprav -e toto"])
        self.assertEqual((r.cwd, r.argv), ("/tmp/a b", ["claude", "--", "sprav -e toto"]))
    def test_priecinok_zvlast(self):
        self.assertEqual(rozkaz.precitaj(["-w", "/tmp", "--tab"]).cwd, "/tmp")
    def test_bez_prikazu(self):
        r = rozkaz.precitaj([]); self.assertEqual((r.cwd, r.argv, r.karta, r.drz), ("", [], False, False))
    def test_dve_pomlcky(self): self.assertEqual(rozkaz.precitaj(["--", "htop"]).argv, ["htop"])
    def test_titulok_a_drzanie(self):
        r = rozkaz.precitaj(["--title=Moje", "--hold", "-e", "ls"]); self.assertEqual((r.titulok, r.drz), ("Moje", True))
    def test_neznama_volba(self):
        with self.assertRaises(ValueError): rozkaz.precitaj(["--nieco"])
    def test_prazdny_prikaz(self):
        with self.assertRaises(ValueError): rozkaz.precitaj(["-e"])
    def test_relativny_priecinok(self): self.assertEqual(rozkaz.priecinok("b", "/a"), "/a/b")
    def test_priecinok_uri(self): self.assertEqual(rozkaz.priecinok("file:///a%20b", "/x"), "/a b")
    def test_skratena_cesta(self):
        self.assertEqual(rozkaz.skratena("/home/ty/Projekty/rozvrh", "/home/ty"), "~/Projekty/rozvrh")
        self.assertEqual(rozkaz.skratena("/home/ty", "/home/ty"), "~"); self.assertEqual(rozkaz.skratena("/home/tyrion", "/home/ty"), "/home/tyrion")
    def test_skratena_cez_home(self): self.assertEqual(rozkaz.skratena("/home/ty/a", "/var/home/ty"), "~/a")
    def test_vlozene_subory(self): self.assertEqual(rozkaz.uvodzovky(["/a/b c.png", "/x/it's"]), "'/a/b c.png' '/x/it'\"'\"'s' ")
    def test_pripojena_praca(self):
        self.assertEqual(rozkaz.pripojena(["claude", "attach", "ab12cd34"]), "ab12cd34"); self.assertEqual(rozkaz.pripojena(["claude"]), "")
    def test_odkaz_smie(self):
        for u in ("https://a.sk/x", "http://localhost:5173", "mailto:a@b.sk"): self.assertTrue(rozkaz.smie(u), u)
        for u in ("javascript:alert(1)", "file:///etc/passwd", "ssh://x", "", "https://\n"): self.assertFalse(rozkaz.smie(u), u)

class Zaciatok(unittest.TestCase):
    """kto terminálu nepovie kam, začne v projekte, na ktorého ploche je"""
    def kde(self, c="", odkial="/usr", projekt="/tmp"): return rozkaz.zaciatok(c, odkial, "/usr", lambda: projekt)
    def test_v_projekte(self): self.assertEqual(self.kde(), "/tmp"); self.assertEqual(self.kde(odkial=""), "/tmp")
    def test_na_domove(self): self.assertEqual(self.kde(projekt=""), "/usr")
    def test_zadany_priecinok_ma_prednost(self): self.assertEqual(self.kde(c="/etc"), "/etc"); self.assertEqual(self.kde(c="lib"), "/usr/lib"); self.assertEqual(self.kde(c="~"), os.path.expanduser("~"))
    def test_z_ineho_priecinka(self): self.assertEqual(self.kde(odkial="/etc"), "/etc")
    def test_zmazany_projekt(self): self.assertEqual(self.kde(projekt="/nie/je/tu"), "/usr")
    def test_prostredia_sa_nepyta_zbytocne(self): self.assertEqual(rozkaz.zaciatok("/etc", "/usr", "/usr", None), "/etc")

class Klavesy(unittest.TestCase):
    """čo terminál pošle Claudovi inak ako ostatným programom"""
    def test_shift_enter_je_v_claudovi_novy_riadok(self):
        for k in ("Return", "KP_Enter"): self.assertEqual(rozkaz.novy_riadok(k, {"shift"}, "claude"), b"\x1b\r")
    def test_inde_ostane_obycajny_enter(self):
        for p in ("bash", "ssh", "vim", ""): self.assertEqual(rozkaz.novy_riadok("Return", {"shift"}, p), b"")
    def test_plati_len_so_samotnym_shiftom(self):
        for d in (set(), {"ctrl"}, {"alt"}, {"ctrl", "shift"}, {"alt", "shift"}, {"super", "shift"}): self.assertEqual(rozkaz.novy_riadok("Return", d, "claude"), b"")
    def test_ine_klavesy_sa_nemenia(self):
        for k in ("a", "Tab", "ISO_Left_Tab", "space"): self.assertEqual(rozkaz.novy_riadok(k, {"shift"}, "claude"), b"")
    def test_obrazok_zo_schranky_si_vezme_claude(self):
        self.assertTrue(rozkaz.len_obrazok(["image/png"], "claude"))
        for t, p in ((["image/png"], "bash"), (["text/plain;charset=utf-8", "image/png"], "claude"), (["text/plain"], "claude"), ([], "claude"), (None, "claude")): self.assertFalse(rozkaz.len_obrazok(t, p))

class Stitok(unittest.TestCase):
    P = [{"id": "s1", "bg": "", "karta": "k1", "stav": "pracuje", "projekt": "Rozvrh"}, {"id": "s2", "bg": "ab12", "karta": "", "stav": "caka", "projekt": "Web"}]
    def test_podla_karty(self): self.assertEqual(rozkaz.stitok({"prace": self.P, "pauza": False}, "k1", ""), ("claude", "Claude pracuje"))
    def test_podla_pripojenia(self): self.assertEqual(rozkaz.stitok({"prace": self.P, "pauza": False}, "k9", "ab12"), ("ty", "Si na ťahu"))
    def test_pauza(self): self.assertEqual(rozkaz.stitok({"prace": self.P, "pauza": True}, "k1", "")[0], "stoji")
    def test_nic(self): self.assertIsNone(rozkaz.stitok({"prace": self.P, "pauza": False}, "ine", "")); self.assertIsNone(rozkaz.stitok({}, "k1", ""))
    def test_hotovo(self): self.assertEqual(rozkaz.stitok({"prace": [{**self.P[0], "stav": "hotovo"}]}, "k1", ""), ("hotovo", "Hotovo"))

if __name__ == "__main__": unittest.main()
