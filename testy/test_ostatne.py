import datetime
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from pomoc import *  # noqa: F401,F403
from yuto import ikony, vzhlad
from yuto.dennik import Dennik, zakry
from yuto.projekty import Projekty

class TDennik(unittest.TestCase):
    def setUp(self): self.d = tempfile.TemporaryDirectory(); self.k = Path(self.d.name) / "dennik"; self.p = Projekty("/home/ty", "/home/ty/Projekty"); self.dn = Dennik(self.k, self.p)
    def tearDown(self): self.d.cleanup()
    T = datetime.datetime(2026, 12, 22, 14, 5).timestamp()
    def z(self, **k): self.dn.udalost({"session_id": "s", "cwd": "/home/ty/Projekty/Rozvrh", **k}, self.T); return self.dn.den("2026-12-22")
    def test_zapise_co_sa_naozaj_stalo(self):
        self.assertEqual(self.z(hook_event_name="PreToolUse", tool_name="Bash", tool_input={"command": "ls"}), [])
        self.assertEqual({k: v for k, v in self.z(hook_event_name="PostToolUse", tool_name="Bash", tool_input={"command": "npm test", "description": "Spustí testy"})[0].items() if k != "cas"}, {"projekt": "Rozvrh", "relacia": "s", "druh": "prikaz", "text": "Spustí testy", "detail": "npm test", "vysledok": "ok"})
        x = self.z(hook_event_name="PostToolUseFailure", tool_name="Bash", tool_input={"command": "false"}, error="kód 1")[-1]; self.assertEqual((x["vysledok"], x["druh"]), ("chyba", "prikaz"))
        for prikaz, vysledok in (('yuto postav "Strom"', "zamietnute"), ('yuto spravca --dovod "x" -- ls', "zamietnute"), ("./nespustitelne", "chyba")):
            x = self.z(hook_event_name="PostToolUseFailure", tool_name="Bash", tool_input={"command": prikaz}, error="Exit code 126\nČlovek to nepovolil.")[-1]; self.assertEqual(x["vysledok"], vysledok, prikaz)
        x = self.z(hook_event_name="PostToolUse", tool_name="Edit", tool_input={"file_path": "/home/ty/Projekty/Rozvrh/a.ts", "old_string": "a", "new_string": "b\nc"})[-1]; self.assertEqual((x["druh"], x["detail"]), ("subor", "/home/ty/Projekty/Rozvrh/a.ts"))
        x = self.z(hook_event_name="UserPromptSubmit", prompt="Oprav chybu")[-1]; self.assertEqual((x["druh"], x["text"]), ("zadanie", "Oprav chybu"))
        n = len(self.dn.den("2026-12-22")); self.z(hook_event_name="PostToolUse", tool_name="Read", tool_input={"file_path": "/x"}); self.assertEqual(len(self.dn.den("2026-12-22")), n)
    def test_zlyhany_prikaz_je_raz(self):
        """Claude Code pošle k zlyhanému príkazu dve udalosti s rovnakým číslom, v ľubovoľnom poradí"""
        z = {"tool_name": "Bash", "tool_input": {"command": "false"}}
        self.z(hook_event_name="PostToolUseFailure", tool_use_id="t1", error="Exit code 1", **z); v = self.z(hook_event_name="PostToolUse", tool_use_id="t1", tool_response="Error: Exit code 1", **z); self.assertEqual([x["vysledok"] for x in v], ["chyba"])
        self.z(hook_event_name="PostToolUse", tool_use_id="t2", tool_response="Error: Exit code 1", **z); v = self.z(hook_event_name="PostToolUseFailure", tool_use_id="t2", error="Exit code 1", **z); self.assertEqual([x["vysledok"] for x in v], ["chyba", "chyba"])
        v = self.z(hook_event_name="PostToolUse", tool_use_id="t3", tool_response={"stdout": "Error: toto len vypísal", "stderr": ""}, **z); self.assertEqual([x["vysledok"] for x in v], ["chyba", "chyba", "ok"])
    def test_subor_je_len_moj(self): self.z(hook_event_name="UserPromptSubmit", prompt="x"); self.assertEqual(os.stat(self.k / "2026-12-22.jsonl").st_mode & 0o777, 0o600); self.assertEqual(os.stat(self.k).st_mode & 0o777, 0o700)
    def test_tajomstva_sa_nezapisu(self):
        for s in ("curl -H 'Authorization: Bearer abcdef0123456789'", "export ANTHROPIC_API_KEY=sk-ant-api03-abcdefghijkl", "git clone https://ja:heslo123@github.com/x", "mysql -u r --password=tajne1", "PASSWORD='tajne heslo' x", "gh auth ghp_abcdefghijklmnopqrstuvwxyz012345"):
            v = zakry(s)
            for t in ("abcdef0123456789", "sk-ant-api03", "heslo123", "tajne1", "tajne heslo", "ghp_abc"): self.assertNotIn(t, v, s)
        self.assertEqual(zakry("npm run build -- --mode=production"), "npm run build -- --mode=production")
    def test_poskodeny_riadok_sa_preskoci(self): self.z(hook_event_name="UserPromptSubmit", prompt="x"); open(self.k / "2026-12-22.jsonl", "a").write("{zle\n[1]\n"); self.assertEqual(len(self.dn.den("2026-12-22")), 1)
    def test_dni_a_upratanie(self):
        self.k.mkdir(parents=True); [(self.k / f"{d}.jsonl").write_text("") for d in ("2026-01-01", "2026-12-20", "2026-12-21")]; (self.k / "poznamky.txt").write_text("moje"); self.assertEqual(self.dn.dni(), ["2026-12-21", "2026-12-20", "2026-01-01"]); self.dn.uprac(datetime.date(2026, 12, 22)); self.assertEqual(self.dn.dni(), ["2026-12-21", "2026-12-20"]); self.assertTrue((self.k / "poznamky.txt").exists())
    def test_den_mimo_priecinka(self): self.assertEqual(self.dn.den("../../etc/passwd"), [])

