import re
import sys
import unittest
from pomoc import *  # noqa: F401,F403
sys.path.insert(0, str(KOREN / "vzhlad"))
import farby

CSS = """
@define-color x #fff;
entry { min-height: 34px; background-color: color-mix(in srgb, currentColor 10%, transparent); }
entry.error { background-color: var(--error-bg-color); }
button { padding: 5px; background-color: color-mix(in srgb, currentColor 10%, transparent); }
button:hover, headerbar button:hover { background-color: color-mix(in srgb, currentColor 15%, transparent); }
button.flat { background: transparent; }
button.suggested-action { background-color: var(--accent-bg-color); color: white; }
row.activatable:hover { background-color: color-mix(in srgb, currentColor 4%, transparent); }
.navigation-sidebar row:selected { background-color: color-mix(in srgb, currentColor 10%, transparent); }
label { color: red; }
@media (prefers-contrast: more) { entry { background-color: red; } }
@keyframes x { from { background-color: red; } to { background-color: blue; } }
"""
class TNeutralne(unittest.TestCase):
    """neutrálne plochy dostanú odtieň papiera v tom istom poradí, v akom ich má libadwaita"""
    def setUp(self): self.c = " ".join(farby.neutralne(CSS).split())
    def test_plochy(self): self.assertIn("entry { background-color: color-mix(in srgb, var(--yuto-neutral) 20%, transparent); }", self.c); self.assertIn(".navigation-sidebar row:selected { background-color: color-mix(in srgb, var(--yuto-neutral) 20%, transparent); }", self.c)
    def test_ine_farby_ostanu(self): self.assertLess(self.c.index("entry {"), self.c.index("entry.error { background-color: var(--error-bg-color); }"))
    def test_tlacidlo_sa_len_prefarbi_navrchu(self):
        """vlastná farba tlačidla v cudzej aplikácii sa nesmie prepísať"""
        self.assertIn("button { background-image: image(var(--yuto-tlacidlo)); }", self.c); self.assertIn("button.flat { background-image: none; }", self.c); self.assertIn("button.suggested-action { background-image: none; }", self.c)
        for r in self.c.split("}"):
            if r.strip().startswith("button"): self.assertNotIn("background-color", r)
    def test_cudzie_riadky_ostanu(self): self.assertNotIn("row.activatable", self.c); self.assertNotIn("label", self.c); self.assertNotIn("keyframes", self.c); self.assertNotIn("background-color: red", self.c)
    def test_vysoky_kontrast_sa_nemeni(self): self.assertTrue(self.c.startswith("@media (prefers-contrast: no-preference) {") or "@media (prefers-contrast: no-preference) {" in self.c[:200])
    def test_skutocna_libadwaita(self):
        import subprocess
        k = "/usr/lib64/libadwaita-1.so.0"
        try: css = subprocess.run(["gresource", "extract", k, "/org/gnome/Adwaita/styles/gtk.css"], capture_output=True, text=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError): self.skipTest("libadwaita tu nie je")
        v = farby.neutralne(css); self.assertIn("spinbutton", v); self.assertEqual(v.count("{"), v.count("}")); self.assertLess(len(v), 200000)
class TStarsieAplikacie(unittest.TestCase):
    """GTK 3: v základnej téme sa sivé plochy vymenia priamo, zvyšok ostane slovo od slova"""
    def test_plochy(self): self.assertEqual(farby.gtk3_zaklad("button { background-color: alpha(currentColor,0.1); color: alpha(currentColor,0.5); }"), "button { background-color: alpha(@yuto_neutral,0.2); color: alpha(currentColor,0.5); }")
    def test_tlacidla(self): self.assertEqual(farby.gtk3_zaklad("button { background-color: mix(@window_fg_color,@window_bg_color,0.9); }"), "button { background-color: mix(@yuto_neutral,@window_bg_color,0.80); }")
    def test_ciary_ostanu(self): t = "separator { background-color: alpha(currentColor,0.15); min-width: 1px; }"; self.assertEqual(farby.gtk3_zaklad(t), t)
    def test_obrazky(self): self.assertEqual(farby.gtk3_zaklad('a { background-image: url("assets/x.svg"); }', "/usr/share/themes/adw-gtk3/gtk-3.0"), 'a { background-image: url("file:///usr/share/themes/adw-gtk3/gtk-3.0/assets/x.svg"); }')
    def test_mimo_pozadia(self): t = "x { border-color: alpha(currentColor,0.15); box-shadow: 0 0 0 1px alpha(currentColor,0.1); }"; self.assertEqual(farby.gtk3_zaklad(t), t)
