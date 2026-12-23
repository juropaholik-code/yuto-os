import datetime
import io
import json
import os
import tarfile
import tempfile
import unittest
from pathlib import Path
from pomoc import *  # noqa: F401,F403
from yuto import verzie
from yuto import verzie as v

BEH = {"status": {"booted": {"image": {"image": {"image": "localhost/yuto-os:v2", "transport": "containers-storage"}, "version": "0.1", "timestamp": "2026-12-22T09:00:00Z", "imageDigest": "sha256:b"}}, "staged": {"image": {"image": {"image": "localhost/yuto-os:v3", "transport": "containers-storage"}, "imageDigest": "sha256:c"}}, "rollback": {"image": {"image": {"image": "localhost/yuto-os:0.1", "transport": "registry"}, "imageDigest": "sha256:a"}}}}

class Recept(unittest.TestCase):
    def test_zmeny_su_uplne(self):
        a = {"Containerfile": "FROM localhost/yuto-os:zaklad\nRUN dnf -y install gimp\n"}; b = {"Containerfile": "FROM localhost/yuto-os:zaklad\nRUN dnf -y install gimp hplip\n", "subory/etc/x.conf": "a=1\n"}
        self.assertEqual(v.zmeny(a, b), ["- RUN dnf -y install gimp", "+ RUN dnf -y install gimp hplip", "+ [subory/etc/x.conf] a=1"]); self.assertEqual(v.zmeny(a, a), []); self.assertEqual(v.zmeny(b, a), ["- RUN dnf -y install gimp hplip", "+ RUN dnf -y install gimp", "- [subory/etc/x.conf] a=1"])
    def test_neviditelne_znaky_v_recepte_vidno(self): self.assertEqual(v.zmeny({"Containerfile": ""}, {"Containerfile": "RUN echo \u202eabc\r\n"}), ["+ RUN echo \\u202eabc\\x0d"])
    def test_binarny_subor_sa_spomenie(self): self.assertEqual(v.zmeny({}, {"a.bin": None}), ["+ [a.bin] (binárny súbor)"])
    def test_kontrola_zakladu(self):
        self.assertIsNone(v.skontroluj({"Containerfile": "# komentár\nARG X=1\nFROM localhost/yuto-os:zaklad\nRUN x\n"}))
        for z in ({}, {"Containerfile": ""}, {"Containerfile": "RUN x"}, {"Containerfile": "FROM docker.io/library/fedora\n"}, {"Containerfile": "FROM a AS x\nFROM localhost/yuto-os:zaklad\nFROM quay.io/zle/x\n"}): self.assertTrue(v.skontroluj(z), z)
        self.assertIsNone(v.skontroluj({"Containerfile": "FROM quay.io/x/nastroj AS n\nFROM localhost/yuto-os:zaklad\nCOPY --from=n /a /a\n"}))

class Archiv(unittest.TestCase):
    def setUp(self): self.d = tempfile.TemporaryDirectory(); self.k = Path(self.d.name)
    def tearDown(self): self.d.cleanup()
    def tar(self, *polozky):
        b = io.BytesIO()
        with tarfile.open(fileobj=b, mode="w") as t:
            for m, o, druh in polozky:
                i = tarfile.TarInfo(m); i.type = druh
                if druh == tarfile.REGTYPE: i.size = len(o)
                else: i.linkname = o.decode()
                t.addfile(i, io.BytesIO(o) if druh == tarfile.REGTYPE else None)
        return b.getvalue()
    def test_rozbali_a_precita(self): v.rozbal(self.tar(("Containerfile", b"FROM x\n", tarfile.REGTYPE), ("subory/a", b"\xff\x00", tarfile.REGTYPE)), self.k / "z"); self.assertEqual(v.precitaj(self.k / "z"), {"Containerfile": "FROM x\n", "subory/a": None})
    def test_nebezpecny_archiv_odmietne(self):
        for p in (("../von", b"x", tarfile.REGTYPE), ("/etc/x", b"x", tarfile.REGTYPE), ("a", b"/etc/shadow", tarfile.SYMTYPE), ("a", b"../../x", tarfile.LNKTYPE), ("a", b"", tarfile.CHRTYPE), ("a", b"", tarfile.FIFOTYPE)):
            with self.assertRaises(v.ZlyRecept, msg=p[0]): v.rozbal(self.tar(p), self.k / "z")
        self.assertFalse((self.k / "von").exists())
        with self.assertRaises(v.ZlyRecept): v.rozbal(b"toto nie je tar", self.k / "y")
    def test_zabalenie_vynecha_git_a_odkazy(self):
        p = self.k / "System"; (p / ".git").mkdir(parents=True); (p / ".git/x").write_text("1"); (p / "Containerfile").write_text("FROM x\n"); (p / "subory").mkdir(); (p / "subory/a").write_text("1"); os.symlink("/etc/shadow", p / "odkaz"); (p / "CLAUDE.md").write_text("n")
        v.rozbal(v.zabal(p), self.k / "z"); self.assertEqual(sorted(v.precitaj(self.k / "z")), ["Containerfile", "subory/a"])

