"""Zavádzač: s chybou v týchto súboroch by počítač nenaštartoval, preto majú vlastnú skúšku."""
import re, shutil, subprocess, tempfile, unittest
from pathlib import Path
ZDROJ = Path(__file__).resolve().parent.parent; C = ZDROJ / "system/usr/lib/bootupd/grub2-static/configs.d"; CFG = C / "12_yuto.cfg"; VZHLAD = ZDROJ / "vzhlad/hotove/usr/share/yuto/start"

class Ponuka(unittest.TestCase):
    @unittest.skipUnless(shutil.which("grub2-script-check"), "nie je grub2-script-check")
    def test_zapis_je_platny(self):
        for f in C.glob("*.cfg"):
            with self.subTest(f.name): self.assertEqual(subprocess.run(["grub2-script-check", f], capture_output=True).returncode, 0)
    def test_esc_nema_kam_odist(self):
        # ponuka sa otvára druhý raz cez normal; musí to byť skôr, než do nej 10_blscfg.cfg pridá verzie, inak by tam boli dvakrát
        s = (C / "05_yuto.cfg").read_text(); self.assertLess("05_yuto.cfg", "10_blscfg.cfg"); self.assertIn("\n  normal $prefix/grub.cfg\n", s)
        self.assertLess(s.index("set yuto_hlavna=1"), s.index("normal $prefix")); self.assertIn('if [ -z "${yuto_hlavna}" ]; then', s)
    def test_iny_system_ma_svoj_riadok(self):
        """Vybrať si Windows nie je pokazený štart YUTO OS: každý riadok, ktorý odíde inam, vráti značku skôr, než odíde."""
        s = (C / "12_yuto.cfg").read_text(); self.assertLess(s.index("bootmgfw.efi"), s.index("sleep --interruptible")); self.assertLess(s.index("yuto-fedora.cfg"), s.index("sleep --interruptible")); self.assertNotIn("\nsearch ", s)
        i = (C / "20_yuto_ine.cfg").read_text(); self.assertLess(i.index("save_env yuto_start"), i.index("chainloader")); self.assertLess("12_yuto.cfg", "20_yuto_ine.cfg"); self.assertLess("10_blscfg.cfg", "20_yuto_ine.cfg")
        u = (C / "30_uefi-firmware.cfg").read_text(); self.assertLess(u.index("save_env yuto_start"), u.index("\n                fwsetup"))
    def test_na_vyber_su_tri_sekundy_po_nepodarenom_starte_viac(self):
        self.assertEqual(re.findall(r"(?m)^  set yuto_ponuka=(\d+)$", CFG.read_text()), ["12", "3"])
    def test_kazdy_motiv_ponuky_existuje(self):
        s = (C / "12_yuto.cfg").read_text(); self.assertIn("set theme=$prefix/yuto/${yuto_motiv}${yuto_rec}.txt", s)
        for m in re.findall(r"set yuto_motiv=(\w+)", s):
            sk, en = ((VZHLAD / f"{m}{rec}.txt").read_text() for rec in ("", "-en")); self.assertRegex(sk, "[áčíšťž]"); self.assertNotRegex(en, "[áäčďéíľňóôŕšťúýž]")
            self.assertEqual(*(re.sub(r'(?m)^#.*$|text = "[^"]*"', "", x) for x in (sk, en)))          # líšia sa len vetami, rozloženie je to isté
    def test_stavba_zavadzac_kontroluje(self):
        s = (ZDROJ / "stavba/50-nastavenia.sh").read_text(); self.assertIn("grub2-script-check", s); self.assertIn("/EFI/fedora/BOOT*.CSV", s)

