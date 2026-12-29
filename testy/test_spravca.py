"""os.yuto.System: kým bootc pripravuje alebo ukladá verziu, drží zámok a na otázku o stave by odpovedal až po nej."""
import json
import tempfile
import types
import unittest
from unittest import mock
from pathlib import Path
from gi.repository import GLib
from pomoc import *  # noqa: F401,F403
from yuto import spravca, verzie

def stav(teraz, dalsia=None):
    o = lambda x: {"image": {"image": {"image": x}}} if x else None
    return {"status": {"booted": o(teraz), "staged": o(dalsia), "rollback": None}}

class PodZamkom(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.addCleanup(self.d.cleanup); self.sklad = verzie.Sklad(Path(self.d.name)); self.sklad.prva("localhost/yuto-os:0.1", 1.0)
        self.s = spravca.System(None, self.sklad); self.s._postup = lambda *_: None; self.s._beh = self.beh; self.stav = stav("localhost/yuto-os:0.1"); self.zamok = False; self.odpovede = []; self.zlyha = ""
        x = mock.patch.object(spravca, "bez", self.bez); x.start(); self.addCleanup(x.stop)
    def bez(self, argv, **_):
        if argv[:2] == ["bootc", "status"]: self.assertFalse(self.zamok, "otázka na stav čaká na zámok"); return types.SimpleNamespace(stdout=json.dumps(self.stav), stderr="", returncode=0)
        if argv[0] == "bootc": self.beh(argv)
        return types.SimpleNamespace(stdout="[]", stderr="", returncode=0)
    def beh(self, argv, *_):
        """bootc drží zámok a práve vtedy si niekto otvorí zoznam verzií"""
        if argv[0] != "bootc": return
        self.zamok = True; self.odpovede.append((argv[1], verzie.beziace(self.s._bootc())["dalsia"])); self.zamok = False
        if argv[1] == self.zlyha: raise RuntimeError("nejde to")
        if argv[1] == "switch": self.stav = stav("localhost/yuto-os:0.1", argv[-1])
    def postav(self): n = self.sklad.nova("Skúška", "ty", [], 2.0, None, 1); self.s.stavba = {"verzia": n}; self.s._stavaj(n, False); return n
    def test_zoznam_necaka_na_stavbu(self):
        n = self.postav(); self.assertEqual(self.odpovede, [("image", ""), ("switch", "")]); self.assertEqual(self.sklad.daj(n)["stav"], "pripravena")
        self.assertEqual(verzie.beziace(self.s._bootc())["dalsia"], "localhost/yuto-os:v2")          # po stavbe zasa platí to, čo povie bootc
    def test_zoznam_necaka_na_navrat(self):
        self.stav["status"]["rollback"] = stav("localhost/yuto-os:v2")["status"]["booted"]; self.sklad.nova("Skúška", "ty", [], 2.0, None, 1); self.s._vrat(2)
        self.assertEqual(self.odpovede, [("rollback", "")]); self.stav = stav("localhost/yuto-os:v2"); self.assertEqual(verzie.beziace(self.s._bootc())["teraz"], "localhost/yuto-os:v2")
    def test_po_nepodarenej_stavbe_sa_pyta_znova(self):
        self.zlyha = "switch"; n = self.postav(); self.assertEqual(self.sklad.daj(n)["stav"], "zlyhala"); self.stav = stav("localhost/yuto-os:v7"); self.assertEqual(verzie.beziace(self.s._bootc())["teraz"], "localhost/yuto-os:v7")

class Odpocinok(unittest.TestCase):
    """bez práce sa služba po chvíli vypne, nie však, kým je na obrazovke žiadosť o heslo: človek mohol odísť od počítača"""
    def setUp(self):
        for x in ("bus_watch_name_on_connection", "bus_unwatch_name"): p = mock.patch.object(spravca.Gio, x); p.start(); self.addCleanup(p.stop)
        self.vypla = []; self.hovory = []; self.povedal = []; self.s = spravca.System(types.SimpleNamespace(quit=lambda: self.vypla.append(True)), object())
        self.s.bus = types.SimpleNamespace(call=lambda *a: self.hovory.append(a[-1]), call_finish=lambda r: r())
        self.s._over(":1.5", "os.yuto.System.postav", True, "Rýchlejší štart", "+ RUN true", "Systém", self.povedal.append)
    def o_hodinu(self): self.s.naposledy -= 3600; self.s._odpocinok()
    def odpovedz(self, r): self.hovory.pop()(self.s.bus, r)
    def test_kym_caka_na_heslo_nevypne_sa(self):
        self.o_hodinu(); self.o_hodinu(); self.assertEqual(self.vypla, [])
        self.odpovedz(lambda: GLib.Variant("((bba{ss}))", ((True, False, {}),))); self.assertEqual(self.povedal, [None])
        self.s._odpocinok(); self.assertEqual(self.vypla, [], "po odpovedi ešte len začne pracovať"); self.o_hodinu(); self.assertEqual(self.vypla, [True])
    def test_po_zrusenej_ziadosti_sa_vypne(self):
        def zrusena(): raise GLib.Error("Cancelled")
        self.odpovedz(zrusena); self.assertEqual(self.povedal, ["Žiadosť sa zrušila."]); self.o_hodinu(); self.assertEqual(self.vypla, [True])

if __name__ == "__main__": unittest.main()