class TVzhlad(unittest.TestCase):
    def setUp(self): self.d = tempfile.TemporaryDirectory(); self.dom = Path(self.d.name) / "dom"; self.dom.mkdir(); self.z = Path(self.d.name) / "zdroj"; (self.z / "gtk").mkdir(parents=True); (self.z / "claude").mkdir(); (self.z / "gtk/gtk4.css").write_text(vzhlad.ZNACKA + "nove"); (self.z / "claude/den.json").write_text('{"name":"Yuto","base":"light"}'); (self.z / "claude/noc.json").write_text('{"name":"Yuto","base":"dark"}')
    def tearDown(self): self.d.cleanup()
    def test_gtk_css_sa_doplni_a_moje_ostane(self):
        c = self.dom / ".config/gtk-4.0/gtk.css"; vzhlad.gtk4(self.dom, self.z); self.assertIn("nove", c.read_text()); c.write_text(vzhlad.ZNACKA + "stare"); vzhlad.gtk4(self.dom, self.z); self.assertIn("nove", c.read_text())
        c.write_text("window { color: red; }"); vzhlad.gtk4(self.dom, self.z); self.assertEqual(c.read_text(), "window { color: red; }")
    def test_farba_zvyraznenia(self):
        c = self.dom / ".config/gtk-4.0/gtk.css"; vzhlad.gtk4(self.dom, self.z); self.assertNotIn("--accent", c.read_text())
        vzhlad.gtk4(self.dom, self.z, akcent="blue"); self.assertIn("--accent-bg-color: var(--accent-blue);", c.read_text()); vzhlad.gtk4(self.dom, self.z, akcent="purple"); self.assertNotIn("--accent", c.read_text())
        vzhlad.gtk4(self.dom, self.z, akcent="x; } * { color: red"); self.assertNotIn("color: red", c.read_text())
    def test_tema_claude_sa_prepina(self):
        c = self.dom / ".claude/themes/yuto.json"; vzhlad.claude(self.dom, self.z, True); self.assertEqual(json.loads(c.read_text())["base"], "dark"); vzhlad.claude(self.dom, self.z, False); self.assertEqual(json.loads(c.read_text())["base"], "light")