class Zoznam(unittest.TestCase):
    def setUp(self): self.d = tempfile.TemporaryDirectory(); self.s = v.Sklad(Path(self.d.name))
    def tearDown(self): self.d.cleanup()
    def test_bootc_stav(self): self.assertEqual(v.beziace(BEH), {"teraz": "localhost/yuto-os:v2", "dalsia": "localhost/yuto-os:v3", "predtym": "localhost/yuto-os:0.1", "spat": False}); self.assertEqual(v.beziace({}), {"teraz": "", "dalsia": "", "predtym": "", "spat": False}); self.assertEqual(v.beziace({"status": {"booted": None}})["teraz"], "")
    def test_navrat_ktory_caka_na_restart(self):
        b = v.beziace({"status": {**BEH["status"], "staged": None, "rollbackQueued": True}}); self.assertEqual((b["teraz"], b["dalsia"], b["spat"]), ("localhost/yuto-os:v2", "localhost/yuto-os:0.1", True))
    def test_najkratsia_cesta_k_verzii(self):
        o = {f"localhost/yuto-os:{x}" for x in ("0.1", "v2", "v3")}; b = v.beziace({"status": {**BEH["status"], "staged": None}}); c = v.beziace({"status": {**BEH["status"], "staged": None, "rollbackQueued": True}})
        self.assertEqual(v.cesta_k("localhost/yuto-os:0.1", b, o), ["bootc", "rollback"]); self.assertEqual(v.cesta_k("localhost/yuto-os:0.1", b, set()), ["bootc", "rollback"]); self.assertIsNone(v.cesta_k("localhost/yuto-os:0.1", c, o))
        self.assertEqual(v.cesta_k("localhost/yuto-os:v3", b, o), ["bootc", "switch", "--transport", "containers-storage", "localhost/yuto-os:v3"])
        self.assertEqual(v.cesta_k("localhost/yuto-os:v2", v.beziace(BEH), o), ["rpm-ostree", "cleanup", "-p"]); self.assertEqual(v.cesta_k("localhost/yuto-os:v2", c, o), ["bootc", "rollback"])
        with self.assertRaises(ValueError): v.cesta_k("localhost/yuto-os:v9", b, o)
    def test_prva_a_dalsie(self):
        self.s.prva("localhost/yuto-os:0.1", 100); self.s.prva("ine", 200); self.assertEqual(self.s.vsetky()[0]["obraz"], "localhost/yuto-os:0.1"); self.assertEqual(self.s.dalsia(), 2)
        n = self.s.nova("Pridaj tlačiareň", "claude", ["+ RUN dnf -y install hplip"], 300, Path("/neexistuje")); self.assertEqual(n, 2); self.assertEqual(self.s.dalsia(), 3); self.s.uprav(2, stav="pripravena"); self.assertEqual(self.s.daj(2)["stav"], "pripravena"); self.assertIsNone(self.s.daj(9))
    def test_zoznam_oznaci_teraz_a_dalsiu(self):
        self.s.prva("localhost/yuto-os:0.1", 100); self.s.nova("A", "claude", [], 200, None); self.s.uprav(2, stav="pripravena"); self.s.nova("B", "ty", [], 300, None); self.s.uprav(3, stav="pripravena"); self.s.nova("C", "ty", [], 400, None); self.s.uprav(4, stav="zlyhala")
        z = self.s.prehlad(v.beziace(BEH), {"localhost/yuto-os:v2", "localhost/yuto-os:v3"}); self.assertEqual([(x["verzia"], x["teraz"], x["dalsia"], x["da_sa"]) for x in z], [(4, False, False, False), (3, False, True, False), (2, True, False, False), (1, False, False, True)])
        z = self.s.prehlad({"teraz": "localhost/yuto-os:v3", "dalsia": "", "predtym": ""}, {"localhost/yuto-os:v2", "localhost/yuto-os:v3"}); self.assertEqual({x["verzia"]: x["da_sa"] for x in z}, {4: False, 3: False, 2: True, 1: False})
    def test_poskodeny_zaznam_nevadi(self): self.s.prva("x", 1); (self.s.k / "7").mkdir(); (self.s.k / "7/meta.json").write_text("{"); self.assertEqual([x["verzia"] for x in self.s.vsetky()], [1]); self.assertEqual(self.s.dalsia(), 8); json.dumps(self.s.prehlad(v.beziace({}), set()))
    def test_stare_na_zmazanie(self):
        self.s.prva("localhost/yuto-os:0.1", 1)
        for i in range(12): n = self.s.nova(str(i), "ty", [], i, None); self.s.uprav(n, stav="pripravena")
        z = self.s.stare({"teraz": "localhost/yuto-os:v2", "dalsia": "", "predtym": "localhost/yuto-os:v3"}, nechaj=6); self.assertEqual(z, [4, 5, 6, 7])
    def _verzia(self, n, recept):
        z = Path(self.d.name) / f"docas{n}"; z.mkdir()
        for c, t in recept.items(): (z / c).parent.mkdir(parents=True, exist_ok=True); (z / c).write_text(t)
        self.assertEqual(self.s.nova(f"v{n}", "claude", [], n, z), n); self.s.uprav(n, stav="pripravena")
    def test_na_co_sa_nadvazuje(self):
        """po návrate na v2 sa ďalšia zmena stavia z receptu v2, nie z naposledy postaveného"""
        self.s.prva("localhost/yuto-os:0.1", 1); self._verzia(2, {"Containerfile": "dva"}); self._verzia(3, {"Containerfile": "tri"}); r = lambda t, d="": v.precitaj(self.s.zaklad_zdroj({"teraz": t, "dalsia": d, "predtym": ""}))
        self.assertEqual(r("localhost/yuto-os:v3"), {"Containerfile": "tri"}); self.assertEqual(r("localhost/yuto-os:v2"), {"Containerfile": "dva"}); self.assertEqual(r("localhost/yuto-os:v2", "localhost/yuto-os:v3"), {"Containerfile": "tri"}); self.assertEqual(r("localhost/yuto-os:0.1"), {}); self.assertEqual(r("nieco/ine"), {"Containerfile": "tri"})
    def test_kazda_verzia_vie_na_com_stoji(self):
        """aktualizácia prinesie nový základ; kto sa vráti pred ňu, tomu ďalšia zmena vznikne zasa na pôvodnom"""
        s, b = self.s, lambda t, d="": {"teraz": f"localhost/yuto-os:{t}", "dalsia": d and f"localhost/yuto-os:{d}", "predtym": "", "spat": False}; s.prva("localhost/yuto-os:0.1", 1)
        def nova(na, **k): n = s.nova("x", "ty", [], 2, None, s.nadvazuje(na), **k); s.uprav(n, stav="pripravena"); return n
        self.assertEqual([nova(b("0.1")), nova(b("0.1", "v2"), obnov=True), nova(b("v3")), nova(b("v2"))], [2, 3, 4, 5]); self.assertEqual([s.daj(n)["na"] for n in range(1, 6)], [0, 1, 2, 3, 2])
        self.assertEqual([s.zaklad(n) for n in range(1, 6)], [f"localhost/yuto-os:zaklad-{k}" for k in (1, 1, 3, 3, 1)]); self.assertEqual(s.nadvazuje(b("cudzia")), 5)
    def test_rod_sa_nezacykli(self): self.assertEqual(v.rod([{"verzia": 2, "stav": "pripravena", "na": 3}, {"verzia": 3, "stav": "pripravena", "na": 2}], 3), [3, 2]); self.assertEqual(v.rod([], 3), [])
    def test_co_uz_na_disku_netreba(self):
        s = self.s; s.prva("localhost/yuto-os:0.1", 1); o = {f"localhost/yuto-os:{x}" for x in ("0.1", "zaklad", "zaklad-1", "zaklad-2", "zaklad-4", "v2", "v3", "v4", "v5")} | {"localhost/moje:zaklad-2"}
        for n, ob in ((2, True), (3, False), (4, True), (5, False)): s.nova("x", "ty", [], n, None, n - 1, obnov=ob); s.uprav(n, stav="pripravena")
        b = {"teraz": "localhost/yuto-os:v5", "dalsia": "", "predtym": "localhost/yuto-os:v4", "spat": False}
        self.assertEqual(s.na_zmazanie(b, o, nechaj=2), ["localhost/yuto-os:v2", "localhost/yuto-os:v3", "localhost/yuto-os:zaklad-2"]); self.assertEqual(s.na_zmazanie(b, o, nechaj=3), ["localhost/yuto-os:v2"]); self.assertEqual(s.na_zmazanie(b, o), [])
    def test_recept_sa_vrati_s_verziou(self):
        k = Path(self.d.name); p, vzor, zal = k / "System", k / "vzor", k / "zaloha"; vzor.mkdir(); (vzor / "Containerfile").write_text("vzor"); (vzor / "CLAUDE.md").write_text("n")
        self.s.prva("localhost/yuto-os:0.1", 1); self._verzia(2, {"Containerfile": "dva"}); self._verzia(3, {"Containerfile": "tri", "subory/a": "1"})
        p.mkdir(); (p / "Containerfile").write_text("tri"); (p / "subory").mkdir(); (p / "subory/a").write_text("1"); (p / "CLAUDE.md").write_text("moje"); (p / ".git").mkdir(); (p / ".git/x").write_text("g")
        self.assertIsNone(v.vrat_recept(p, self.s, 2, vzor, zal)); self.assertEqual((p / "Containerfile").read_text(), "dva"); self.assertFalse((p / "subory").exists()); self.assertEqual((p / "CLAUDE.md").read_text(), "moje"); self.assertTrue((p / ".git/x").exists()); self.assertFalse(zal.exists())
        (p / "Containerfile").write_text("rozrobené"); self.assertEqual(v.vrat_recept(p, self.s, 3, vzor, zal), zal); self.assertEqual((zal / "Containerfile").read_text(), "rozrobené"); self.assertEqual((p / "subory/a").read_text(), "1")
        self.assertIsNone(v.vrat_recept(p, self.s, 1, vzor, k / "z2")); self.assertEqual((p / "Containerfile").read_text(), "vzor")
        self.assertIsNone(v.vrat_recept(k / "nie-je", self.s, 2, vzor, zal)); self.assertEqual((k / "nie-je/Containerfile").read_text(), "dva")
    def test_krok(self): self.assertEqual(v.krok("STEP 2/4: RUN dnf -y install gimp"), (2, 4, "RUN dnf -y install gimp")); self.assertIsNone(v.krok("Installing…"))

