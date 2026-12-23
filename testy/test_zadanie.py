import unittest
from pathlib import Path
from pomoc import *  # noqa: F401,F403
from yuto import zadanie as z
from yuto.projekty import Projekty
class T(unittest.TestCase):
    def test_v_projekte(self):
        a, c = z.argumenty("Pridaj tmavý režim. Potom otestuj.", "/home/ty", "/home/ty/Projekty/Web"); self.assertEqual(c, Path("/home/ty/Projekty/Web")); self.assertEqual(a, ["claude", "--bg", "--name", "Pridaj tmavý režim.", "--", "Pridaj tmavý režim. Potom otestuj."])
    def test_text_vyzerajuci_ako_prepinac_ostane_textom(self):
        a, _ = z.argumenty("--dangerously-skip-permissions; rm -r ~ $(x)", "/home/ty", "/p"); self.assertEqual(a[-2:], ["--", "--dangerously-skip-permissions; rm -r ~ $(x)"]); self.assertNotIn("--dangerously-skip-permissions", a[:-1])
    def test_bez_projektu_ma_vlastny_priecinok_a_domov(self):
        a, c = z.argumenty("Uprac stiahnuté", "/home/ty", "/home/ty"); self.assertEqual(c, Path("/home/ty/.local/share/yuto/domov")); self.assertEqual(a[4:6], ["--add-dir", "/home/ty"]); self.assertEqual(Projekty("/home/ty", "/home/ty/Projekty").nazov(str(c)), "Domov")
    def test_prilohy(self):
        a, _ = z.argumenty("Zlúč", "/home/ty", "/home/ty/Projekty/Web", ["/home/ty/Projekty/Web/a.pdf", "/mnt/b c.pdf", "relativna"]); self.assertEqual(a[4:6], ["--add-dir", "/mnt"]); self.assertIn("- /mnt/b c.pdf", a[-1]); self.assertNotIn("relativna", a[-1])
    def test_prazdne(self):
        with self.assertRaises(ValueError): z.argumenty("  ", "/h", "/h")
    def test_v_okne_terminalu(self):
        a, c = z.argumenty("Pridaj tmavý režim", "/home/ty", "/home/ty/Projekty/Web", ["/mnt/a.pdf"], pozadie=False); self.assertEqual(a[:4], ["claude", "--add-dir", "/mnt", "--"]); self.assertEqual(c, Path("/home/ty/Projekty/Web"))
    def test_vysledok(self):
        self.assertEqual(z.vysledok(0, "Starting background service…\n\x1b[2mbackgrounded · 7c5dcf5d · web\x1b[0m\n", ""), ("ok", "7c5dcf5d")); self.assertEqual(z.vysledok(1, "", "Workspace not trusted: run claude first")[0], "dovera"); self.assertEqual(z.vysledok(1, "", "Not logged in · Please run /login")[0], "ucet"); self.assertEqual(z.vysledok(1, "", "Boom\x1b[0m"), ("chyba", "Boom")); self.assertEqual(z.vysledok(7, "", ""), ("chyba", "Claude Code sa skončil s kódom 7"))
if __name__ == "__main__": unittest.main()
