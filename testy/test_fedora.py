"""Výmena Fedory: odloženie a návrat musia dať to isté, chyba nesmie nechať stopu a Windows sa nikto nedotkne."""
import contextlib, fcntl, hashlib, json, os, shutil, subprocess, tempfile, threading, unittest
from pathlib import Path
from types import SimpleNamespace as N
from unittest import mock
import pomoc
from yuto import fedora as F

BTRFS, BOOT, ESP = "5f1e0c3a-0000-4000-8000-000000000001", "7d2b9e41-0000-4000-8000-000000000002", "A1B2-C3D4"
FSTAB = f"""
# /etc/fstab
UUID={BTRFS} /                       btrfs   subvol=root,compress=zstd:1 0 0
UUID={BOOT} /boot                   ext4    defaults        1 2
UUID={ESP}          /boot/efi               vfat    umask=0077,shortname=winnt 0 2
UUID={BTRFS} /home                   btrfs   subvol=home,compress=zstd:1 0 0
"""
def zapis(k, **subory):
    for p, t in subory.items(): p = k / p; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t) if isinstance(t, bytes) else p.write_text(t)
def odtlacok(k):
    """cesta → obsah, práva a odkaz; podľa toho sa pozná aj najmenšia zmena"""
    return {str(p.relative_to(k)): (os.readlink(p) if p.is_symlink() else "priečinok" if p.is_dir() else hashlib.sha256(p.read_bytes()).hexdigest(), p.lstat().st_mode) for p in sorted(k.rglob("*"))}

class Disk(unittest.TestCase):
    """disk ako u človeka s dvoma systémami: btrfs s Fedorou a domovom, /boot a štartovací oddiel spoločný s Windows"""
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.t = Path(t.name); self.vrch, self.boot, self.esp = (self.t / x for x in ("vrch", "boot", "esp"))
        zapis(self.vrch / "root", **{"etc/fstab": FSTAB, "etc/dconf/profile/user": "user-db:user\nsystem-db:local\nsystem-db:site\n", "etc/hostname": "fedora-linux\n", "usr/bin/bash": "", "usr/lib/os-release": 'NAME="Fedora Linux"\nID=fedora\nPRETTY_NAME="Fedora Linux 45 (Workstation Edition)"\n',
            "etc/passwd": "root:x:0:0:root:/root:/bin/bash\nyuto:x:1000:1000:Yuto:/home/yuto:/usr/bin/zsh\nbez:x:1001:1001::/home/bez:/bin/bash\nnobody:x:65534:65534::/:/sbin/nologin\n", "etc/shadow": "root:!::0:99999:7:::\nyuto:$y$j9T$hash:20000:0:99999:7:::\n",
            "etc/group": "root:x:0:\nwheel:x:10:yuto\ndocker:x:970:yuto\nyuto:x:1000:\n", "etc/subuid": "yuto:524288:65536\n", "etc/subgid": "yuto:524288:65536\n", "var/lib/docker/volumes/db/_data/PG_VERSION": "18", "var/lib/docker/volumes/metadata.db": "x",
            "etc/NetworkManager/system-connections/Doma.nmconnection": "[wifi]\nssid=Doma\n", "etc/udev/rules.d/70-stick.rules": "SUBSYSTEM==\"tty\"\n", "usr/local/bin/ollama": "elf", "var/lib/flatpak/app/org.videolan.VLC/x": "vlc", "var/lib/AccountsService/icons/yuto": b"\x89PNG", "var/lib/systemd/linger/yuto": ""})
        (self.vrch / "root/boot").mkdir(); (self.vrch / "root/boot").chmod(0o555); (self.vrch / "root/var/lib/machines").mkdir(); (self.vrch / "root/bin").symlink_to("usr/bin")
        zapis(self.vrch / "home/yuto", **{"Dokumenty/a.txt": "text", ".config/user-dirs.locale": "en_US"})
        zapis(self.boot, **{"grub2/grub.cfg": f"search --fs-uuid --set=root {BOOT}\n", "grub2/grubenv": "# GRUB Environment Block\n" + "#" * 40, "vmlinuz-7.3.8": "jadro8", "vmlinuz-7.3.10": "jadro10", "vmlinuz-0-rescue": "z", "initramfs-7.3.10.img": "ram", "initramfs-7.3.8.img": "ram8"}); (self.boot / "efi").mkdir(); (self.boot / "lost+found").mkdir()
        for v in ("7.3.8", "7.3.10", "0-rescue"): zapis(self.boot, **{f"loader/entries/abc-{v}.conf": f"title Fedora Linux ({v})\nversion {v}\nlinux /vmlinuz-{v}\ninitrd /initramfs-{v}.img $tuned_initrd\noptions root=UUID={BTRFS} ro rootflags=subvol=root rhgb quiet $tuned_params\n"})
        zapis(self.esp, **{"EFI/fedora/shimx64.efi": "shim Fedory", "EFI/fedora/grub.cfg": f"search --fs-uuid --set=dev {BOOT}\n", "EFI/BOOT/BOOTX64.EFI": "shim Fedory", "EFI/Microsoft/Boot/bootmgfw.efi": "zavádzač Windows", "EFI/Microsoft/Boot/BCD": b"\0\1\2"})
        self.oddiely = {BOOT: {"cast": "p2", "uuid": BOOT, "meno": "boot", "typ": "ext4"}, ESP: {"cast": "p1", "uuid": ESP, "meno": "EFI", "typ": "vfat"}}; self.kde = {f"UUID={BOOT}": self.boot, "PARTUUID=p2": self.boot, f"UUID={ESP}": self.esp, "PARTUUID=p1": self.esp}; self.volania = []
    @contextlib.contextmanager
    def pripoj(self, zdroj, volby="ro"): self.volania.append((zdroj, volby)); yield self.kde[zdroj]
    def naformatuj(self, x): self.assertEqual(x["uuid"], BOOT); [F.zmaz_priecinok(p) for p in list(self.boot.iterdir())]; (self.boot / "lost+found").mkdir()
    def odloz(self, casti=("root", "root/var/lib/machines"), **k): return F.odloz(self.vrch, list(casti), **{"pripoj": self.pripoj, "nova": lambda p: p.mkdir(), "zmaz": shutil.rmtree, "oddiel": lambda z: self.oddiely[z.removeprefix("UUID=")], "treba": 0} | k)
    def vrat(self, nazov=F.NAZOV): F.vrat(self.vrch, nazov, pripoj=self.pripoj, zmaz=shutil.rmtree, naformatuj=self.naformatuj)
    def vsetko(self): return [odtlacok(x) for x in (self.vrch, self.boot, self.esp)]
    def nainstaluj_yuto(self):
        """čo po sebe nechá inštalátor: nový koreň, prázdny a znova naplnený /boot a zavádzač v EFI/fedora"""
        shutil.rmtree(self.vrch / "root"); zapis(self.vrch / "root", **{"ostree/deploy/default/deploy/a.0/etc/fstab": "x"}); zapis(self.vrch / "var", **{"lib/x": "údaje YUTO"}); self.naformatuj({"uuid": BOOT}); zapis(self.boot, **{"ostree/vmlinuz": "yuto", "grub2/grub.cfg": "yuto"}); zapis(self.esp, **{"EFI/fedora/shimx64.efi": "shim YUTO", "EFI/fedora/bootuuid.cfg": "y", "EFI/BOOT/BOOTX64.EFI": "shim YUTO"})