class Pricina(unittest.TestCase):
    """zo záznamu stavby sa ukáže veta, ktorá niečo vysvetľuje, nie príkaz, ktorý spadol"""
    def test_chybajuci_balik(self):
        t = "STEP 2/3: RUN dnf -y install hplipp\nRepositories loaded.\nFailed to resolve the transaction:\nNo match for argument: hplipp\nYou can try to add to command line:\n  --skip-unavailable to skip unavailable packages\nError: building at STEP \"RUN dnf -y install hplipp\": while running runtime: exit status 1\n"
        self.assertEqual(v.pricina(t), "No match for argument: hplipp")
    def test_bez_vety_ostane_krok(self):
        self.assertEqual(v.pricina('STEP 2/2: RUN false\nError: building at STEP "RUN false": while running runtime: exit status 1\n'), 'building at STEP "RUN false": while running runtime: exit status 1')
        self.assertEqual(v.pricina("všetko v poriadku\n"), "")
    def test_bez_internetu_je_to_veta_pre_cloveka(self):
        krok = 'Error: building at STEP "RUN dnf -y install ncdu": while running runtime: exit status 1\n'
        for t in ('Trying to pull ghcr.io/x:main-45...\nError: creating build container: unable to copy from source docker://ghcr.io/x: pinging container registry ghcr.io: Get "https://ghcr.io/v2/": dial tcp: lookup ghcr.io: Temporary failure in name resolution\n',
                  '>>> Usable URL not found\nFailed to download metadata (metalink: "https://mirrors.fedoraproject.org/metalink?repo=x") for repository "updates": Download failed: Curl error (6): Could not resolve hostname for https://mirrors.fedoraproject.org\n' + krok):
            self.assertEqual(v.pricina(t), v.BEZ_SIETE)
        t = '>>> Curl error (28): Timeout was reached for https://mirror.example/x\nNo match for argument: hplipp\n' + krok; self.assertEqual(v.pricina(t), "No match for argument: hplipp")
        t = 'Failed to download metadata (baseurl: "https://example.com/x") for repository "x": Curl error (22): The requested URL returned error: 404\n' + krok; self.assertIn("404", v.pricina(t))
    def test_farby_terminalu_zmiznu(self): self.assertEqual(v.pricina("\x1b[31mError: disk full\x1b[0m\n"), "disk full")

