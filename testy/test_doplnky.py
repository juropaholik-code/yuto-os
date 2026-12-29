"""Doplnky prostredia: keby sa meno v nastavení, priečinku a téme rozišlo, Shell by doplnok potichu vynechal."""
import configparser, json, re, unittest
from pathlib import Path
ZDROJ = Path(__file__).resolve().parent.parent; DATA = ZDROJ / "system/usr/share"; DOPLNKY = DATA / "gnome-shell/extensions"

def zapnute(oddiel):
    c = configparser.RawConfigParser(delimiters="=", strict=True); c.read(DATA / "glib-2.0/schemas/90_os.yuto.gschema.override")
    return re.findall(r"'([^']+)'", c[oddiel]["enabled-extensions"])
def popis(meno): return json.loads((DOPLNKY / meno / "metadata.json").read_text())

class Doplnky(unittest.TestCase):
    def test_kazdy_sa_vola_ako_jeho_priecinok(self):
        for k in DOPLNKY.iterdir():
            with self.subTest(k.name): self.assertEqual(popis(k.name)["uuid"], k.name); self.assertTrue((k / "extension.js").is_file())
    def test_plocha_ma_svoj_a_prihlasenie_svoj(self):
        self.assertEqual(zapnute("org.gnome.shell"), ["yuto@yuto.os"]); self.assertEqual(zapnute("org.gnome.shell:GNOME-Greeter"), ["prihlasenie@yuto.os"])
        self.assertIn("unlock-dialog", popis("yuto@yuto.os")["session-modes"]); self.assertEqual(popis("prihlasenie@yuto.os")["session-modes"], ["gdm"])
    def test_animacie_su_o_tretinu_kratsie_a_bez_doplnku_ako_v_gnome(self):
        """činiteľ platí pre okná, prehľad aj časy v doplnku; koľko naozaj trvajú, meria testy/plocha.sh js"""
        t = (DOPLNKY / "yuto@yuto.os/extension.js").read_text(); zapni, vypni = t[t.index("    enable() {"):t.index("    disable() {")], t[t.index("    disable() {"):]
        self.assertIn("St.Settings.get().slow_down_factor = 2 / 3;", zapni); self.assertIn("St.Settings.get().slow_down_factor = 1;", vypni)
    def test_tapeta_prihlasenia_je_v_teme(self):
        trieda = re.search(r"style_class: '([^']+)'", (DOPLNKY / "prihlasenie@yuto.os/extension.js").read_text())[1]
        self.assertIn(f".{trieda} {{", (ZDROJ / "vzhlad/prihlasenie.css.in").read_text())
    def test_logo_prihlasenia_je_krivka(self):
        # obrázok pevnej veľkosti by bol na 4K monitore rozmazaný
        c = configparser.RawConfigParser(delimiters="="); c.read(DATA / "glib-2.0/schemas/90_os.yuto.gschema.override"); logo = c["org.gnome.login-screen"]["logo"].strip("'")
        self.assertTrue(logo.endswith(".svg")); self.assertTrue((ZDROJ / "vzhlad/hotove" / logo.lstrip("/")).is_file())

if __name__ == "__main__": unittest.main()