class Odlozenie(Disk):
    def test_odlozi_a_nic_ine_nezmeni(self):
        pred, esp, boot = odtlacok(self.vrch / "home"), odtlacok(self.esp), odtlacok(self.boot); self.assertEqual(self.odloz(), "fedora-pred-yuto"); o = self.vrch / F.NAZOV
        self.assertEqual((odtlacok(self.vrch / "home"), odtlacok(self.esp), odtlacok(self.boot)), (pred, esp, boot)); self.assertTrue(all(v == "ro" for _z, v in self.volania))       # zo spoločných oddielov sa len číta
        self.assertEqual(sorted(x.name for x in self.vrch.iterdir()), ["fedora-pred-yuto", "home", "root"]); self.assertEqual(sorted(str(x.relative_to(self.vrch)) for x in (self.vrch / "root").rglob("*")), ["root/var", "root/var/lib", "root/var/lib/machines"])      # prázdne miesta pre inštalátor
        self.assertEqual((o / "boot/vmlinuz-7.3.10").read_text(), "jadro10"); self.assertEqual((o / "boot/efi/EFI/Microsoft/Boot/bootmgfw.efi").read_text(), "zavádzač Windows"); self.assertFalse((o / "boot/lost+found").exists())
        f = F.fstab((o / "etc/fstab").read_text()); self.assertEqual(sorted(f), ["/", "/home"]); self.assertEqual(f["/"][2], "subvol=fedora-pred-yuto,compress=zstd:1"); self.assertEqual(f["/home"][2], "subvol=home,compress=zstd:1"); self.assertEqual((o / "etc/dconf/profile/user").read_text().split()[0], "user-db:fedora")
        self.assertEqual(json.loads((o / F.ZAPIS).read_text()) | {"kedy": ""}, {"koren": "root", "vrchol": ["home", "root"], "boot": self.oddiely[BOOT], "efi": self.oddiely[ESP], "kedy": "", "hotovo": False})
    def test_navrat_da_presne_to_co_bolo(self):
        pred = self.vsetko(); self.odloz(); self.nainstaluj_yuto(); zapis(self.vrch / "home/yuto", nove="z YUTO"); self.vrat(); po = self.vsetko(); self.assertEqual(po[0].pop("home/yuto/nove")[0], hashlib.sha256(b"z YUTO").hexdigest()); self.assertEqual(po, pred)
        self.assertEqual([z for z, v in self.volania if v == "rw"], ["PARTUUID=p2", "PARTUUID=p1"])
    def test_windows_nikto_neotvori_na_zapis(self):
        w = self.esp / "EFI/Microsoft"; pred = {p: p.stat().st_mtime_ns for p in w.rglob("*")}; self.odloz(); self.nainstaluj_yuto(); self.vrat(); self.assertEqual({p: p.stat().st_mtime_ns for p in w.rglob("*")}, pred)
    def test_navrat_z_vymeny_prerusenej_hned_na_zaciatku(self):
        """inštalátor stihol len vymazať, čo mal; /boot je prázdny a koreň chýba"""
        pred = self.vsetko(); self.odloz(); shutil.rmtree(self.vrch / "root"); self.naformatuj({"uuid": BOOT}); self.vrat(); self.assertEqual(self.vsetko(), pred)
    def test_preruseny_navrat_sa_da_zopakovat(self):
        pred = self.vsetko(); self.odloz(); self.nainstaluj_yuto(); p = self.pripoj
        @contextlib.contextmanager
        def vypadok(z, v="ro"):
            if z == "PARTUUID=p1": raise F.Chyba("vypadol prúd")
            with p(z, v) as d: yield d
        with self.assertRaises(F.Chyba): F.vrat(self.vrch, F.NAZOV, pripoj=vypadok, zmaz=shutil.rmtree, naformatuj=self.naformatuj)
        self.assertIs(F.zapis(self.vrch / F.NAZOV)["hotovo"], False); self.vrat(); self.assertEqual(self.vsetko(), pred)
    def test_bez_zavadzaca_sa_nevracia(self):
        self.odloz(); shutil.rmtree(self.vrch / F.NAZOV / "boot/grub2"); pred = self.vsetko()
        with self.assertRaisesRegex(F.Chyba, "Nič sa nezmenilo"): self.vrat()
        self.assertEqual(self.vsetko(), pred)
    def test_chyba_v_ktoromkolvek_kroku_nenecha_stopu(self):
        pred, volani, povodne = self.vsetko(), [0], {x: getattr(F, x) for x in ("beh", "kopia", "prepis")}; self.addCleanup(lambda: [setattr(F, a, b) for a, b in povodne.items()])
        for zly in range(1, 40):                          # postupne zlyhá prvé, druhé, tretie… volanie čohokoľvek, čo mení disk
            volani[0], zlyhalo = 0, []
            def pokaz(f):
                def g(*a, **k):
                    volani[0] += 1
                    if volani[0] == zly: zlyhalo.append(1); raise F.Chyba("pokazené")
                    return f(*a, **k)
                return g
            for a, b in povodne.items(): setattr(F, a, pokaz(b))
            try: self.odloz(nova=pokaz(lambda p: p.mkdir())); hotovo = True
            except F.Chyba: hotovo = False
            for a, b in povodne.items(): setattr(F, a, b)
            if hotovo: self.assertGreater(zly, 10); return
            with self.subTest(krok=zly): self.assertTrue(zlyhalo); self.assertEqual(self.vsetko(), pred)
        self.fail("odloženie sa nikdy nepodarilo")
    def test_co_odlozit_nevie_to_nezmeni(self):
        def over(veta, **k):
            pred = self.vsetko()
            with self.assertRaisesRegex(F.Chyba, veta) as e: self.odloz(**k)
            self.assertIn("nič sa nezmenilo", str(e.exception).lower()); self.assertEqual(self.vsetko(), pred)
        over("voľného miesta", treba=1 << 60); self.oddiely[BOOT]["typ"] = "xfs"; over("xfs"); self.oddiely[BOOT]["typ"] = "ext4"
        f = self.vrch / "root/etc/fstab"; f.write_text("\n".join(x for x in FSTAB.splitlines() if "/boot/efi" not in x)); over("nie je rozdelený"); f.unlink(); zapis(self.vrch / "root/ostree/deploy/fedora/deploy/a.0", **{"usr/lib/os-release": "ID=fedora\n"}); over("Atomic")
    def test_yuto_os_ani_prazdny_koren_neodklada(self):
        shutil.rmtree(self.vrch / "root"); (self.vrch / "root").mkdir(); pred = self.vsetko(); self.assertIsNone(self.odloz()); zapis(self.vrch / "root/ostree/deploy/default/deploy/a.0", **{"usr/lib/os-release": 'NAME="YUTO OS"\nID=yuto\nID_LIKE=fedora\n'}); self.assertIsNone(self.odloz()); shutil.rmtree(self.vrch / "root/ostree"); self.assertEqual(self.vsetko(), pred)
    def test_len_koren_nic_ine(self):
        """kto si v podrobnom rozdelení zvolí zmazať aj domov, tomu sa odloží len systém a o domove rozhodne inštalátor"""
        zapis(self.vrch / "data", x="1"); pred = odtlacok(self.vrch / "data"); self.assertEqual(self.odloz(casti=["data", "home", "root"]), F.NAZOV); self.assertEqual(odtlacok(self.vrch / "data"), pred); self.assertTrue((self.vrch / "home/yuto/Dokumenty/a.txt").exists())
    def test_druha_odlozena_dostane_ine_meno(self): (self.vrch / F.NAZOV).mkdir(); self.assertEqual(self.odloz(), "fedora-pred-yuto-2"); self.assertIn("subvol=fedora-pred-yuto-2,", (self.vrch / "fedora-pred-yuto-2/etc/fstab").read_text())
    def test_zvysok_po_prerusenom_odkladani(self): r = self.vrch / "root"; (r / "boot").rename(r / ".boot-pred-yuto"); zapis(r, **{"boot/vmlinuz-7.3.8": "pol"}); self.odloz(); self.assertEqual((self.vrch / F.NAZOV / "boot/vmlinuz-7.3.8").read_text(), "jadro8"); self.nainstaluj_yuto(); self.vrat(); self.assertEqual(list((r / "boot").iterdir()), [])

