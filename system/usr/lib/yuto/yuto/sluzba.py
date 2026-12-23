"""yutod: služba relácie. Počúva Claude Code, vie, kto je na ťahu, a ponúka to ploche cez D-Bus (os.yuto.Praca)."""
import datetime
import json
import os
import signal
import sys
import time
from pathlib import Path
from gi.repository import Gio, GLib
from . import ikony, pauza, prehlady, texty, verzie, vzhlad, zadanie
from .dennik import Dennik
from .jazyk import JAZYK, preklad, prijate
from .projekty import DOMOV, SYSTEM, Projekty, ZlyNazov
from .stav import Stav, ziadost_popis

tr = preklad("sluzba")

OBAL = os.environ.get("YUTO_CLAUDE_OBAL", "/usr/libexec/yuto/bin/claude")
PRIAMO = os.environ.get("YUTO_CLAUDE", "/usr/bin/claude")
XML = """<node><interface name="os.yuto.Praca">
 <property name="Stav" type="s" access="read"/>
 <method name="Zadaj"><arg type="s" name="text" direction="in"/><arg type="s" name="projekt" direction="in"/><arg type="as" name="subory" direction="in"/><arg type="s" name="vysledok" direction="out"/><arg type="s" name="podrobnosti" direction="out"/></method>
 <method name="ZadajOkno"><arg type="s" name="text" direction="in"/><arg type="s" name="projekt" direction="in"/><arg type="as" name="subory" direction="in"/><arg type="s" name="vysledok" direction="out"/><arg type="s" name="podrobnosti" direction="out"/></method>
 <method name="Odpis"><arg type="s" name="praca" direction="in"/><arg type="s" name="text" direction="in"/><arg type="s" name="vysledok" direction="out"/><arg type="s" name="podrobnosti" direction="out"/></method>
 <method name="Odpovedz"><arg type="s" name="ziadost" direction="in"/><arg type="b" name="povolit" direction="in"/><arg type="s" name="odpoved" direction="in"/><arg type="b" name="vybavene" direction="out"/></method>
 <method name="Pozastav"/><method name="Pokracuj"/>
 <method name="Ukonci"><arg type="s" name="praca" direction="in"/></method><method name="UkonciVsetko"/>
 <method name="Skry"><arg type="s" name="praca" direction="in"/></method>
 <method name="Otvor"><arg type="s" name="praca" direction="in"/></method>
 <method name="OtvorProjekt"><arg type="s" name="nazov" direction="in"/><arg type="b" name="ok" direction="out"/></method>
 <method name="ZavriProjekt"><arg type="s" name="nazov" direction="in"/></method>
 <method name="NovyProjekt"><arg type="s" name="nazov" direction="in"/><arg type="s" name="chyba" direction="out"/></method>
 <method name="Terminal"><arg type="s" name="projekt" direction="in"/><arg type="b" name="s_claudom" direction="in"/></method>
 <method name="Ucet"><arg type="b" name="prihlaseny" direction="out"/></method>
 <method name="Zapis"><arg type="s" name="druh" direction="in"/><arg type="s" name="text" direction="in"/><arg type="s" name="detail" direction="in"/><arg type="s" name="vysledok" direction="in"/><arg type="s" name="projekt" direction="in"/></method>
 <signal name="Udalost"><arg type="s" name="druh"/><arg type="s" name="praca"/></signal>
</interface></node>"""
CESTA = "/os/yuto/Praca"
_PRIECINOK = {"claude": "folder-yuto-praca", "ty": "folder-yuto-tah"}
PAMAT = Path(GLib.get_user_state_dir()) / "yuto/praca.json"
ODLOZENA = PAMAT.with_name("aktualizacia-odlozena")
_KONIEC_TAHU = {"UserPromptSubmit", "Stop", "StopFailure", "Interrupt", "SessionEnd"}

def _pamat():
    try: return json.loads(PAMAT.read_text())
    except (OSError, ValueError): return None