class TObchod(unittest.TestCase):
    def test_kategorie_maju_papierove_farby(self):
        css = farby.gtk4(); pary = []
        for k in ("create", "work", "play", "socialize", "learn", "develop"):
            m = re.search(rf"\.category-tile\.category-{k} \{{ background: (#\w{{6}}); color: (#\w{{6}});", css); self.assertTrue(m, k); self.assertIn(m.groups(), farby.PISMENA); pary.append(m[1])
        self.assertEqual(len(set(pary)), 6)

class TMenaFarieb(unittest.TestCase):
    """aplikácie, ktoré používajú staré mená farieb (@card_bg_color), majú dostať tie isté farby, vo dne aj v noci"""
    def test_pomenovane_farby_su_nase_a_bez_hlinenej(self):
        css = farby.gtk4(); self.assertEqual({k: len(set(r.split())) for k, r in farby.RADY.items()}, dict.fromkeys("blue green yellow orange red purple brown".split(), 5))
        self.assertIn("--blue-3: #4D84AC;", css); self.assertIn("@define-color yellow_5 #C98B2B;", css); self.assertNotIn("CB6540", " ".join(farby.RADY.values())); self.assertNotIn("A34A29", " ".join(farby.RADY.values()))
    def test_den_aj_noc(self):
        c = farby.gtk4(); den, noc = c.split("@media (prefers-color-scheme: dark)", 1)
        self.assertIn(f"@define-color card_bg_color {farby.DEN['chrome']};", den); self.assertIn(f"@define-color card_bg_color {farby.NOC['up']};", noc); self.assertIn("@define-color window_bg_color", noc)
class TProstredie(unittest.TestCase):
    CSS = ".a { color: #222226; background-color: rgba(34, 34, 38, 0.1); }\n.b { background-color: st-mix(#222226, #f6f5f4, 12%); }\n.c { background-color: st-mix(-st-accent-color, rgba(34, 34, 38, 0.15), 5%); border-color: rgba(34, 34, 38, 0.1); }\n.d { background-color: rgba(0, 0, 0, 0.1); }\n.e { background-color: rgba(34, 34, 38, 0.9); }\n"
    def test_cez_den_su_plochy_papierove_nie_sive(self):
        d = farby.shell(self.CSS, False)
        self.assertIn(".a { color: #231C29; background-color: rgba(122, 90, 30, 0.2); }", d); self.assertRegex(d, r"\.b \{ background-color: st-mix\(#7A5A1E, #\w{6}, 12%\); \}"); self.assertIn("rgba(122, 90, 30, 0.29), 5%); border-color: rgba(35, 28, 41, 0.1)", d)
        self.assertIn(".d { background-color: rgba(0, 0, 0, 0.1); }", d); self.assertIn(".e { background-color: rgba(35, 28, 41, 0.9); }", d)
    def test_v_noci_ostanu(self): self.assertNotIn("122, 90, 30", farby.shell(self.CSS, True)); self.assertNotIn("#7A5A1E", farby.shell(self.CSS, True))

class TMapa(unittest.TestCase):
    def test_more_pevnina_a_pobrezie(self):
        import cairo, tempfile
        with tempfile.TemporaryDirectory() as d:
            z, k = f"{d}/z.png", f"{d}/k.png"; im = cairo.ImageSurface(cairo.FORMAT_ARGB32, 5, 1); im.get_data()[:20] = b"".join(bytes((b, g, r, 255)) for r, g, b in ((98, 160, 234), (98, 160, 234), (255, 255, 255), (255, 255, 255), (177, 208, 245))); im.mark_dirty(); im.write_to_png(z)
            farby.mapa(z, k, "D3BEF4", "FFFDF9"); v = bytes(cairo.ImageSurface.create_from_png(k).get_data()[:20]); b = [tuple(v[i + 2 - j] for j in range(3)) for i in range(0, 20, 4)]
            self.assertEqual(b[0], (0xD3, 0xBE, 0xF4)); self.assertEqual(b[2], (0xFF, 0xFD, 0xF9)); self.assertTrue(all(m < x < p for m, x, p in zip(b[0], b[4], b[2])), b[4])

if __name__ == "__main__": unittest.main()

class TPismena(unittest.TestCase):
    """krúžky s písmenom: každé písmeno sa dá prečítať a ani jeden krúžok si nepožičal Claudovu farbu"""
    def test_citatelne_a_bez_hlinenej(self):
        def jas(h): return sum(k * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))))
        self.assertEqual(len(farby.PISMENA), 14); css = farby.gtk4()
        for i, (p, t) in enumerate(farby.PISMENA, 1):
            a, b = sorted((jas(p), jas(t)), reverse=True); self.assertGreaterEqual((a + .05) / (b + .05), 3.5, (i, p, t)); self.assertNotEqual(p.upper(), "#CB6540"); self.assertIn(f"avatar.color{i}:not(.image)", css)