class Instalator(Disk):
    def test_oddiely_sa_nemazu(self):
        """Presne táto voľba predtým zmazala štartovací oddiel aj s Windows."""
        p = N(reused_mount_points=["/home"], removed_mount_points=["/boot", "bootloader"], reformatted_mount_points=["/"]); n = F.setrne(p); self.assertEqual((n.removed_mount_points, n.reused_mount_points, n.reformatted_mount_points), ([], ["/home", "/boot/efi"], ["/", "/boot"])); self.assertEqual(p.removed_mount_points, ["/boot", "bootloader"])
        cely = N(reused_mount_points=[], removed_mount_points=[], reformatted_mount_points=[]); self.assertIs(F.setrne(cely), cely)
        oba = F.setrne(N(reused_mount_points=["/home", "/boot/efi"], removed_mount_points=["/boot"], reformatted_mount_points=["/"])); self.assertEqual((oba.removed_mount_points, oba.reused_mount_points, oba.reformatted_mount_points), ([], ["/home", "/boot/efi"], ["/", "/boot"]))
    def test_system_nehlada_v_domove(self):
        zapis(self.vrch / "home/yuto/.local/share/containers/storage/overlay/x/diff", **{"etc/fstab": "/dev/cdrom /media/cdrom iso9660 ro 0 0\n"}); self.assertIsNone(F.koren_systemu(self.vrch)); self.assertIsNone(F.koren_systemu(self.vrch / "home")); self.assertEqual(F.koren_systemu(self.vrch / "root"), str(self.vrch / "root"))
        zapis(self.vrch / "stara", **{"etc/fstab": FSTAB, F.ZAPIS: "{}"}); self.assertIsNone(F.koren_systemu(self.vrch / "stara")); zapis(self.t / "y/ostree/deploy/default/deploy/a.0", **{"etc/fstab": "x"}); self.assertEqual(F.koren_systemu(self.t / "y"), str(self.t / "y/ostree/deploy/default/deploy/a.0"))
    def test_odklada_sa_len_ked_zvazok_ostava(self):
        volane = []; povodne = F.odloz, F.pripojene, F.ODLOZENA; self.addCleanup(lambda: [setattr(F, a, b) for a, b in zip(("odloz", "pripojene", "ODLOZENA"), povodne)]); F.odloz = lambda v, c: volane.append((v, sorted(c))) or F.NAZOV; F.ODLOZENA = self.t / "odkaz.json"; F.pripojene = contextlib.contextmanager(lambda z, v="ro": iter([z]))
        zv = N(id=1, type="btrfs volume", uuid=BTRFS, setup=lambda: None); koren, vnoreny, efi = N(id=2, type="btrfs subvolume", name="root", volume=zv), N(id=3, type="btrfs subvolume", name="root/var/lib/machines", volume=zv), N(id=4, type="partition", name="nvme0n1p1")
        disk = lambda *d: N(devicetree=N(actions=N(find=lambda **k: [N(device=x) for x in d]), teardown_all=lambda: None))
        F.pred_zmenou(disk(koren, vnoreny, efi)); self.assertEqual(volane, [(f"UUID={BTRFS}", ["root", "root/var/lib/machines"])]); self.assertEqual(json.loads(F.ODLOZENA.read_text()), {"nazov": F.NAZOV, "uuid": BTRFS})
        volane.clear(); F.pred_zmenou(disk(koren, vnoreny, zv, efi)); F.pred_zmenou(disk(efi)); self.assertEqual(volane, [])       # celý disk alebo prázdne miesto: nie je čo odkladať