class TJednotky(unittest.TestCase):
    """služby systemd: na čo odkazujú, to v systéme aj je"""
    J = [f for d in ("user", "system") for f in (KOREN / f"system/usr/lib/systemd/{d}").rglob("*") if f.is_file()]
    def test_spustaju_existujuce_subory(self):
        for f in self.J:
            for c in re.findall(r"^Exec\w+=-?(/usr/libexec/yuto/\S+)", f.read_text(), re.M): self.assertTrue(os.access(KOREN / f"system{c}", os.X_OK), f"{f.name}: {c}")
    def test_odkazuju_na_existujuce_sluzby(self):
        mena = {f.name for f in self.J}
        for f in self.J:
            for r in re.findall(r"^(?:Wants|Requires|BindsTo|Slice)=(.+)", f.read_text(), re.M): self.assertLessEqual({x for x in r.split() if x.startswith("yuto")}, mena, f.name)
    def test_vzhlad_ma_kazda_relacia_s_oknami(self):
        d = KOREN / "system/usr/lib/systemd/user"; self.assertIn("Wants=yutod.service", (d / "gnome-session@yuto.target.d/yuto.session.conf").read_text()); self.assertIn("Wants=yuto-vzhlad.service", (d / "gnome-session@gnome-initial-setup.target.d/yuto.session.conf").read_text())
    def test_pouzivatelia_novych_sluzieb(self):
        """/usr aj /etc/.updated tu majú vždy dátum 1970, takže podmienka „systém sa zmenil“ po prvom štarte už nikdy neplatí a služba pridaná receptom by ostala bez svojho používateľa"""
        d = KOREN / "system/usr/lib/systemd/system/systemd-sysusers.service.d/yuto.conf"; podmienky = ["|/etc", "|sysusers.extra"]      # tie má jednotka z Fedory
        for h in re.findall(r"^Condition\w+=(.*)$", d.read_text(encoding="utf-8") if d.is_file() else "", re.M): podmienky = podmienky + [h] if h else []      # prázdna hodnota ruší všetky predošlé
        self.assertEqual(podmienky, [])

class TNavod(unittest.TestCase):
    """čo systém radí Claudovi, to v ňom aj funguje"""
    def test_aplikacia_z_flathubu(self):
        p = re.search(r"`(flatpak install [^`]+)`", (KOREN / "system/etc/claude-code/CLAUDE.md").read_text(encoding="utf-8"))[1].split()
        self.assertIn(f"/usr/share/flatpak/remotes.d/{p[-2]}.flatpakrepo", (KOREN / "stavba/50-nastavenia.sh").read_text(encoding="utf-8"))
        self.assertIn("--system", p, "zdroj z remotes.d majú len spoločné aplikácie, a keď si ho niekto pridá aj sebe, flatpak bez prepínača nevie, ktorý použiť")
        self.assertIn("-y", p, "bez terminálu si flatpak na otázku sám odpovie nie")

class TIkony(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.k = Path(self.d.name); self.sys = self.k / "usr/share"; self.moje = self.k / "dom/.local/share"
        (self.sys / "icons/Yuto/scalable/apps").mkdir(parents=True); (self.sys / "icons/Yuto/scalable/apps/firefox.svg").write_text("<svg/>"); (self.sys / "icons/hicolor/scalable/apps").mkdir(parents=True); (self.sys / "icons/hicolor/scalable/apps/cudzia.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></svg>')
        (self.sys / "yuto").mkdir(); (self.sys / "yuto/dlazdica.svg").write_text((KOREN / "vzhlad/hotove/usr/share/yuto/dlazdica.svg").read_text()); a = self.sys / "applications"; a.mkdir()
        for n, t in {"ff": "Icon=firefox", "cu": "Icon=cudzia", "nd": "Icon=skryta\nNoDisplay=true", "nic": "Icon=neexistuje", "bez": ""}.items(): (a / f"{n}.desktop").write_text(f"[Desktop Entry]\nType=Application\nName={n}\nExec=x\n{t}\n")
        (self.sys / "icons/hicolor/scalable/apps/skryta.svg").write_text("<svg/>")
    def tearDown(self): self.d.cleanup()
    def test_oblecie_len_cudzie_a_viditelne(self):
        v = ikony.oblec([str(self.sys)], self.moje); self.assertEqual(v, ["cudzia"]); c = self.moje / "icons/Yuto/png/apps/cudzia.png"; self.assertTrue(c.read_bytes().startswith(b"\x89PNG")); self.assertEqual(ikony.oblec([str(self.sys)], self.moje), [])
    def test_odinstalovana_sa_uprace(self): ikony.oblec([str(self.sys)], self.moje); (self.sys / "applications/cu.desktop").unlink(); ikony.oblec([str(self.sys)], self.moje); self.assertFalse((self.moje / "icons/Yuto/png/apps/cudzia.png").exists())
    def test_poskodena_ikona_nevadi(self): (self.sys / "icons/hicolor/scalable/apps/cudzia.svg").write_text("toto nie je svg"); self.assertEqual(ikony.oblec([str(self.sys)], self.moje), [])
if __name__ == "__main__": unittest.main()