class Vek(unittest.TestCase):
    """systém sa sám nemení, preto má aspoň pripomenúť, že je čas na čerstvú Fedoru"""
    D = staticmethod(datetime.date.fromisoformat)
    def cas(self, den): return datetime.datetime.fromisoformat(den + "T12:00").timestamp()
    def test_den_zakladu_je_v_os_release(self):
        self.assertEqual(verzie.zaklad_z("ID=yuto\nOSTREE_VERSION='45.20261222.0'\n"), self.D("2026-12-22"))
        self.assertEqual(verzie.zaklad_z('OSTREE_VERSION="46.20270103.2"'), self.D("2027-01-03"))
    def test_co_sa_neda_zistit_nepripomina(self):
        for t in ("", None, "ID=yuto", "OSTREE_VERSION='45.20261399.0'", "XOSTREE_VERSION='45.20261222.0'"): self.assertIsNone(verzie.zaklad_z(t))
        self.assertFalse(verzie.cas_obnovit(None, [], self.D("2027-06-01")))
    def test_pripomenie_sa_po_dvoch_tyzdnoch(self):
        z = self.D("2026-12-22"); self.assertFalse(verzie.cas_obnovit(z, [], self.D("2027-01-04"))); self.assertTrue(verzie.cas_obnovit(z, [], self.D("2027-01-05")))
    def test_odlozenie_plati_tyzden(self):
        z, o = self.D("2026-12-22"), self.D("2027-01-05")
        self.assertFalse(verzie.cas_obnovit(z, [], self.D("2027-01-05"), o)); self.assertFalse(verzie.cas_obnovit(z, [], self.D("2027-01-11"), o)); self.assertTrue(verzie.cas_obnovit(z, [], self.D("2027-01-12"), o))
    def test_odlozenie_z_buducnosti_neumlci_navzdy(self): self.assertTrue(verzie.cas_obnovit(self.D("2026-12-22"), [], self.D("2027-01-05"), self.D("2031-01-01")))
    def test_hotova_aktualizacia_uz_nepripomina(self):
        """aj keď ešte len čaká na reštart, alebo sa z nej človek vrátil"""
        z, dnes = self.D("2026-12-22"), self.D("2027-01-10"); a = {"verzia": 2, "obnov": True, "stav": "pripravena", "cas": self.cas("2027-01-08")}
        self.assertFalse(verzie.cas_obnovit(z, [a], dnes)); self.assertTrue(verzie.cas_obnovit(z, [a], self.D("2027-01-22")))
        self.assertTrue(verzie.cas_obnovit(z, [a | {"stav": "zlyhala"}], dnes)); self.assertTrue(verzie.cas_obnovit(z, [a | {"obnov": False}], dnes))