class PoInstalatore(unittest.TestCase):
    """živé médium: vrátiť Fedoru sa smie, až keď sa inštalátor zavrie, a disk po ňom musí byť voľný"""
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.t = Path(t.name); p = mock.patch.object(F, "ZAMOK", self.t / "zamok"); p.start(); self.addCleanup(p.stop)
    def test_kym_bezi_nic_sa_nevracia(self):
        self.assertFalse(F.instaluje_sa(0))                # ešte ani raz nebežal
        with open(F.ZAMOK, "w") as f:
            fcntl.flock(f, fcntl.LOCK_EX); self.assertTrue(F.instaluje_sa(0))
            with mock.patch.object(F, "instaluje_sa", lambda: True), mock.patch.object(F, "beh", side_effect=AssertionError("na disk sa siahať nesmie")): self.assertEqual(F.prerusene(), [])
        self.assertFalse(F.instaluje_sa(0))
    def test_pocka_na_posledne_procesy(self):
        f = open(F.ZAMOK, "w"); fcntl.flock(f, fcntl.LOCK_EX); threading.Timer(.3, f.close).start(); self.assertFalse(F.instaluje_sa(5))
    def test_odpoji_len_disk_po_instalatore(self):
        m = self.t / "mounts"; m.write_text("/dev/sda1 /run/media btrfs rw 0 0\n/dev/nvme0n1p3 /var/mnt/sysimage btrfs rw 0 0\n/dev/nvme0n1p2 /var/mnt/sysimage/boot ext4 rw 0 0\n/dev/nvme0n1p3 /mnt/sysroot btrfs rw 0 0\n/dev/nvme0n1p1 /mnt/sysroot/boot/efi vfat rw 0 0\n/dev/sdb1 /mnt/sysimages ext4 rw 0 0\n")
        with mock.patch.object(F.subprocess, "run") as r: F.uvolni(m)
        self.assertEqual([x.args[0] for x in r.call_args_list], [["umount", x] for x in ("/mnt/sysroot/boot/efi", "/mnt/sysroot", "/var/mnt/sysimage/boot", "/var/mnt/sysimage")])      # najprv, čo je hlbšie

