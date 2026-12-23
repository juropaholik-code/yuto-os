"""Pravé tlačidlo v Súboroch: „Zadať Claudovi…“ pripojí vybrané súbory k zadaniu, „Otvoriť v termináli“ otvorí priečinok."""
from urllib.parse import unquote, urlsplit
from gi.repository import Gio, GLib, GObject, Nautilus

NAJVIAC = 200

def cesta(f):
    u = urlsplit(f.get_uri()); return unquote(u.path) if u.scheme == "file" else ""

class YutoPonuka(GObject.GObject, Nautilus.MenuProvider):
    def _polozka(self, meno, nazov, symbol, akcia):
        p = Nautilus.MenuItem(name=f"Yuto::{meno}", label=nazov, icon=symbol); p.connect("activate", lambda *_: akcia()); return p
    def _zadaj(self, cesty):
        Gio.bus_get_sync(Gio.BusType.SESSION, None).call("org.gnome.Shell", "/os/yuto/Shell", "os.yuto.Shell", "UkazZadanie", GLib.Variant("(as)", (cesty[:NAJVIAC],)), None, 0, 3000, None, None)
    def _terminal(self, c):
        try: Gio.Subprocess.new(["/usr/bin/yuto-terminal", f"--working-directory={c}"], Gio.SubprocessFlags.NONE)
        except GLib.Error: pass
    def _ponuka(self, subory, priecinok):
        c = [x for x in map(cesta, subory) if x]
        if not c: return []
        o = [self._polozka("Zadaj", "Zadať Claudovi…", "yuto-zadanie-symbolic", lambda: self._zadaj(c))]
        if priecinok: o.append(self._polozka("Terminal", "Otvoriť v termináli", "utilities-terminal-symbolic", lambda: self._terminal(c[0])))
        return o
    def get_file_items(self, *a): s = a[-1]; return self._ponuka(s, len(s) == 1 and s[0].is_directory())
    def get_background_items(self, *a): return self._ponuka([a[-1]], True)
