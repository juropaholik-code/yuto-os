"""Rýchly štart: na nič sa nečaká skôr, než treba, a čo sa nepodarí, nesmie prihlásenie zastaviť."""
import configparser, os, re, subprocess, tempfile, time, unittest
from pathlib import Path
from pomoc import KOREN
S = KOREN / "system"; JEDNOTKY = S / "usr/lib/systemd/system"; DRACUT = S / "usr/lib/dracut/modules.d/95yuto"

def jednotka(f):
    c = configparser.RawConfigParser(delimiters="=", strict=False); c.optionxform = str; c.read_string(f.read_text(encoding="utf-8")); return c

class Pokus(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.k = Path(t.name); self.zaznam = self.k / "zaznam"; self.zaznam.touch(); (self.k / "bin").mkdir()
    def prikaz(self, meno, telo):
        p = self.k / "bin" / meno; p.write_text(f"#!/usr/bin/bash\nK='{self.k}'\n{telo}\n", encoding="utf-8"); p.chmod(0o755)
    def beh(self, *a, chyby=""):
        t = time.monotonic(); r = subprocess.run(["bash", *map(str, a)], capture_output=True, text=True, timeout=20, env={**os.environ, "PATH": f"{self.k}/bin:{os.environ['PATH']}"})
        self.trvalo = time.monotonic() - t; self.assertEqual(r.returncode, 0); self.assertRegex(r.stderr, f"^{chyby}$"); return self.zaznam.read_text().splitlines()

AMD, INTEL, NVIDIA, SIET = "pci:v00001002d000013C0sv1sd1bc03sc00i00", "pci:v00008086d00007D55sv1sd1bc03sc00i00", "pci:v000010DEd00002C05sv1sd1bc03sc00i00", "pci:v000010ECd00008125sv1sd1bc02sc00i00"

class Grafika(Pokus):
    """ovládače grafiky: všetky karty naraz, NVIDIA na obrazovku až po ostatných"""
    def setUp(self):
        super().setUp(); self.sys = self.k / "sys"
        for d in ("bus/pci/devices", "class/drm", "module"): (self.sys / d).mkdir(parents=True)
        # modprobe zapíše, kedy začal a skončil, a nechá po sebe to isté, čo jadro
        self.prikaz("modprobe", r"""m=${@: -1}; echo "zac $m" >> $K/zaznam
[ ! -e $K/zlyha ] || { echo "modprobe: ERROR: could not insert $m" >&2; exit 1; }
case $m in *v00001002*) sleep .5; mkdir -p $K/sys/class/drm/card1 $K/sys/class/drm/card1-DP-1;; *v00008086*) sleep .4;; *v000010DE*) mkdir -p $K/sys/module/nvidia;; nvidia_drm) mkdir -p $K/sys/class/drm/card2;; esac
echo "kon $m" >> $K/zaznam""")
        self.prikaz("udevadm", 'echo "udevadm $*" >> $K/zaznam')
    def karta(self, adresa, alias, trieda="0x030000"):
        d = self.sys / "bus/pci/devices" / adresa; d.mkdir()
        for f, t in (("class", trieda), ("modalias", alias), ("vendor", "0x" + alias[9:13].lower())): (d / f).write_text(t + "\n")
    def spusti(self, **k): return self.beh(S / "usr/libexec/yuto/grafika", self.sys, **k)

    def test_vsetky_karty_naraz_a_nic_ine(self):
        self.karta("0000:01:00.0", SIET, "0x020000"); self.karta("0000:02:00.0", INTEL, "0x038000"); self.karta("0000:10:00.0", AMD); z = self.spusti()
        self.assertIn("kon " + AMD, z); self.assertIn("kon " + INTEL, z); self.assertNotIn("zac " + SIET, z); self.assertLess(self.trvalo, .8, "karty na seba nečakajú")
        self.assertFalse([r for r in z if "nvidia" in r], "bez NVIDIE sa na jej ovládač nikto nepýta")
    def test_nvidia_na_obrazovku_az_po_ostatnych(self):
        """poradie kariet drží prehrávanie videa v prehliadači na karte, ktorá ho vie"""
        self.karta("0000:01:00.0", NVIDIA); self.karta("0000:10:00.0", AMD); z = self.spusti()
        self.assertLess(z.index("kon nvidia_modeset"), z.index("kon " + AMD), "čo sa dá, chystá sa medzitým"); self.assertGreater(z.index("zac nvidia_drm"), z.index("kon " + AMD))
    def test_skonci_az_ked_su_karty_pripravene(self):
        self.karta("0000:01:00.0", NVIDIA); self.karta("0000:10:00.0", AMD); z = self.spusti(); self.assertRegex(z[-1], r"^udevadm wait --timeout=\d /dev/dri/card1 /dev/dri/card2$"); self.assertEqual(sum(r.startswith("udevadm") for r in z), 1)
    def test_zlyhanie_nezastavi_prihlasenie_a_ostane_v_denniku(self):
        """napríklad karta, ktorú ovládač nepozná, alebo zapnutý Secure Boot"""
        (self.k / "zlyha").touch(); self.karta("0000:01:00.0", NVIDIA); self.assertEqual(self.spusti(chyby="modprobe: ERROR: .*\n"), ["zac " + NVIDIA]); self.assertLess(self.trvalo, 1)
    def test_bez_karty(self): self.assertEqual(self.spusti(), [])
    def test_prihlasenie_caka_len_nan_a_nie_vecne(self):
        c = jednotka(JEDNOTKY / "yuto-grafika.service"); self.assertIn("display-manager.service", c["Unit"]["Before"].split()); self.assertEqual(c["Unit"]["DefaultDependencies"], "no", "inak by čakal na disky")
        self.assertLessEqual(int(c["Service"]["TimeoutStartSec"]), 20); self.assertLessEqual(int(c["Service"]["TimeoutStopSec"]), 5)
        self.assertEqual(c["Service"]["ExecStart"], "/usr/libexec/yuto/grafika"); self.assertTrue(os.access(S / "usr/libexec/yuto/grafika", os.X_OK)); self.assertEqual((JEDNOTKY / "graphical.target.wants/yuto-grafika.service").readlink(), Path("../yuto-grafika.service"))
    def test_subory_nvidie_su_pred_prihlasenim(self):
        """/dev/nvidia* vyrába nvidia-persistenced a kontroluje ovládač, ktorý načíta grafika; bez nich by prihlasovacia obrazovka ostala čierna"""
        c = jednotka(JEDNOTKY / "nvidia-persistenced.service.d/yuto.conf"); self.assertEqual((c["Unit"]["After"], c["Unit"]["Before"], c["Unit"]["ConditionPathExists"]), ("yuto-grafika.service", "display-manager.service", "/proc/driver/nvidia/version")); self.assertLessEqual(int(c["Service"]["TimeoutStartSec"]), 20)

class Disk(Pokus):
    """štartovací balík: keď je disk so systémom pripravený, na USB ani na nič iné sa nečaká"""
    USB = "trigger --action=add --subsystem-match=usb"
    def spusti(self, riadok, najde=True, cely=True):
        self.prikaz("udevadm", f'case $1 in info) echo "$*" | grep -q SYSTEMD_READY && echo "{"" if cely else 0}";; wait) echo "$*" >> $K/zaznam; exit {0 if najde else 1};; *) echo "$*" >> $K/zaznam;; esac')
        (self.k / "cmdline").write_text(riadok + "\n"); self.zaznam.write_text(""); return self.beh(DRACUT / "disk.sh", self.k / "cmdline")
    def test_hotovy_disk(self):
        for koren, cesta in (("UUID=8b4b-a2", "/dev/disk/by-uuid/8b4b-a2"), ("LABEL=root", "/dev/disk/by-label/root"), ("PARTUUID=7a", "/dev/disk/by-partuuid/7a"), ("PARTLABEL=r", "/dev/disk/by-partlabel/r"), ("/dev/mapper/luks-1", "/dev/mapper/luks-1")):
            with self.subTest(koren):
                z = self.spusti(f"BOOT_IMAGE=(hd0)/v ro root={koren} rootflags=subvol=root rw quiet"); self.assertEqual(len(z), 1, z); self.assertRegex(z[0], r"^wait --timeout=[\d.]+ "); self.assertEqual(z[0].split()[-1], cesta)
    def test_disk_na_usb_alebo_zamknuty(self):
        """disk sa neukázal: USB sa ohlási a ďalej to ide tak, ako vždy išlo"""
        self.assertEqual(self.spusti("root=UUID=1 rw", najde=False)[1:], [self.USB])
    def test_disk_z_viacerych_casti(self):
        """prvú časť vidno, druhá môže byť na USB"""
        self.assertEqual(self.spusti("root=UUID=1 rw", cely=False)[1:], [self.USB])
    def test_instalacne_medium(self): self.assertEqual(self.spusti("root=live:CDLABEL=YUTO_OS quiet"), [self.USB])
    def test_modul_dracutu(self):
        """usb sa pri prvom ohlásení vynechá; príkaz sa berie z jednotky, ktorá je v systéme, aby s ním nová verzia systemd nezostarla"""
        j = self.k / "jednotky"; j.mkdir(); (j / "systemd-udev-trigger.service").write_text("[Unit]\nDescription=x\n[Service]\nType=oneshot\nExecStart=-udevadm trigger --type=all --action=add --prioritized-subsystem=module,block\n")
        r = subprocess.run(["bash", "-euc", f'inst_simple() {{ echo "simple $*"; }}; inst_script() {{ echo "script $*"; }}; . "{DRACUT}/module-setup.sh"; install'], capture_output=True, text=True, env={**os.environ, "moddir": "/m", "initdir": str(self.k / "initrd"), "systemdsystemunitdir": str(j)})
        self.assertEqual((r.returncode, r.stderr), (0, "")); self.assertIn("script /m/disk.sh /usr/bin/yuto-disk", r.stdout); self.assertIn(f"simple /m/disk.conf {j}/dracut-initqueue.service.d/yuto-disk.conf", r.stdout)
        self.assertEqual((self.k / f"initrd{j}/systemd-udev-trigger.service.d/yuto-usb.conf").read_text(), "[Service]\nExecStart=\nExecStart=-udevadm trigger --type=all --action=add --prioritized-subsystem=module,block --subsystem-nomatch=usb\n")
        self.assertEqual(jednotka(DRACUT / "disk.conf")["Service"]["ExecStartPre"], "-/usr/bin/yuto-disk")

class Cakania(unittest.TestCase):
    def test_pripajanie_diskov_nema_prestavky(self):
        """po piatich pripojeniach za sekundu by systemd zvyšok sekundy čakal"""
        c = jednotka(S / "usr/lib/systemd/system.conf.d/10-yuto.conf"); self.assertGreaterEqual(int(re.fullmatch(r"SYSTEMD_DEFAULT_MOUNT_RATE_LIMIT_BURST=(\d+)", c["Manager"]["ManagerEnvironment"])[1]), 50)
        t = (KOREN / "Containerfile").read_text(); self.assertIn("\nCOPY system/usr/lib/systemd/system.conf.d/ /usr/lib/systemd/system.conf.d/\n", t[t.index(" AS start"):t.index("60-start.sh\n")], "platí aj v štartovacom balíku")
    def test_hladanie_uctov_necaka_na_menne_priestory(self):
        r = (JEDNOTKY / "systemd-nsresourced.socket.d/yuto.conf").read_text(); self.assertRegex(r, r"(?m)^Symlinks=$"); self.assertNotIn("/run/systemd/userdb", re.sub(r"(?m)^#.*$", "", r))
    def test_disky_sa_skusaju_naraz(self): self.assertIn('"libahci.ignore_sss=1"', (S / "usr/lib/bootc/kargs.d/20-yuto.toml").read_text())

if __name__ == "__main__": unittest.main()