class Prenos(Disk):
    def setUp(self):
        super().setUp(); self.odloz(); self.n = self.t / "novy"; zapis(self.n, **{"etc/passwd": "root:x:0:0:root:/root:/bin/bash\n", "etc/shadow": "root:!:::::::\n", "etc/group": "root:x:0:\nwheel:x:10:\n", "etc/gshadow": "root:::\nwheel:::\n", "etc/subuid": "", "etc/subgid": "", "etc/fstab": "UUID=x /boot ext4 defaults 1 2", "etc/hostname": "yuto\n", "etc/locale.conf": "LANG=sk_SK.UTF-8\n", "usr/bin/bash": ""}); (self.n / "bin").symlink_to("usr/bin"); (self.n / "var/lib").mkdir(parents=True)
        self.novy_boot = self.t / "novy-boot"; (self.novy_boot / "grub2").mkdir(parents=True); self.domovy = []; self.chyby = ()
    def beh(self, *a, **k):
        if a[0] in self.chyby: raise F.Chyba(f"{a[0]} zlyhal")
        return "bash\n" if a[0] == "rpm" else "docker.service enabled disabled\nsshd.service enabled enabled\ngetty@.service enabled disabled\nsystemd-x.socket enabled disabled\n" if a[0] == "systemctl" else F.beh(*a, **k)
    def prenes(self): return F.prenes(self.vrch, F.NAZOV, self.n, self.novy_boot, BTRFS, ako=lambda kto, f, *a: self.domovy.append((kto.meno, f, a)), beh=self.beh)
    def test_ucet_s_heslom_a_pravami(self):
        self.prenes(); c = lambda p: (self.n / "etc" / p).read_text(); self.assertEqual(c("passwd").splitlines()[1:], ["yuto:x:1000:1000:Yuto:/var/home/yuto:/bin/bash"])      # zsh tu nie je; účet bez domova sa neprenáša
        self.assertIn("\nyuto:$y$j9T$hash:20000:0:99999:7:::\n", c("shadow")); self.assertIn("wheel:x:10:yuto\n", c("group")); self.assertIn("wheel:::yuto\n", c("gshadow")); self.assertIn("\nyuto:x:1000:\n", c("group")); self.assertNotIn("docker", c("group")); self.assertEqual((c("subuid"), c("subgid")), ("yuto:524288:65536\n",) * 2)
        self.assertEqual([(m, f) for m, f, _a in self.domovy], [("yuto", F.domov)]); self.assertEqual(self.domovy[0][2][:3], (self.vrch / "home/yuto", "/home/yuto", "sk_SK"))
    def test_siete_aplikacie_zariadenia_a_zoznamy(self):
        z = self.prenes(); self.assertEqual((z["neprenieslo"], z["aplikacie"], z["sluzby"], z["v_ponuke"], z["ludia"]), ([], 1, ["docker.service"], True, ["yuto"])); self.assertEqual(z["udaje"], [{"co": "zväzky Dockera", "kde": "/var/lib/docker/volumes", "kolko": 1}])
        for p in ("etc/NetworkManager/system-connections/Doma.nmconnection", "etc/udev/rules.d/70-stick.rules", "var/lib/flatpak/app/org.videolan.VLC/x", "var/usrlocal/bin/ollama", "var/lib/AccountsService/icons/yuto", "var/lib/systemd/linger/yuto"): self.assertTrue((self.n / p).is_file(), p)
        self.assertIn(f"UUID={BTRFS} /var/stara-fedora btrfs subvol=fedora-pred-yuto,ro,", (self.n / "etc/fstab").read_text()); self.assertTrue((self.n / "etc/fstab").read_text().startswith("UUID=x /boot ext4 defaults 1 2\n")); self.assertEqual((self.n / "etc/hostname").read_text(), "yuto\n")        # „fedora-linux“ nie je meno, ktoré si niekto vybral
        self.assertIs(F.zapis(self.vrch / F.NAZOV)["hotovo"], True); self.assertTrue(os.access(self.vrch / F.NAZOV / F.PRIKAZ, os.X_OK)); self.assertEqual(F.stav(self.n), z)
    def test_jedna_chyba_nezastavi_zvysok(self): self.chyby = ("rpm",); z = self.prenes(); self.assertEqual(z["neprenieslo"], [{"co": "zoznam programov", "preco": "rpm zlyhal"}]); self.assertEqual(z["aplikacie"], 1); self.assertIn("yuto", (self.n / "etc/passwd").read_text())
    def test_mena_su_v_reci_toho_kto_cita(self):
        """kto Fedoru vymenil po slovensky a potom si vybral angličtinu, nemá v nej vidieť slovenské mená, a naopak"""
        for pri in ("sk", "en"):
            with mock.patch.dict(os.environ, YUTO_JAZYK=pri): self.tearDown(); self.setUp(); self.chyby = ("rpm",); self.prenes()
            for rec, udaj, krok in (("sk", "zväzky Dockera", "zoznam programov"), ("en", "Docker volumes", "list of programs")):
                with self.subTest(pri=pri, rec=rec), mock.patch.dict(os.environ, YUTO_JAZYK=rec): s = F.stav(self.n); self.assertEqual(([x["co"] for x in s["udaje"]], [x["co"] for x in s["neprenieslo"]]), ([udaj], [krok]))
    def test_vlastne_meno_pocitaca_ostane(self): (self.vrch / F.NAZOV / "etc/hostname").write_text("dielna\n"); (self.vrch / F.NAZOV / "etc/localtime").symlink_to("../usr/share/zoneinfo/Asia/Tokyo"); self.prenes(); self.assertEqual((self.n / "etc/hostname").read_text(), "dielna\n"); self.assertEqual(os.readlink(self.n / "etc/localtime"), "../usr/share/zoneinfo/Asia/Tokyo")
    def test_po_prenose_sa_da_vratit(self):
        """čo si človek na disk pridal až po výmene, to návrat nezmaže"""
        self.nainstaluj_yuto(); self.prenes(); self.assertEqual(F.zapis(self.vrch / F.NAZOV)["nove"], ["var"]); zapis(self.vrch / "zaloha", x="moje"); self.vrat(); r = self.vrch / "root"; self.assertFalse((r / F.PRIKAZ).exists() or (r / F.ZAPIS).exists())
        self.assertEqual((r / "etc/fstab").read_text(), FSTAB); self.assertEqual(sorted(x.name for x in self.vrch.iterdir()), ["home", "root", "zaloha"])
    def test_klavesnica_pri_prihlaseni_ostane(self):
        o = self.vrch / F.NAZOV; zapis(o, **{"etc/vconsole.conf": 'KEYMAP="sk-qwerty"\nFONT="eurlatgr"\n', "etc/X11/xorg.conf.d/00-keyboard.conf": 'Option "XkbVariant" "qwerty"\n'}); zapis(self.n, **{"etc/vconsole.conf": "KEYMAP=us\nXKBLAYOUT=us\nFONT=ter\n"}); self.assertEqual(self.prenes()["neprenieslo"], [])
        self.assertEqual((self.n / "etc/vconsole.conf").read_text(), 'KEYMAP="sk-qwerty"\nFONT=ter\n'); self.assertIn("qwerty", (self.n / "etc/X11/xorg.conf.d/00-keyboard.conf").read_text())

