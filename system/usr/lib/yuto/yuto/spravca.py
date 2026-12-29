"""os.yuto.System: jediné dvere k právam správcu. Každá žiadosť má dôvod, presný príkaz a tvoje heslo.

Beží ako root, preto neverí ničomu, čo dostane: dôvod očistí, príkaz ukáže celý a recept si odloží skôr, než sa spýta.
"""
import contextlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from gi.repository import Gio, GLib
from . import texty, verzie
from .jazyk import preklad

tr = preklad("spravca")       # len pre to, čo ostáva v samotnom systéme; ľuďom hovorí služba vždy po slovensky a preloží si to ten, kto číta

XML = """<node><interface name="os.yuto.System">
 <method name="Spusti"><arg type="as" name="argv" direction="in"/><arg type="s" name="cwd" direction="in"/><arg type="s" name="dovod" direction="in"/><arg type="s" name="projekt" direction="in"/><arg type="ah" name="prudy" direction="in"/><arg type="i" name="kod" direction="out"/></method>
 <method name="Postav"><arg type="s" name="popis" direction="in"/><arg type="h" name="recept" direction="in"/><arg type="u" name="verzia" direction="out"/></method>
 <method name="Obnov"><arg type="u" name="verzia" direction="out"/></method>
 <method name="Vrat"><arg type="u" name="verzia" direction="in"/></method>
 <method name="Verzie"><arg type="s" name="zoznam" direction="out"/></method>
 <method name="DobryStart"/><method name="Zrus"/><method name="Pozastav"/><method name="Pokracuj"/>
 <signal name="Postup"><arg type="u" name="verzia"/><arg type="s" name="stav"/><arg type="d" name="podiel"/><arg type="s" name="text"/></signal>
</interface></node>"""
CESTA, SLICE, ZDROJ = "/os/yuto/System", "yuto-spravca.slice", "/usr/share/yuto/zdroj"
PROSTREDIE = ["PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin", "HOME=/root", "LANG=" + os.environ.get("LANG", "C.UTF-8"), "TERM=dumb"]
POLKIT = ("org.freedesktop.PolicyKit1", "/org/freedesktop/PolicyKit1/Authority", "org.freedesktop.PolicyKit1.Authority")
SD = ("org.freedesktop.systemd1", "/org/freedesktop/systemd1", "org.freedesktop.systemd1.Manager")

def bez(argv, **k): return subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=k.pop("timeout", 60), **k)