class Povodny(unittest.TestCase):
    def test_prva_zmena_ukaze_len_to_co_pribudlo(self):
        v = Path(__file__).resolve().parent.parent / "system/usr/share/yuto/projekt-system"; p = verzie.povodny(v)
        self.assertEqual(list(p), ["Containerfile"]); self.assertIsNone(verzie.skontroluj(p))
        n = {"Containerfile": p["Containerfile"].replace("# Kontrola", "RUN dnf -y install tree && dnf clean all\n\n# Kontrola", 1)}
        self.assertEqual(verzie.zmeny(p, n), ["+ RUN dnf -y install tree && dnf clean all"])
    def test_bez_vzoru_ostane_zaklad(self): self.assertEqual(verzie.povodny("/niekde/nie/je"), {"Containerfile": f"FROM {verzie.ZAKLAD}\n"})

class DveReci(unittest.TestCase):
    """nezmenený recept je v oboch rečiach ten istý; rozdiel v poznámkach nie je zmena systému"""
    VZOR = str(Path(__file__).resolve().parent.parent / "system/usr/share/yuto/projekt-system"); PRIDANY = "RUN dnf -y install tree && dnf clean all"
    def setUp(self): self.sk, self.en = verzie.povodny(self.VZOR), verzie.povodny(self.VZOR + "-en")
    def _s_programom(self, r): c = r["Containerfile"]; return {"Containerfile": c.replace("\nRUN bootc", f"\n{self.PRIDANY}\nRUN bootc", 1)}
    def test_recepty_robia_to_iste(self):
        prikazy = lambda r: [x for x in r["Containerfile"].splitlines() if x.strip() and not x.startswith("#")]
        self.assertEqual(prikazy(self.sk), prikazy(self.en)); self.assertNotEqual(self.sk, self.en); self.assertIsNone(verzie.skontroluj(self.en)); self.assertEqual((verzie.vzor_v("sk"), verzie.vzor_v("en")), (verzie.VZOR, verzie.VZOR + "-en"))
    def test_prva_zmena_ukaze_len_to_co_pribudlo(self):
        for r in (self.sk, self.en):
            for ulozeny in ({}, self.sk, self.en):       # po aktualizácii je pri verzii uložený recept v reči služby
                n = self._s_programom(r); self.assertEqual(verzie.zmeny(verzie.v_reci(ulozeny, n, self.VZOR), n), [f"+ {self.PRIDANY}"])
    def test_zmeneny_recept_ostane_ako_je(self): n = self._s_programom(self.en); self.assertEqual(verzie.v_reci(n, self.sk, self.VZOR), n)
    def test_navrat_neprepne_rec_receptu(self):
        with tempfile.TemporaryDirectory() as d:
            s, p, z = verzie.Sklad(Path(d) / "sklad"), Path(d) / "System", Path(d) / "zaloha"; s.prva("localhost/yuto-os:0.1", 1); p.mkdir(); c = p / "Containerfile"
            c.write_text(self.en["Containerfile"]); self.assertIsNone(verzie.vrat_recept(p, s, 1, self.VZOR, z)); self.assertEqual(c.read_text(), self.en["Containerfile"])
            c.write_text(self._s_programom(self.en)["Containerfile"]); self.assertEqual(verzie.vrat_recept(p, s, 1, self.VZOR, z), z); self.assertEqual(c.read_text(), self.en["Containerfile"])

if __name__ == "__main__": unittest.main()