class Ponuka(Disk):
    def test_startuje_najnovsie_jadro_z_odlozenej_fedory(self):
        self.odloz(); t = F.ponuka(self.vrch / F.NAZOV, F.NAZOV, BTRFS); self.assertIn("menuentry 'Fedora Linux 45 (Workstation Edition)' ", t); self.assertIn(f"  search --no-floppy --fs-uuid --set=root {BTRFS}\n", t)
        self.assertIn(f"  linux /fedora-pred-yuto/boot/vmlinuz-7.3.10 root=UUID={BTRFS} ro rootflags=subvol=fedora-pred-yuto rhgb quiet systemd.gpt_auto=no\n  initrd /fedora-pred-yuto/boot/initramfs-7.3.10.img\n", t); self.assertLess(t.index("save_env yuto_start"), t.index("search"))
        if shutil.which("grub2-script-check"): f = self.t / "p.cfg"; f.write_text(t); self.assertEqual(subprocess.run(["grub2-script-check", f], capture_output=True, text=True).stderr, "")
    def test_predvolene_jadro_ma_prednost(self): (self.boot / "grub2/grubenv").write_text("# GRUB Environment Block\nsaved_entry=abc-7.3.8\n"); self.odloz(); self.assertIn("/vmlinuz-7.3.8 ", F.ponuka(self.vrch / F.NAZOV, F.NAZOV, BTRFS))
    def test_bez_jadra_sa_to_povie(self): [f.unlink() for f in self.boot.glob("vmlinuz-7*")]; self.odloz(); self.assertRaises(F.Chyba, F.ponuka, self.vrch / F.NAZOV, F.NAZOV, BTRFS)
    def test_cudzie_znaky_v_ponuke_nic_nespustia(self): (self.vrch / "root/usr/lib/os-release").write_text("PRETTY_NAME=\"x' { reboot }\"\n"); self.odloz(); self.assertIn("menuentry 'x'\\'' { reboot }' --class", F.ponuka(self.vrch / F.NAZOV, F.NAZOV, BTRFS))

class Zoznamy(unittest.TestCase):
    def test_programy_len_tie_co_si_pridal_clovek(self):
        with tempfile.TemporaryDirectory() as t:
            zapis(Path(t) / "usr/lib/sysimage/libdnf5", **{"packages.toml": 'version = "1.0"\n[packages]\n' + "".join(f'"{n}" = {{reason = "{r}"}}\n' for n, r in (("steam.i686", "User"), ("btop.x86_64", "User"), ("bash.x86_64", "User"), ("glibc.x86_64", "Dependency"), ("kernel-devel.x86_64", "User"), ("kmod-nvidia-7.3.8-300.fc45.x86_64.x86_64", "User"), ("rpmfusion-free-release.noarch", "User"))), "nevras.toml": 'version = "1.0"\n[nevras]\n"steam-1.0.0.85-1.fc45.i686" = {from_repo = "rpmfusion-nonfree-steam"}\n"btop-1.4.6-1.fc45.x86_64" = {from_repo = "fedora"}\n'})
            self.assertEqual(F.programy(Path(t), {"bash"}), [("btop", "fedora"), ("steam", "rpmfusion-nonfree-steam")])
    def test_sluzby(self): self.assertEqual(F.sluzby("docker.service    enabled disabled\ncups.socket enabled enabled\ngetty@.service enabled disabled\nsystemd-x.socket enabled disabled\nollama.service enabled disabled\n"), ["docker.service", "ollama.service"])