class System:
    def __init__(self, loop, sklad=None):
        self.loop, self.bus, self.sklad = loop, None, sklad or verzie.Sklad(); self.n = 0; self.bezi = {}; self.stavba = None; self.vieme = None; self.caka = 0; self.naposledy = time.time()
    def start(self, bus):
        self.bus = bus; bus.register_object(CESTA, Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], self._metoda, None, None)
        Gio.bus_own_name_on_connection(bus, "os.yuto.System", Gio.BusNameOwnerFlags.NONE, None, lambda *_: self.loop.quit()); GLib.timeout_add_seconds(30, self._odpocinok)
        for x in self.sklad.vsetky():
            if x["stav"] == "stavia": self.sklad.uprav(x["verzia"], stav="zlyhala", chyba="Stavbu prerušilo vypnutie počítača.")      # práve začíname, takže už nič nestavia
        if not self.sklad.vsetky(): self.sklad.prva(verzie.beziace(self._bootc())["teraz"] or f"{verzie.OBRAZ}:0.1", self._cas_instalacie())
    def _odpocinok(self):
        if not self.bezi and not self.stavba and not self.caka and time.time() - self.naposledy > 90: self.loop.quit()
        return True
    @staticmethod
    def _cas_instalacie():
        try: return os.stat("/etc/machine-id").st_mtime
        except OSError: return time.time()
    def _bootc(self):
        if self.vieme is not None: return self.vieme
        try: return json.loads(bez(["bootc", "status", "--format=json"]).stdout)
        except (OSError, ValueError, subprocess.SubprocessError): return {}
    @contextlib.contextmanager
    def _pod_zamkom(self):
        """kým bootc verziu pripravuje alebo ukladá, drží zámok a na otázku o stave by odpovedal až potom; dovtedy platí, čo sme vedeli predtým"""
        self.vieme = self._bootc()
        try: yield
        finally: self.vieme = None
    @staticmethod
    def _obrazy():
        try: return {f"{x}" for i in json.loads(bez(["podman", "images", "--format=json"]).stdout or "[]") for x in i.get("Names") or []}
        except (OSError, ValueError, subprocess.SubprocessError): return set()
    # ------------------------------------------------------------ kto sa pýta a či smie
    def _odosielatel(self, meno):
        try:
            p = self.bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetConnectionCredentials", GLib.Variant("(s)", (meno,)), GLib.VariantType("(a{sv})"), 0, 3000, None).unpack()[0]
            with open(f"/proc/{p['ProcessID']}/cgroup") as f: claude = "/yuto-claude.slice/" in f.read()
            return int(p["UnixUserID"]), claude
        except (GLib.Error, OSError, KeyError): return -1, False
    def _over(self, odos, akcia, claude, dovod, prikaz, projekt, hotovo):
        """ukáže okno Povolenie; hotovo(None) = povolené, hotovo(text) = prečo nie"""
        self.n += 1; ident = f"yuto-{self.n}"
        d = texty.povolenie(claude, dovod, prikaz, projekt)
        def odisiel(*_): self.bus.call(*POLKIT, "CancelCheckAuthorization", GLib.Variant("(s)", (ident,)), None, 0, 3000, None, None)
        straz = Gio.bus_watch_name_on_connection(self.bus, odos, Gio.BusNameWatcherFlags.NONE, None, odisiel)
        def po(b, r):
            Gio.bus_unwatch_name(straz); self.caka -= 1; self.naposledy = time.time()
            try: ok, _vyzva, x = b.call_finish(r).unpack()[0]
            except GLib.Error as e: hotovo("Žiadosť sa zrušila." if "Cancelled" in e.message else texty.bezpecny(e.message, 200)); return
            hotovo(None if ok else "Človek to nepovolil." if x.get("polkit.dismissed") else "Práva správcu sa nepodarilo overiť.")
        self.caka += 1          # človek mohol odísť od počítača, okno naňho počká
        self.bus.call(*POLKIT, "CheckAuthorization", GLib.Variant("((sa{sv})sa{ss}us)", (("system-bus-name", {"name": GLib.Variant("s", odos)}), akcia, d, 1, ident)), GLib.VariantType("((bba{ss}))"), 0, GLib.MAXINT, None, po)
    # ------------------------------------------------------------ jeden príkaz
    def _spusti(self, odos, uid, argv, cwd, fdy, hotovo):
        self.n += 1; jednotka = f"yuto-spravca-{os.getpid()}-{self.n}"; s = Gio.SubprocessLauncher.new(Gio.SubprocessFlags.NONE); s.set_environ(PROSTREDIE + [f"YUTO_UZIVATEL={uid}"])
        s.set_cwd(cwd if cwd.startswith("/") and os.path.isdir(cwd) else "/"); s.take_stdin_fd(os.open("/dev/null", os.O_RDONLY)); s.take_stdout_fd(fdy[0]); s.take_stderr_fd(fdy[1])
        p = s.spawnv(["systemd-run", "--scope", "--quiet", "--collect", f"--slice={SLICE}", f"--unit={jednotka}", "--", *argv])
        zastav = lambda *_: self.bus.call(*SD, "StopUnit", GLib.Variant("(ss)", (f"{jednotka}.scope", "replace")), None, 0, 5000, None, None)
        straz = Gio.bus_watch_name_on_connection(self.bus, odos, Gio.BusNameWatcherFlags.NONE, None, zastav); self.bezi[jednotka] = uid
        def po(q, r): q.wait_finish(r); Gio.bus_unwatch_name(straz); self.bezi.pop(jednotka, None); self.naposledy = time.time(); hotovo(q.get_exit_status() if q.get_if_exited() else 128 + q.get_term_sig())
        p.wait_async(None, po)
    def _zmraz(self, metoda, uid):
        for j, u in self.bezi.items():
            if u == uid: self.bus.call(*SD, metoda, GLib.Variant("(s)", (f"{j}.scope",)), None, 0, 5000, None, None)
    # ------------------------------------------------------------ stavba novej verzie
    def _postup(self, n, stav, podiel, text):
        self.naposledy = time.time(); print(f"verzia {n}: {stav} {podiel:.2f} {text}", flush=True)
        GLib.idle_add(lambda: self.bus.emit_signal(None, CESTA, "os.yuto.System", "Postup", GLib.Variant("(usds)", (n, stav, podiel, texty.bezpecny(text, 300)))) and False)
    def _beh(self, argv, log, na_riadok=None):
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"\n$ {texty.prikaz(argv)}\n"); f.flush()
            p = subprocess.Popen(["systemd-inhibit", "--what=sleep", "--who=YUTO OS", "--why=" + tr("Stavia sa nová verzia systému"), *argv], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", bufsize=1, env=dict(x.split("=", 1) for x in PROSTREDIE), start_new_session=True)
            self.stavba["proces"] = p
            for r in p.stdout:
                f.write(r); f.flush()
                if na_riadok: na_riadok(r.rstrip("\n"))
            if p.wait() or self.stavba.get("zrus"): raise RuntimeError(f"Skončilo sa to chybou: {texty.skrat(texty.prikaz(argv), 80)}")
    def _stavaj(self, n, obnov):
        x = self.sklad.daj(n); log = self.sklad.k / str(n) / "postav.log"; os.chmod(self.sklad.k / str(n), 0o755); log.touch(mode=0o644)
        try:
            with self._pod_zamkom():
                z, o, zaklad = 0.0, self._obrazy(), self.sklad.zaklad(n)
                if obnov:
                    self._postup(n, "stavia", .02, "Sťahuje čerstvú Fedoru"); self._beh(["podman", "build", "--pull=newer", "-t", zaklad, "-f", f"{ZDROJ}/Containerfile", ZDROJ], log, lambda r: (k := verzie.krok(r)) and self._postup(n, "stavia", .02 + .6 * k[0] / k[1], k[2])); z = .62
                elif zaklad not in o:
                    self._postup(n, "stavia", .02, "Pripravuje základ, prvý raz to trvá dlhšie"); self._beh(["bootc", "image", "copy-to-storage", "--target", zaklad], log); z = .35
                    p = self.sklad.daj(1)["obraz"]
                    if p.startswith("localhost/") and p not in o and p == verzie.beziace(self._bootc())["teraz"]: self._beh(["podman", "tag", zaklad, p], log)    # aby sa dalo vrátiť až na začiatok
                self._beh(["podman", "tag", zaklad, verzie.ZAKLAD], log)
                def riadok(r):
                    k = verzie.krok(r)
                    if k: self._postup(n, "stavia", z + (.85 - z) * (k[0] - 1) / k[1], k[2])
                self._beh(["podman", "build", "--pull=missing", "-t", x["obraz"], str(self.sklad.zdroj(n))], log, riadok)
                self._postup(n, "stavia", .86, "Pripravuje na spustenie"); self._beh(["bootc", "switch", "--transport", "containers-storage", x["obraz"]], log)
            self.sklad.uprav(n, stav="pripravena"); self._upratanie(); self._postup(n, "hotovo", 1, "Nová verzia je pripravená, spustí sa po reštarte")
        except Exception as e:                       # noqa: BLE001  chyba sa ukáže človeku aj Claudovi, bežiaceho systému sa netýka
            if self.stavba.get("zrus"): self.sklad.uprav(n, stav="zlyhala", chyba="Stavbu si zrušil.", zrusena=True); self._postup(n, "zrusene", 1, "Stavbu si zrušil."); return
            ch = verzie.pricina(log.read_text(errors="replace")) or str(e); self.sklad.uprav(n, stav="zlyhala", chyba=texty.bezpecny(ch, 300)); self._postup(n, "zlyhalo", 1, ch)
        finally: self.stavba = None; self.naposledy = time.time()
    def _upratanie(self):
        for o in self.sklad.na_zmazanie(verzie.beziace(self._bootc()), self._obrazy()): bez(["podman", "rmi", o])
    def _zacni(self, popis, autor, zm, zdroj, na, obnov=False):
        n = self.sklad.nova(popis, autor, zm, time.time(), zdroj, na, obnov); self.stavba = {"verzia": n}; threading.Thread(target=self._stavaj, args=(n, obnov), daemon=True).start(); return n
    def _vrat(self, n):
        self._postup(n, "vracia", 0, "Pripravuje túto verziu…"); b, obraz = verzie.beziace(self._bootc()), self.sklad.daj(n)["obraz"]; a = verzie.cesta_k(obraz, b, self._obrazy())
        with self._pod_zamkom(): r = bez(a, timeout=1800) if a else None
        if r and r.returncode: raise ValueError(texty.bezpecny(r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "Návrat sa nepodaril.", 300))
        self._postup(n, *("ostava", 1, "Po reštarte ostane terajšia verzia") if obraz == b["teraz"] else ("vratene", 1, "Po reštarte sa spustí táto verzia"))
    # ------------------------------------------------------------ D-Bus
    def _metoda(self, bus, odos, cesta, iface, meno, arg, inv):
        self.naposledy = time.time(); a = arg.unpack(); uid, claude = self._odosielatel(odos); vrat = inv.return_value
        chyba = lambda t, k="Chyba": inv.return_dbus_error(f"os.yuto.System.{k}", t)
        fd = lambda i: inv.get_message().get_unix_fd_list().get(i)
        try:
            if meno == "DobryStart":                   # volá ju každá relácia, keď prostredie nabehne; nič od volajúceho neberie, preto sa nepýta
                if 1000 <= uid < 60578: threading.Thread(target=lambda: bez(["unshare", "--mount", "/usr/libexec/yuto/dobry-start"]), daemon=True).start(); return vrat(None)
            if meno == "Verzie": return vrat(GLib.Variant("(s)", (json.dumps({"verzie": self.sklad.prehlad(verzie.beziace(self._bootc()), self._obrazy()), "stavia": self.stavba["verzia"] if self.stavba else 0}, ensure_ascii=False),)))
            if meno == "Pozastav": self._zmraz("FreezeUnit", uid); return vrat(None)
            if meno == "Pokracuj": self._zmraz("ThawUnit", uid); return vrat(None)
            if meno == "Zrus":
                if self.stavba and uid in (0, self.stavba.get("uid", uid)):
                    self.stavba["zrus"] = True; p = self.stavba.get("proces")
                    if p and p.poll() is None: os.killpg(p.pid, 15)
                return vrat(None)
            if meno == "Spusti":
                argv, cwd, dovod, projekt, prudy = a
                if not argv or not argv[0].strip(): return chyba("Chýba príkaz.")
                if len(texty.bezpecny(dovod)) < 8: return chyba("Napíš jednou vetou, prečo to treba. Človek sa podľa nej rozhodne.")
                if len(prudy) != 2: return chyba("Chýba výstup.")
                fdy = [fd(i) for i in prudy]
                def po(preco):
                    if preco:
                        for f in fdy: os.close(f)
                        return chyba(preco, "Nepovolene")
                    try: self._spusti(odos, uid, argv, cwd, fdy, lambda k: vrat(GLib.Variant("(i)", (k,))))
                    except (GLib.Error, OSError) as e: chyba(texty.bezpecny(str(e), 200))
                return self._over(odos, "os.yuto.System.spusti", claude, dovod, texty.prikaz(argv), projekt, po)
            if self.stavba: return chyba("Práve sa stavia iná verzia. Počkaj, kým sa dokončí.")
            if meno == "Postav":
                h = fd(a[1]); data = b""
                with os.fdopen(h, "rb") as f: f.seek(0); data = f.read(verzie.MAX + 1)
                self.n += 1; docas = self.sklad.k.parent / f"pripravuje/{os.getpid()}-{self.n}"; verzie.rozbal(data, docas); novy = verzie.precitaj(docas)
                b = verzie.beziace(self._bootc()); na = self.sklad.nadvazuje(b); zle = verzie.skontroluj(novy); zm = verzie.zmeny(verzie.v_reci(verzie.precitaj(self.sklad.zaklad_zdroj(b)), novy), novy)
                if zle or not zm: return chyba(zle or "Recept sa od poslednej verzie nezmenil, nie je čo stavať.")
                def po(preco): return chyba(preco, "Nepovolene") if preco else vrat(GLib.Variant("(u)", (self._zacni(a[0], "claude" if claude else "ty", zm, docas, na),))) if not self.stavba else chyba("Práve sa stavia iná verzia.")
                return self._over(odos, "os.yuto.System.postav", claude, a[0], "\n".join(zm), "Systém", po)
            if meno == "Obnov":
                b = verzie.beziace(self._bootc()); na, z = self.sklad.nadvazuje(b), self.sklad.zaklad_zdroj(b); docas = self.sklad.k.parent / f"pripravuje/{os.getpid()}-obnov"; docas.mkdir(parents=True, exist_ok=True)
                for c, t in (verzie.precitaj(z) or verzie.povodny()).items():
                    (docas / c).parent.mkdir(parents=True, exist_ok=True); (docas / c).write_bytes((z / c).read_bytes() if z and (z / c).exists() else t.encode())
                def po(preco): return chyba(preco, "Nepovolene") if preco else vrat(GLib.Variant("(u)", (self._zacni("Čerstvá Fedora a programy", "system", [], docas, na, True),)))
                return self._over(odos, "os.yuto.System.postav", claude, "Stiahnuť čerstvú Fedoru a postaviť z nej novú verziu systému", "yuto obnov", "Systém", po)
            if meno == "Vrat":
                x = self.sklad.daj(a[0])
                if not x: return chyba("Taká verzia tu nie je.")
                def po(preco):
                    if preco: return chyba(preco, "Nepovolene")
                    def praca():
                        try: self._vrat(a[0]); GLib.idle_add(lambda: vrat(None) and False)
                        except (ValueError, OSError, subprocess.SubprocessError) as e: t = str(e); GLib.idle_add(lambda: chyba(t) and False)
                    threading.Thread(target=praca, daemon=True).start()
                ostat = x["obraz"] == verzie.beziace(self._bootc())["teraz"]
                return self._over(odos, "os.yuto.System.vrat", claude, f"Ostať pri terajšej verzii: {x['popis']}" if ostat else f"Vrátiť systém na verziu {a[0]}: {x['popis']}", f"yuto vrat {a[0]}", "Systém", po)
        except (ValueError, OSError, GLib.Error, subprocess.SubprocessError) as e: chyba(texty.bezpecny(getattr(e, "message", "") or str(e), 300))

def main():
    if os.geteuid(): sys.exit(tr("os.yuto.System beží len ako správca"))
    os.umask(0o022); loop = GLib.MainLoop(); s = System(loop); s.start(Gio.bus_get_sync(Gio.BusType.SYSTEM, None)); loop.run()
