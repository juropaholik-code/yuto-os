import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from pomoc import *  # noqa: F401,F403
from gi.repository import Gio
from yuto import prikaz, sluzba, spravca

def podpisy(xml): return {m.name: "(" + "".join(a.signature for a in m.in_args) + ")" for i in Gio.DBusNodeInfo.new_for_xml(xml).interfaces for m in i.methods}
OPIS = {"os.yuto.Praca": podpisy(sluzba.XML), "os.yuto.System": podpisy(spravca.XML)}

class TPrikaz(unittest.TestCase):
    """príkaz yuto volá služby presne tak, ako ich samy opisujú"""
    ODPOVEDE = {"Zadaj": ("ok", ""), "Spusti": (0,), "Verzie": (json.dumps({"verzie": [{"verzia": 1, "cas": 0, "popis": "Inštalácia", "teraz": True, "dalsia": False, "stav": "pripravena"}], "stavia": 0}),), "NovyProjekt": ("",), "Get": (json.dumps({"zhrnutie": "", "prace": []}),)}
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.dom = Path(self.d.name); (self.dom / "Projekty/Rozvrh").mkdir(parents=True); self.volania = []; self.povodne = (prikaz.volaj, os.environ.get("HOME")); os.environ["HOME"] = str(self.dom); prikaz.volaj = self.volaj
        self.kde = os.getcwd(); os.chdir(self.dom / "Projekty/Rozvrh")
    def tearDown(self): os.chdir(self.kde); prikaz.volaj = self.povodne[0]; os.environ["HOME"] = self.povodne[1]; self.d.cleanup()
    def volaj(self, kam, metoda, arg=None, navrat=None, fdy=None, cas=-1):
        self.volania.append((metoda, arg.unpack() if arg is not None else ()))
        if metoda != "Get": self.assertEqual(arg.get_type_string() if arg is not None else "()", OPIS[kam[3]][metoda], metoda)
        return self.ODPOVEDE.get(metoda, ())
    def spusti(self, *a):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e): k = prikaz.main(list(a))
        return k, o.getvalue(), e.getvalue()
    def test_kazdy_prikaz(self):
        for a in (["stav"], ["zadaj", "oprav to"], ["zadaj", "x", "--projekt", "Rozvrh"], ["pauza"], ["pokracuj"], ["verzie"], ["vrat", "1"], ["novy", "Web"]): self.assertEqual(self.spusti(*a)[0], 0, a)
    def test_spravca(self):
        k, o, e = self.spusti("spravca", "--dovod", "Aby išla tlač", "--", "systemctl", "enable", "cups"); self.assertEqual((k, e), (0, ""))
        m, a = self.volania[0]; self.assertEqual((m, a[0], a[2], a[3], len(a[4])), ("Spusti", ["systemctl", "enable", "cups"], "Aby išla tlač", "Rozvrh", 2)); self.assertEqual(self.volania[1], ("Zapis", ("spravca", "Aby išla tlač", "systemctl enable cups", "ok", "Rozvrh")))
    def test_spravca_vrati_kod_prikazu(self): self.ODPOVEDE = {**self.ODPOVEDE, "Spusti": (3,)}; self.assertEqual(self.spusti("spravca", "--dovod=Skúška kódu", "--", "false")[0], 3); self.assertEqual(self.volania[1][1][3], "chyba")
    def test_zamietnute(self):
        def nie(*a, **k):
            if a[1] == "Spusti": raise prikaz.Koniec("Človek to nepovolil.", 126)
            return self.volaj(*a, **k)
        prikaz.volaj = nie; k, _o, e = self.spusti("spravca", "--dovod", "Skúška odmietnutia", "id"); self.assertEqual((k, e.strip()), (126, "Človek to nepovolil.")); self.assertEqual(self.volania[0][1][3], "zamietnute")
    def test_stara_fedora(self):
        from yuto import fedora as F
        self.addCleanup(setattr, F, "stav", F.stav); self.addCleanup(setattr, F, "zmaz", F.zmaz); self.addCleanup(setattr, os, "geteuid", os.geteuid); F.stav = lambda: None; k, _o, e = self.spusti("fedora"); self.assertEqual(k, 1); self.assertIn("nie je odložená", e)
        F.stav = lambda: {"vydanie": "Fedora Linux 45", "kedy": "2026-12-02", "aplikacie": 23, "neprenieslo": [{"co": "siete", "preco": "cp: chyba"}], "programy": ["btop"], "sluzby": ["docker.service"], "udaje": [{"co": "zväzky Dockera", "kde": "/var/lib/docker/volumes", "kolko": 390}], "v_ponuke": True}
        k, o, _e = self.spusti("fedora"); self.assertEqual(k, 0); [self.assertIn(x, o) for x in ("od 2. 12. 2026", "Flathubu (23)", "siete (cp: chyba)", "programy.txt", "docker\n", "/var/stara-fedora/var/lib/docker/volumes", "sudo naspat-na-fedoru")]
        # zmazanie ide cez okno s heslom a povie, čo sa stratí; až ako správca naozaj maže
        os.geteuid = lambda: 1000; self.volania.clear(); self.spusti("fedora", "zmaz"); argv, _cwd, dovod, _p, _f = self.volania[0][1]; self.assertEqual(argv, ["yuto", "fedora", "zmaz"]); self.assertIn("vrátiť sa k nej už nepôjde", dovod); self.assertIn("zväzky Dockera", dovod)
        os.geteuid = lambda: 0; zmazane = []; F.zmaz = lambda: zmazane.append(1); self.volania.clear(); self.assertEqual(self.spusti("fedora", "zmaz")[0], 0); self.assertEqual((zmazane, self.volania), ([1], [])); F.zmaz = lambda: (_ for _ in ()).throw(F.Chyba("Práve z nej beží počítač.")); k, _o, e = self.spusti("fedora", "zmaz"); self.assertEqual(k, 1); self.assertIn("Práve z nej", e)
    def test_zly_zapis(self):
        for a in (["spravca", "ls"], ["spravca", "--dovod", ""], ["vrat"], ["vrat", "x"], ["zadaj"], ["neznamy"]): self.assertEqual(self.spusti(*a)[0], 2, a)
    def test_hlasenie_bez_technickej_predpony(self):
        e = prikaz.preloz(Gio.DBusError.new_for_dbus_error("os.yuto.System.Nepovolene", "Človek to nepovolil.")); self.assertEqual((str(e), e.kod), ("Človek to nepovolil.", 126))
        e = prikaz.preloz(Gio.DBusError.new_for_dbus_error("os.yuto.System.Chyba", "Taká verzia tu nie je.")); self.assertEqual((str(e), e.kod), ("Taká verzia tu nie je.", 1))
        e = prikaz.preloz(Gio.DBusError.new_for_dbus_error("org.freedesktop.DBus.Error.ServiceUnknown", "The name is not activatable")); self.assertEqual((str(e), e.kod), ("Služba YUTO OS neodpovedá: The name is not activatable", 1))
    def test_pomoc(self): self.assertIn("yuto spravca", self.spusti("pomoc")[1])
if __name__ == "__main__": unittest.main()