VYPIS = """[/]
x=1

[org/gnome/desktop/input-sources]
sources=[('xkb', 'sk+qwertz')]

[org/gnome/desktop/interface]
color-scheme='prefer-dark'
cursor-theme='Win11OSX'
gtk-theme='WhiteSur-Dark'
text-scaling-factor=1.25

[org/gnome/desktop/peripherals/mouse]
speed=-0.4

[org/gnome/desktop/background]
picture-uri='file:///a.png'

[org/gnome/shell]
enabled-extensions=['openbar@neuromorph']

[org/gnome/shell/extensions/openbar]
bartype='Floating'

[org/gnome/TextEditor]
style-scheme='Adwaita-dark'
wrap-text=false
"""
class Domov(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name); self.vzor = json.loads((pomoc.KOREN / "system/etc/skel/.claude/settings.json").read_text())
        zapis(self.d, **{".config/gtk-4.0/gtk.css": "/* WhiteSur */", ".config/gtk-3.0/settings.ini": "[Settings]\ngtk-theme-name=WhiteSur", ".config/gtk-3.0/bookmarks": "file:///home/yuto/Documents\n", ".config/user-dirs.locale": "en_US", ".claude/projects/-home-yuto-Documents-Web/a.jsonl": "{}", ".claude/projects/-home-yutoB/b.jsonl": "{}",
            ".claude.json": json.dumps({"oauthAccount": {"x": 1}, "projects": {"/home/yuto/Documents/Web": {"hasTrustDialogAccepted": True}, "/srv/x": {}}}), ".claude/settings.json": json.dumps({"theme": "auto", "hooks": {"PreToolUse": []}, "permissions": {"allow": ["Bash(ls)"]}})})
    def domov(self): F.domov(self.d, "/home/yuto", "sk_SK", self.vzor)
    def test_vyber_nastaveni(self):
        t = F.prebrat(VYPIS); [self.assertIn(x, t) for x in ("sources=[('xkb', 'sk+qwertz')]", "color-scheme='prefer-dark'", "text-scaling-factor=1.25", "speed=-0.4", "wrap-text=false")]; [self.assertNotIn(x, t) for x in ("WhiteSur", "Win11OSX", "openbar", "picture-uri", "style-scheme", "org/gnome/shell")]
    @unittest.skipUnless(shutil.which("dconf"), "nie je dconf")
    def test_nastavenia_plochy_maju_dva_systemy_kazdy_svoje(self):
        c = self.d / ".config"; (c / "dconf").mkdir(); k = self.d / "k"; k.mkdir(); (k / "a").write_text(VYPIS); subprocess.run(["dconf", "compile", c / "dconf/user", k], check=True); stara = (c / "dconf/user").read_bytes(); self.domov(); self.assertEqual((c / "dconf/fedora").read_bytes(), stara)
        (self.d / "profil").write_text("user-db:user\n"); v = subprocess.run(["dconf", "dump", "/"], env=os.environ | {"DCONF_PROFILE": str(self.d / "profil"), "XDG_CONFIG_HOME": str(c), "XDG_RUNTIME_DIR": str(self.d)}, capture_output=True, text=True, check=True).stdout; self.assertIn("speed=-0.4", v); self.assertIn("color-scheme='prefer-dark'", v); self.assertNotIn("openbar", v); self.assertNotIn("WhiteSur", v)
        F.domov_spat(self.d, "/home/yuto"); self.assertEqual((c / "dconf/user").read_bytes(), stara); self.assertFalse((c / "dconf/fedora").exists())
    def test_historia_a_dovera_claude_code(self):
        self.domov(); p = self.d / ".claude/projects"; self.assertTrue((p / "-var-home-yuto-Documents-Web/a.jsonl").is_file()); self.assertEqual(os.readlink(p / "-home-yuto-Documents-Web"), "-var-home-yuto-Documents-Web"); self.assertTrue((p / "-home-yuto-Documents-Web/a.jsonl").is_file()); self.assertFalse((p / "-home-yutoB").is_symlink())
        j = json.loads((self.d / ".claude.json").read_text()); self.assertEqual(sorted(j["projects"]), ["/home/yuto/Documents/Web", "/srv/x", "/var/home/yuto/Documents/Web"]); self.assertTrue(j["projects"]["/var/home/yuto/Documents/Web"]["hasTrustDialogAccepted"]); self.assertEqual(j["oauthAccount"], {"x": 1})
        s = json.loads((self.d / ".claude/settings.json").read_text()); self.assertEqual(s["theme"], "custom:yuto"); self.assertEqual(s["hooks"], {"PreToolUse": []}); self.assertEqual(s["permissions"]["allow"][0], "Bash(ls)"); self.assertIn("Bash(yuto spravca *)", s["permissions"]["allow"])
    def test_dvakrat_je_to_iste_ako_raz(self): self.domov(); a = odtlacok(self.d); self.domov(); b = odtlacok(self.d); [x.pop(".config/yuto/z-fedory.json") for x in (a, b)]; self.assertEqual(a, b)
    def test_po_kazdej_vymene_privita(self):                # kto sa k Fedore vrátil a vymenil ju znova, má tiež vidieť, čo sa neprenieslo
        z = self.d / ".config/yuto/vitaj-hotovo"; z.parent.mkdir(parents=True, exist_ok=True); z.touch(); self.domov(); self.assertFalse(z.exists())
    def test_vlastna_tema_ostane(self): p = self.d / ".claude/settings.json"; p.write_text('{"theme": "custom:moja"}'); self.domov(); self.assertEqual(json.loads(p.read_text())["theme"], "custom:moja")
    def test_pokazene_nastavenie_sa_nemeni(self): p = self.d / ".claude/settings.json"; p.write_text('{"theme": '); self.domov(); self.assertEqual(p.read_text(), '{"theme": ')
    def test_prazdny_domov(self):
        with tempfile.TemporaryDirectory() as t: F.domov(Path(t), "/home/yuto", "sk_SK", self.vzor); F.domov_spat(Path(t), "/home/yuto"); self.assertEqual([str(x.relative_to(t)) for x in sorted(Path(t).rglob("*")) if x.is_file()], [])
    def test_naspat_do_fedory(self):
        c, p = self.d / ".config", self.d / ".claude/projects"; stare = odtlacok(p); self.domov(); zapis(p, **{"-var-home-yuto-Nove/n.jsonl": "{}"}); self.assertFalse((c / "gtk-4.0").exists()); self.assertEqual([x.name for x in (c / "gtk-3.0").iterdir()], ["bookmarks"]); self.assertEqual((c / "user-dirs.locale").read_text(), "sk_SK"); zapis(c, **{"gtk-4.0/gtk.css": "/* YUTO */", "gtk-3.0/settings.ini": "yuto"}); F.domov_spat(self.d, "/home/yuto")
        self.assertEqual(((c / "gtk-4.0/gtk.css").read_text(), (c / "gtk-4.0.yuto/gtk.css").read_text(), (c / "user-dirs.locale").read_text()), ("/* WhiteSur */", "/* YUTO */", "en_US")); self.assertIn("WhiteSur", (c / "gtk-3.0/settings.ini").read_text()); self.assertEqual(json.loads((self.d / ".claude/settings.json").read_text())["theme"], "auto"); self.assertFalse((c / "gtk-3.0.fedora").exists() or (c / "yuto/z-fedory.json").exists())
        po = odtlacok(p); self.assertEqual({k: v for k, v in po.items() if "Nove" not in k}, stare); self.assertTrue((p / "-home-yuto-Nove/n.jsonl").exists())      # aj história projektov, ktoré vznikli až v YUTO OS
    def test_naspat_nenecha_v_claude_code_nic_z_yuto(self):
        subory = [self.d / x for x in (".claude.json", ".claude/settings.json")]; pred = [x.read_bytes() for x in subory]; self.domov(); self.assertNotEqual([x.read_bytes() for x in subory], pred); F.domov_spat(self.d, "/home/yuto")
        self.assertEqual(json.loads(subory[0].read_text()), json.loads(pred[0])); self.assertEqual(subory[1].read_bytes(), pred[1]); self.assertEqual(list(self.d.rglob("*.pred-yuto")), [])
    def test_nastavenia_za_odkazom(self):
        """kto si nastavenia drží v inom priečinku a sem dal len odkaz, tomu odkaz ostane"""
        s = self.d / ".claude/settings.json"; inde = self.d / "dotfiles.json"; s.rename(inde); s.symlink_to(inde); pred = inde.read_bytes(); self.domov(); self.assertTrue(s.is_symlink()); self.assertIn("custom:yuto", inde.read_text()); F.domov_spat(self.d, "/home/yuto"); self.assertTrue(s.is_symlink()); self.assertEqual(inde.read_bytes(), pred)
    def test_naspat_necha_co_si_clovek_v_yuto_zmenil(self):
        s, j = self.d / ".claude/settings.json", self.d / ".claude.json"; self.domov(); a = json.loads(s.read_text()); a["model"] = "opus"; a["preferredNotifChannel"] = "terminal_bell"; a["permissions"]["allow"].append("Bash(npm test)"); s.write_text(json.dumps(a))
        b = json.loads(j.read_text()); b["projects"]["/var/home/yuto/Documents/Web"]["mcpServers"] = {"x": 1}; b["projects"]["/var/home/yuto/Projects/Nove"] = {"hasTrustDialogAccepted": True}; j.write_text(json.dumps(b)); F.domov_spat(self.d, "/home/yuto")
        self.assertEqual(json.loads(s.read_text()), {"theme": "auto", "hooks": {"PreToolUse": []}, "permissions": {"allow": ["Bash(ls)", "Bash(npm test)"]}, "model": "opus", "preferredNotifChannel": "terminal_bell"})
        self.assertEqual(json.loads(j.read_text())["projects"], {"/home/yuto/Documents/Web": {"hasTrustDialogAccepted": True, "mcpServers": {"x": 1}}, "/srv/x": {}, "/home/yuto/Projects/Nove": {"hasTrustDialogAccepted": True}})

if __name__ == "__main__": unittest.main()