@unittest.skipUnless(shutil.which("grub2-editenv"), "nie je grub2-editenv")
class DobryStart(unittest.TestCase):
    """po úspešnom štarte hovorí ponuka, výzva na heslo k disku aj textová konzola rečou systému"""
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); d = Path(t.name); self.b, self.k = d / "boot", d / "koren"
        for x in (self.b / "grub2", self.b / "loader/entries", self.k / "etc"): x.mkdir(parents=True)
        subprocess.run(["grub2-editenv", self.b / "grub2/grubenv", "create"], check=True); (self.k / "etc/issue").symlink_to("../usr/lib/issue")
        for i in (1, 2): (self.b / f"loader/entries/ostree-{i}.conf").write_text(f"title YUTO OS\noptions root=UUID=x rw rhgb ostree=/ostree/{i}\nlinux /vmlinuz\n")
        s = (ZDROJ / "system/usr/libexec/yuto/dobry-start").read_text(); self.assertEqual(s.count("Z=/usr/share/yuto/start"), 1); self.s = d / "dobry-start"; self.s.write_text(s.replace("Z=/usr/share/yuto/start", f"Z='{VZHLAD}'"))
    def env(self, *a): return subprocess.run(["grub2-editenv", self.b / "grub2/grubenv", *a], capture_output=True, text=True, check=True).stdout
    def zaznamy(self): return {f.name: f.read_text() for f in sorted((self.b / "loader/entries").iterdir())}
    def spusti(self, lang):
        (self.k / "etc/locale.conf").write_text(f"LANG={lang}\n"); subprocess.run(["bash", self.s, self.b, self.k], check=True)
        return dict(x.split("=", 1) for x in self.env("list").splitlines()), (self.k / "etc/issue").readlink().name
    def test_slovensky(self):
        pred = self.zaznamy(); self.assertEqual(self.spusti("sk_SK.UTF-8"), ({"yuto_start": "dobry"}, "issue")); self.assertEqual(self.zaznamy(), pred); self.assertTrue((self.b / "grub2/yuto/theme.txt").is_file())
    def test_anglicky_a_spat(self):
        pred = self.zaznamy()
        for lang in ("en_US.UTF-8", "de_DE.UTF-8"):
            self.assertEqual(self.spusti(lang), ({"yuto_start": "dobry", "yuto_rec": "-en"}, "issue-en")); po = self.zaznamy(); self.assertEqual(list(po), list(pred))
            for f, t in po.items(): self.assertEqual(t, re.sub(r"(?m)^(options .*)$", r"\1 plymouth.splash=yuto-en", pred[f]))
        self.assertEqual(self.spusti("sk_SK.UTF-8"), ({"yuto_start": "dobry"}, "issue")); self.assertEqual(self.zaznamy(), pred)
    def test_nova_verzia_bez_reci_ju_dostane(self):
        self.spusti("en_US.UTF-8"); (self.b / "loader/entries/ostree-3.conf").write_text("options root=UUID=x\n"); self.spusti("en_US.UTF-8"); self.assertEqual(self.zaznamy()["ostree-3.conf"], "options root=UUID=x plymouth.splash=yuto-en\n")
    def test_opakovane_sa_disku_nedotkne(self):
        self.spusti("en_US.UTF-8"); cas = lambda: [(p, p.stat().st_mtime_ns, p.stat().st_ino) for p in sorted(self.b.rglob("*"))]; pred = cas(); self.spusti("en_US.UTF-8"); self.assertEqual(cas(), pred)
        self.env("set", "yuto_start=skusa"); self.assertEqual(self.spusti("en_US.UTF-8")[0]["yuto_start"], "dobry")          # zavádzač značku pri každom štarte prepíše
    def test_vlastny_obrazok_pri_starte_ostane(self):
        f = self.b / "loader/entries/ostree-1.conf"; f.write_text("options root=UUID=x plymouth.splash=moja\n"); self.spusti("en_US.UTF-8"); self.spusti("sk_SK.UTF-8"); self.assertEqual(f.read_text(), "options root=UUID=x plymouth.splash=moja\n")
    def test_kratsia_ponuka_aj_na_nainstalovanom_pocitaci(self):
        """zavádzač si svoje nastavenie po inštalácii sám nemení; okrem jedného riadka v ňom nesmie byť iný ani bajt"""
        g = self.b / "grub2/grub.cfg"; nove = 'insmod part_gpt\n' + CFG.read_text() + 'menuentry "Windows" {\n  chainloader /EFI/Microsoft/Boot/bootmgfw.efi\n}\n'; g.write_text(nove.replace("  set yuto_ponuka=3\n", "  set yuto_ponuka=6\n")); g.chmod(0o600)
        self.spusti("sk_SK.UTF-8"); self.assertEqual(g.read_text(), nove); self.assertEqual(g.stat().st_mode & 0o777, 0o600); pred = g.stat().st_ino; self.spusti("sk_SK.UTF-8"); self.assertEqual(g.stat().st_ino, pred, "druhý raz sa ho nedotkne"); self.assertEqual([f.name for f in g.parent.glob("grub.cfg*")], ["grub.cfg"])
    def test_cudzie_nastavenie_zavadzaca_ostane(self):
        g = self.b / "grub2/grub.cfg"; g.write_text("set timeout=6\n"); self.spusti("sk_SK.UTF-8"); self.assertEqual(g.read_text(), "set timeout=6\n")
    def test_bez_zavadzaca_nastavi_len_konzolu(self):
        shutil.rmtree(self.b); self.b.mkdir(); (self.k / "etc/locale.conf").write_text('LANG="en_GB.UTF-8"\n'); subprocess.run(["bash", self.s, self.b, self.k], check=True); self.assertEqual((self.k / "etc/issue").readlink().name, "issue-en"); self.assertEqual(list(self.b.iterdir()), [])

if __name__ == "__main__": unittest.main()