class Sluzba:
    def __init__(self, loop):
        self.loop, self.bus, self.teraz = loop, None, time.time
        self.p = Projekty(); self.s = Stav(self.p, _pamat(), time.time() - time.clock_gettime(time.CLOCK_BOOTTIME)); self.ulozene = ""; self.d = Dennik(Path(GLib.get_user_data_dir()) / "yuto/dennik", self.p)
        self.cakaju = {}               # žiadosť → spojenie s hookom, ktorý čaká na rozhodnutie
        self.karty = {}                # relácia → karta terminálu
        self.pidy, self.okna = {}, {}  # relácia → proces a jeho predkovia
        self.n = 0; self.posledne = ""; self.minule = None; self.casovac = 0; self.dopyt = False; self.ucet = None; self.brzda = 0; self.priecinky = {}; self.kluc = 0; self.oblieka = 0; self.stary = ""
        zd = Gio.SettingsSchemaSource.get_default(); self.iface = Gio.Settings.new("org.gnome.desktop.interface") if zd and zd.lookup("org.gnome.desktop.interface", True) else None
    # ------------------------------------------------------------ štart
    def start(self, bus):
        self.bus = bus; info = Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0]
        bus.register_object(CESTA, info, self._metoda, lambda b, s, c, i, v: GLib.Variant("s", self.json()), None)
        k = Path(GLib.get_user_runtime_dir()) / "yuto"; k.mkdir(mode=0o700, exist_ok=True); sock = k / "hook.sock"; sock.unlink(missing_ok=True)
        self.srv = Gio.SocketService.new(); self.srv.add_address(Gio.UnixSocketAddress.new(str(sock)), Gio.SocketType.STREAM, Gio.SocketProtocol.DEFAULT, None); os.chmod(sock, 0o600)
        self.srv.connect("incoming", self._hook); self.srv.start()
        self.s.pauza = pauza.stoji(bus)
        if self.iface: [self.iface.connect(f"changed::{k}", lambda *_: self.den_noc()) for k in ("color-scheme", "accent-color")]
        try: self.p.zaloz_system(verzie.vzor_v(JAZYK))
        except OSError as e: print(tr("projekt Systém:"), e, file=sys.stderr)
        GLib.timeout_add_seconds(20, self._zalozka)     # zoznam záložiek medzitým založí samo GNOME
        self.siet = Gio.NetworkMonitor.get_default(); self.siet.connect("network-changed", lambda *_: self._siet()); self._siet()
        self.den_noc(); self._upratanie(); GLib.timeout_add_seconds(3600, lambda: self._upratanie() or True)
        self.monitor = Gio.AppInfoMonitor.get(); self.monitor.connect("changed", lambda *_: self._oblec(1500)); self._oblec(2500)
        try:
            self.sysbus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None); self.sysbus.signal_subscribe("os.yuto.System", "os.yuto.System", "Postup", "/os/yuto/System", None, 0, lambda _b, _s, _c, _i, _m, p: self._system_postup(*p.unpack()[:2]))
            GLib.timeout_add_seconds(20, lambda: self.sysbus.call("os.yuto.System", "/os/yuto/System", "os.yuto.System", "DobryStart", None, None, Gio.DBusCallFlags.NONE, -1, None, None) and False)   # plocha beží: ponuka pri štarte sa nabudúce neukáže
        except GLib.Error as e: print(tr("systémová zbernica:"), e, file=sys.stderr)
        Gio.bus_own_name_on_connection(bus, "os.yuto.Praca", Gio.BusNameOwnerFlags.NONE, None, lambda *_: self.loop.quit())
        self._zisti_ucet(); self._zoznam(); self._naplanuj(); self._zmena()
    def _siet(self): self.s.siet = self.siet.get_network_available(); self._zmena()
    def _zalozka(self):
        try: self.p.zalozka()
        except OSError as e: print(tr("záložka Projekty:"), e, file=sys.stderr)
        return False
    def _upratanie(self): self.d.uprac(datetime.date.today()); self._vek()
    def _vek(self):
        """deň, z ktorého je Fedora, keď je čas na novú; panel to ukáže tichou kartou"""
        dnes, den = datetime.date.today(), verzie.den_zakladu()
        try: odlozene = datetime.date.fromisoformat(ODLOZENA.read_text().strip())
        except (OSError, ValueError): odlozene = None
        self.stary = prehlady.datum(den, dnes) if verzie.cas_obnovit(den, verzie.Sklad().vsetky(), dnes, odlozene) else ""; self._zmena()
    def _odloz_aktualizaciu(self):
        try: ODLOZENA.parent.mkdir(parents=True, exist_ok=True, mode=0o700); ODLOZENA.write_text(f"{datetime.date.today()}\n")
        except OSError as e: print(tr("odloženie aktualizácie:"), e, file=sys.stderr)
        self._vek()
    def _oblec(self, ms):
        def rob():
            self.oblieka = 0
            try:
                moje = GLib.get_user_data_dir(); cesty = [moje, *[str(c) for c in GLib.get_system_data_dirs()]]
                if ikony.oblec(cesty, moje): (Path(moje) / "icons/Yuto").touch()
            except Exception as e: print("ikony:", e, file=sys.stderr)
            return False
        if not self.oblieka: self.oblieka = GLib.timeout_add(ms, rob)
    def den_noc(self):
        noc = bool(self.iface) and self.iface.get_string("color-scheme") == "prefer-dark"; dom = Path.home(); akcent = self.iface.get_string("accent-color") if self.iface else "purple"
        for f in (lambda: vzhlad.gtk4(dom, akcent=akcent), lambda: vzhlad.claude(dom, noc=noc)):
            try: f()
            except OSError as e: print(tr("vzhľad:"), e, file=sys.stderr)
        if self.iface and self.iface.get_string("gtk-theme") in ("Yuto", "Yuto-noc", "Adwaita", "adw-gtk3", "adw-gtk3-dark"): self.iface.set_string("gtk-theme", "Yuto-noc" if noc else "Yuto")
    def _system_postup(self, n, stav):
        """koniec stavby aj návrat patria do denníka; s návratom sa vráti aj recept v projekte Systém"""
        if stav not in ("hotovo", "zlyhalo", "zrusene", "vratene", "ostava"): return
        self._vek()
        sklad = verzie.Sklad(); x = sklad.daj(n) or {}; popis = prijate(x.get("popis")) or tr("verzia {}", n)
        if stav == "zrusene": return self.d.zapis(self.teraz(), "system", tr("Zrušil si stavbu: {}", popis), "", "ok", SYSTEM)
        if stav in ("hotovo", "zlyhalo"): return self.d.zapis(self.teraz(), "system", tr("Nová verzia: {}" if stav == "hotovo" else "Nepostavila sa verzia: {}", popis), prijate(x.get("chyba", "")), "ok" if stav == "hotovo" else "chyba", SYSTEM)
        zaloha = self.p.dom / f".local/state/yuto/recepty/{datetime.datetime.fromtimestamp(self.teraz()):%Y-%m-%d %H.%M.%S}"; kam = None
        try: kam = verzie.vrat_recept(self.p.koren / "System", sklad, n, verzie.VZOR, zaloha)
        except OSError as e: print("recept:", e, file=sys.stderr)
        self.d.zapis(self.teraz(), "system", tr("Po reštarte ostane verzia {}: {}" if stav == "ostava" else "Po reštarte sa vráti verzia {}: {}", n, popis), tr("Rozrobené úpravy receptu sú odložené v {}", kam) if kam else "", "ok", SYSTEM)
    # ------------------------------------------------------------ hooky
    def _hook(self, srv, conn, _):
        s = Gio.DataInputStream.new(conn.get_input_stream()); s.set_buffer_size(1 << 16)
        def hotovo(st, r):
            try: d = json.loads(st.read_line_finish_utf8(r)[0] or "null")
            except (GLib.Error, ValueError): d = None
            if not isinstance(d, dict): conn.close(None)
            elif d.get("hook_event_name") == "PermissionRequest": self._ziadost(d, conn, st)
            else: conn.close(None); self._udalost(d)
        s.read_line_async(GLib.PRIORITY_DEFAULT, None, hotovo); return False
    def _udalost(self, d):
        t, e, sid = self.teraz(), d.get("hook_event_name"), d.get("session_id")
        try: self.d.udalost(d, t)
        except OSError as x: print(tr("denník:"), x, file=sys.stderr)
        if isinstance(sid, str):
            if isinstance(d.get("yuto_karta"), str): self.karty[sid] = d["yuto_karta"]
            if e in _KONIEC_TAHU:          # ťah sa skončil, jeho nevybavené otázky už neplatia
                for k, (_c, z) in list(self.cakaju.items()):
                    if z.get("session_id") == sid: self._odpovedz_hooku(k, {})
        self.s.udalost(d, t)
        if e == "Notification" and d.get("notification_type") == "auth_success" or e == "Stop" and self.ucet is False: self._zisti_ucet()
        self._zmena()
    def _ziadost(self, d, conn, st):
        self.n += 1; k = f"z{self.n}"; w = self.s.ziadost(k, d, self.teraz())
        if not w: conn.close(None); return
        if isinstance(d.get("yuto_karta"), str): self.karty[d["session_id"]] = d["yuto_karta"]
        v = d.get("tool_input") if isinstance(d.get("tool_input"), dict) else {}
        if d.get("tool_name") == "AskUserQuestion":
            q = [x for x in v.get("questions") or [] if isinstance(x, dict)]
            if q: w.text = w.ziadosti[k]["text"] = texty.bezpecny(q[0].get("question"), 240); w.moznosti = [str(o.get("label")) for o in q[0].get("options") or [] if isinstance(o, dict)] if len(q) == 1 and not q[0].get("multiSelect") else []
        self.cakaju[k] = (conn, d)
        def zavrete(s, r):             # Claude Code hook ukončil, lebo človek odpovedal v termináli
            try: s.read_bytes_finish(r)
            except GLib.Error: pass
            if self.cakaju.pop(k, None): self.s.vybav(k, self.teraz()); conn.close(None); self._zmena()
        st.read_bytes_async(1, GLib.PRIORITY_DEFAULT, None, zavrete); self._zmena()
    def _odpovedz_hooku(self, k, odpoved):
        x = self.cakaju.pop(k, None)
        if not x: return False
        try: x[0].get_output_stream().write_all(json.dumps(odpoved, ensure_ascii=False).encode() + b"\n", None); ok = True
        except GLib.Error: ok = False
        x[0].close(None); self.s.vybav(k, self.teraz()); return ok
    def odpovedz(self, k, povolit, odpoved):
        if k not in self.cakaju: return False
        d = self.cakaju[k][1]; n = d.get("tool_name"); v = d.get("tool_input") if isinstance(d.get("tool_input"), dict) else {}; r = {"behavior": "allow"}
        if not povolit: r = {"behavior": "deny", "message": odpoved or tr("Človek to nepovolil. Nehľadaj obchádzku: vysvetli mu, prečo to potrebuješ, alebo zvoľ iný postup.")}
        elif n == "AskUserQuestion": r["updatedInput"] = {**v, "answers": {str(v["questions"][0].get("question")): odpoved}} if v.get("questions") else v
        elif n == "ExitPlanMode": r["updatedInput"] = v
        ok = self._odpovedz_hooku(k, {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": r}})
        if ok:
            t, p, _n = ziadost_popis(d); t = tr("Odpovedal si: {}", odpoved) if n == "AskUserQuestion" and povolit else tr("Povolil si: {}" if povolit else "Zamietol si: {}", t)
            self.d.zapis(self.teraz(), "povolenie", t, p, "ok" if povolit else "zamietnute", self.p.nazov(d.get("cwd") or ""), str(d.get("session_id") or ""))
        self._zmena(); return ok
    # ------------------------------------------------------------ zoznam relácií a účet
    def _naplanuj(self):
        if self.casovac: GLib.source_remove(self.casovac)
        a = self.s.prehlad(self.teraz())["pocet"]; self.casovac = GLib.timeout_add_seconds(3 if a["pracuje"] or a["caka"] else 12, self._tik)
    def _tik(self): self.casovac = 0; self._zoznam(); self._naplanuj(); return False
    def _spytaj(self, argv, hotovo):
        def po(p, r):
            try: ok, von, _c = p.communicate_utf8_finish(r); o = json.loads(von)
            except (GLib.Error, ValueError, TypeError): o = None
            hotovo(o, p.get_successful())
        try: Gio.Subprocess.new([PRIAMO, *argv], Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE).communicate_utf8_async(None, None, po)
        except GLib.Error: hotovo(None, False)
    def _zoznam(self):
        if self.dopyt or self.s.pauza or not (Path.home() / ".claude").exists(): return
        self.dopyt = True
        def hotovo(z, ok):
            self.dopyt = False
            if not isinstance(z, list) or not ok or self.s.pauza: return
            nove = {x["sessionId"]: x["pid"] for x in z if isinstance(x, dict) and isinstance(x.get("pid"), int) and isinstance(x.get("sessionId"), str)}
            self.okna = {s: self.okna[s] if self.pidy.get(s) == p and s in self.okna else pauza.predkovia(p) for s, p in nove.items()}; self.pidy = nove; self.s.zoznam(z, self.teraz()); self._zmena()
        self._spytaj(["agents", "--json", "--all"], hotovo)
    def _zisti_ucet(self, potom=None):
        def hotovo(o, ok):
            self.ucet = bool(o.get("loggedIn", ok)) if isinstance(o, dict) else False; self._zmena()
            if potom: potom(self.ucet)
        self._spytaj(["auth", "status"], hotovo)
    # ------------------------------------------------------------ zverejnenie stavu
    def json(self):
        a = self.s.prehlad(self.teraz()); a["projekty"] = self.p.zoznam(); a["karty"] = self.p.karty(); a["ucet"] = self.ucet; a["stary"] = self.stary
        for w in a["prace"]: w["karta"] = self.karty.get(w["id"], ""); w["okna"] = self.okna.get(w["id"], []) if w["druh"] == "terminal" else []
        return json.dumps(a, ensure_ascii=False)
    def _zmena(self):
        if not self.brzda: self.brzda = GLib.timeout_add(60, self._zverejni)
    def _zverejni(self):
        self.brzda = 0; self._uloz(); a = self.json()
        if a == self.posledne: return False
        self.posledne = a; o = json.loads(a); self.bus.emit_signal(None, CESTA, "org.freedesktop.DBus.Properties", "PropertiesChanged", GLib.Variant("(sa{sv}as)", ("os.yuto.Praca", {"Stav": GLib.Variant("s", a)}, [])))
        teraz = {w["id"]: (w["stav"], w["text"]) for w in o["prace"]}
        if self.minule is not None:
            for i, x in teraz.items():
                m = self.minule.get(i)
                if x[0] == "caka" and m != x: self._ozvi("si-na-tahu", i)
                elif x[0] in ("hotovo", "zlyhalo") and m and m[0] != x[0]: self._ozvi(x[0], i)
        self.minule = teraz; self._priecinky(o); self._bdelost(o["pocet"]["pracuje"] > 0 and not o["pauza"]); return False
    def _uloz(self):
        p = json.dumps(self.s.pamat(), ensure_ascii=False)
        if p == self.ulozene: return
        try:
            PAMAT.parent.mkdir(parents=True, exist_ok=True, mode=0o700); n = PAMAT.with_suffix(".novy")
            with os.fdopen(os.open(n, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as o: o.write(p)
            os.replace(n, PAMAT); self.ulozene = p
        except OSError as e: print(tr("pamäť prác:"), e, file=sys.stderr)
    def _ozvi(self, druh, praca): self.bus.emit_signal(None, CESTA, "os.yuto.Praca", "Udalost", GLib.Variant("(ss)", (druh, praca)))
    def _priecinky(self, o):
        """priečinok projektu v Súboroch ukáže, kto v ňom práve robí"""
        for x in o["projekty"]:
            i = _PRIECINOK.get(o["projekty_stav"].get(x["nazov"]), "folder-yuto")
            if x["nazov"] == DOMOV or self.priecinky.get(x["cesta"]) == i: continue
            self.priecinky[x["cesta"]] = i
            try: Gio.File.new_for_path(x["cesta"]).set_attribute_string("metadata::custom-icon-name", i, Gio.FileQueryInfoFlags.NONE, None); st = os.stat(x["cesta"]); os.utime(x["cesta"], ns=(st.st_atime_ns, st.st_mtime_ns))
            except (GLib.Error, OSError): pass
    def _bdelost(self, ano):
        """kým Claude pracuje, počítač nezaspí a okno reštartu či odhlásenia na to upozorní (1 = odhlásenie, 4 = uspanie)"""
        if ano == bool(self.kluc): return
        c = ("org.gnome.SessionManager", "/org/gnome/SessionManager", "org.gnome.SessionManager")
        try:
            if ano: self.kluc = self.bus.call_sync(*c, "Inhibit", GLib.Variant("(susu)", ("os.yuto.NaTahu", 0, tr("Claude ešte pracuje, práca sa preruší"), 5)), GLib.VariantType("(u)"), 0, 2000, None).unpack()[0]
            else: k, self.kluc = self.kluc, 0; self.bus.call_sync(*c, "Uninhibit", GLib.Variant("(u)", (k,)), None, 0, 2000, None)
        except GLib.Error: self.kluc = 0
    # ------------------------------------------------------------ čo sa dá urobiť
    def _prekazka(self):
        """prečo sa práca teraz nedá začať; None = nič nebráni"""
        if self.s.pauza: return "chyba", tr("Claude stojí. Najprv ho pusti ďalej.")
        if self.ucet is False: self._spusti(["/usr/bin/yuto-vitaj", "--ucet"]); return "ucet", ""
        return None
    def _spusti_claude(self, argv, cwd, hotovo):
        x = self._prekazka()
        if x: hotovo(*x); return
        cwd = Path(cwd); cwd.mkdir(parents=True, exist_ok=True); sp = Gio.SubprocessLauncher.new(Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE | Gio.SubprocessFlags.STDIN_PIPE); sp.set_cwd(str(cwd))
        def po(p, r):
            try: _, von, ch = p.communicate_utf8_finish(r); v = zadanie.vysledok(p.get_exit_status() if p.get_if_exited() else -1, von or "", ch or "")
            except GLib.Error as e: v = ("chyba", texty.bezpecny(e.message, 200))
            if v[0] == "dovera": self.terminal(cwd, argv)          # dôveru priečinku potvrdí človek sám, v okne Claude Code
            elif v[0] == "ucet": self._zisti_ucet(); self._spusti(["/usr/bin/yuto-vitaj", "--ucet"])
            GLib.timeout_add(400, lambda: self._zoznam() or False); hotovo(*v)
        try: sp.spawnv([OBAL, *argv[1:]]).communicate_utf8_async(None, None, po)
        except GLib.Error as e: hotovo("chyba", texty.bezpecny(e.message, 200))
    def _odpis(self, w, text, hotovo):
        """bežiacu reláciu treba zastaviť, inak by Claude Code odpoveď dal jej kópii"""
        x = self._prekazka()
        if x: hotovo(*x); return
        def po(v, t):
            if v != "ok": self.s.odpis_zlyhal(w.id, self.teraz())
            self._zmena(); hotovo(v, t)
        self.s.odpisuje(w.id, text, self.teraz()); self._zmena()
        self._spytaj(["stop", w.bg], lambda *_: self._spusti_claude(["claude", "--resume", w.id, "--bg", "--", text], w.cwd or Path.home(), po))
    def _spusti(self, argv):
        try: Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE)
        except GLib.Error as e: print(argv[0], e.message, file=sys.stderr)
    def terminal(self, cwd, argv=None): self._spusti(["/usr/bin/yuto-terminal", f"--working-directory={cwd}"] + (["-e", *argv] if argv else []))
    def otvor(self, sid):
        w = self.s.prace.get(sid)
        if not w: return
        if w.bg: self.terminal(w.cwd or Path.home(), ["claude", "attach", w.bg])
        elif sid in self.karty: self.bus.call("os.yuto.Terminal", "/os/yuto/Terminal", "org.gtk.Actions", "Activate", GLib.Variant("(sava{sv})", ("ukaz-kartu", [GLib.Variant("s", self.karty[sid])], {})), None, 0, 3000, None, None)
    def pozastav(self):
        if self.s.pauza: return
        self.n += 1; pauza.zober(self.bus, list(self.pidy.values()), f"{os.getpid()}-{self.n}"); pauza.zmraz(self.bus); self.s.pauza = True; self._system("Pozastav"); self.d.zapis(self.teraz(), "pauza", tr("Pauza: všetko stojí")); self._zmena()
    def pokracuj(self):
        pauza.pust(self.bus)
        if self.s.pauza: self.s.pauza = False; self._system("Pokracuj"); self.d.zapis(self.teraz(), "pauza", tr("Claude pokračuje"))
        self._zmena(); GLib.timeout_add(1200, lambda: self._zoznam() or False)
    def _system(self, metoda):
        """pauza platí aj pre príkazy, ktoré Claude dostal povolené s právami správcu"""
        try: Gio.bus_get_sync(Gio.BusType.SYSTEM, None).call("os.yuto.System", "/os/yuto/System", "os.yuto.System", metoda, None, None, Gio.DBusCallFlags.NO_AUTO_START, 4000, None, None)
        except GLib.Error: pass
    def ukonci(self, prace):
        w = [self.s.prace[i] for i in prace if i in self.s.prace]
        for x in w:                    # signál dostanú ešte zmrazené, takže po uvoľnení už nič neurobia
            for k, (c, d) in list(self.cakaju.items()):
                if d.get("session_id") == x.id: self.cakaju.pop(k); c.close(None)
            if x.id in self.pidy:
                try: os.kill(self.pidy[x.id], signal.SIGTERM)
                except OSError: pass
        if self.s.pauza: self.pokracuj()
        for x in w:
            if x.bg: Gio.Subprocess.new([PRIAMO, "stop", x.bg], Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_SILENCE)
            self.d.zapis(self.teraz(), "pauza", tr("Ukončil si prácu: {}", x.nazov or self.p.nazov(x.cwd)), projekt=self.p.nazov(x.cwd), relacia=x.id); self.s.prace.pop(x.id, None)
        self._zmena()
    def _metoda(self, bus, odos, cesta, iface, meno, arg, inv):
        if self.ucet is False and meno in ("Zadaj", "ZadajOkno", "Odpis"): self._zisti_ucet(lambda _u: self._vykonaj(meno, arg, inv))      # prihlásiť sa medzitým mohol aj v Termináli
        else: self._vykonaj(meno, arg, inv)
    def _vykonaj(self, meno, arg, inv):
        a = arg.unpack(); vrat = inv.return_value; dvojica = lambda v, x: vrat(GLib.Variant("(ss)", (v, x)))
        try:
            if meno in ("Zadaj", "ZadajOkno"):
                c = self.p.cesta(a[1] or DOMOV)
                if not c: return dvojica("chyba", tr("Taký projekt tu nie je."))
                argv, cwd = zadanie.argumenty(a[0], self.p.dom, c, a[2], pozadie=meno == "Zadaj")
                if meno == "Zadaj": return self._spusti_claude(argv, cwd, dvojica)
                x = self._prekazka()
                if not x: Path(cwd).mkdir(parents=True, exist_ok=True); self.terminal(cwd, argv)
                return dvojica(*(x or ("ok", "")))
            if meno == "Odpis":
                w = self.s.prace.get(a[0])
                if not w or not a[1].strip(): return dvojica("chyba", tr("Táto práca už nebeží."))
                if not w.bg: self.otvor(a[0]); return dvojica("terminal", "")
                return self._odpis(w, a[1].strip(), dvojica)
            if meno == "Odpovedz": return vrat(GLib.Variant("(b)", (self.odpovedz(*a),)))
            if meno == "OtvorProjekt": ok = a[0] in self.p.otvor(a[0]); self._zmena(); return vrat(GLib.Variant("(b)", (ok,)))
            if meno == "NovyProjekt":
                try: self.p.otvor(self.p.nazov(str(self.p.novy(a[0])))); self._zmena(); ch = ""
                except (ZlyNazov, OSError) as e: ch = str(e)
                return vrat(GLib.Variant("(s)", (ch,)))
            if meno == "Ucet": return self._zisti_ucet(lambda u: vrat(GLib.Variant("(b)", (u,))))
            if meno == "Pozastav": self.pozastav()
            elif meno == "Pokracuj": self.pokracuj()
            elif meno == "Ukonci": self.ukonci([a[0]])
            elif meno == "UkonciVsetko": self.ukonci([w["id"] for w in self.s.prehlad(self.teraz())["prace"] if w["stav"] in ("pracuje", "caka")])
            elif meno == "Skry" and a[0] == "system": self._odloz_aktualizaciu()
            elif meno == "Skry": self.s.skry(a[0], self.teraz()); self._zmena()
            elif meno == "Otvor": self.otvor(a[0])
            elif meno == "ZavriProjekt": self.p.zavri(a[0]); self._zmena()
            elif meno == "Terminal": self.terminal(self.p.cesta(a[0]) or Path.home(), ["claude"] if a[1] else None)
            elif meno == "Zapis": self.d.zapis(self.teraz(), *a[:4], projekt=a[4])
            vrat(None)
        except (ValueError, GLib.Error, OSError) as e: inv.return_dbus_error("os.yuto.Praca.Chyba", texty.bezpecny(getattr(e, "message", "") or str(e), 300))

def main():
    loop = GLib.MainLoop(); s = Sluzba(loop)
    for sig in (signal.SIGTERM, signal.SIGINT): signal.signal(sig, lambda *_: loop.quit())
    GLib.timeout_add(500, lambda: True)      # aby sa signály Pythonu dostali na rad
    s.start(Gio.bus_get_sync(Gio.BusType.SESSION, None)); loop.run()
    for k in list(s.cakaju): s._odpovedz_hooku(k, {})     # hooky pustí a Claude Code sa spýta v termináli
