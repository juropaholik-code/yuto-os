"""Spoločné diely okien YUTO OS: farby dňa a noci, dva lístky a spojenie so službou os.yuto.Praca."""
import json
import os
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Graphene, Gsk, Gtk, Pango
from . import prehlady, texty
from .jazyk import preklad

tr = preklad("okno")

ZDIELANE = Path(os.environ.get("YUTO_ZDIELANE", "/usr/share/yuto"))
FARBY = json.loads((ZDIELANE / "farby.json").read_text())
CENTER, START, END, FILL = Gtk.Align.CENTER, Gtk.Align.START, Gtk.Align.END, Gtk.Align.FILL
_L = Gsk.Path.parse("M54 96H46Q43 96 43 93C43 76 27 68 17 48C10 34 7.4 21 7.6 10.4Q7.7 7.6 10.4 8.2C32 13.4 57 41 57 74V93Q57 96 54 96Z")
_R = Gsk.Path.parse("M46 96H54Q57 96 57 93C57 76 73 68 83 48C90 34 92.6 21 92.4 10.4Q92.3 7.6 89.6 8.2C68 13.4 43 41 43 74V93Q43 96 46 96Z")
_O = Gsk.Path.parse("M50 44.01C54.34 53.04 57 63.23 57 74V93Q57 96 54 96H46Q43 96 43 93V74C43 63.23 45.66 53.04 50 44.01Z")
# farba ľavého a pravého lístka, spoločného kúska a ktorý z nich je navrchu
_STAVY = {"ty": ("you", "dim", None, "L"), "claude": ("dim", "ai", None, "R"), "spolu": ("you", "ai", "both", "R"), "ticho": ("dim", "dim", None, "R"), "stoji": ("ink2", "ink2", None, "R"), "len-ty": ("you", None, None, "L")}

def noc(): return Adw.StyleManager.get_default().get_dark()
def farba(meno, n=None):
    c = Gdk.RGBA(); c.parse(FARBY["noc" if (noc() if n is None else n) else "den"][meno]); return c

def kresli_listky(s, x, y, velkost, stav, n):
    l, r, o, navrch = _STAVY[stav]; s.save(); s.translate(Graphene.Point().init(x, y)); s.scale(velkost / 100, velkost / 100)
    for c, f in ([(_R, r), (_L, l)] if navrch == "L" else [(_L, l), (_R, r)]) + [(_O, o)]:
        if f: s.append_fill(c, Gsk.FillRule.WINDING, farba(f, n))
    s.restore()
def kresli_plochu(s, x, y, w, h, r, f):
    o = Gsk.RoundedRect(); o.init_from_rect(Graphene.Rect().init(x, y, w, h), r); s.push_rounded_clip(o); s.append_color(f, Graphene.Rect().init(x, y, w, h)); s.pop()

class Listky(Gtk.Widget):
    """dva lístky; svieti ten, kto je na ťahu. `rezim` drží farby dňa alebo noci aj mimo vzhľadu systému"""
    __gtype_name__ = "YutoListky"
    def __init__(self, velkost=16, stav="ticho", rezim=None, **k):
        super().__init__(halign=CENTER, valign=CENTER, accessible_role=Gtk.AccessibleRole.PRESENTATION, **k); self.velkost, self._stav, self._rezim = velkost, stav, rezim
        self.connect("map", lambda *_: self._sleduj(True)); self.connect("unmap", lambda *_: self._sleduj(False)); self._signal = 0
    def _sleduj(self, ano):
        m = Adw.StyleManager.get_default()
        if ano and not self._signal: self._signal = m.connect("notify::dark", lambda *_: self.queue_draw())
        elif not ano and self._signal: m.disconnect(self._signal); self._signal = 0
    def nastav(self, stav):
        if stav != self._stav: self._stav = stav; self.queue_draw()
    def do_measure(self, smer, _pre): return self.velkost, self.velkost, -1, -1
    def do_snapshot(self, s): v = min(self.get_width(), self.get_height()); kresli_listky(s, (self.get_width() - v) / 2, (self.get_height() - v) / 2, v, self._stav, noc() if self._rezim is None else self._rezim == "noc")

# ---------------------------------------------------------------- skladanie
def trieda(w, *t):
    for x in t:
        for y in x.split(): w.add_css_class(y)
    return w
def napis(text, *t, zalom=False, xalign=0, **k):
    w = Gtk.Label(label=text, xalign=xalign, **k)
    if zalom: w.set_wrap(True); w.set_wrap_mode(Pango.WrapMode.WORD_CHAR); w.set_natural_wrap_mode(Gtk.NaturalWrapMode.WORD)
    else: w.set_ellipsize(Pango.EllipsizeMode.END)
    return trieda(w, *t)
def skupina(smer, medzera, *deti, triedy="", **k):
    b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if smer == "v" else Gtk.Orientation.HORIZONTAL, spacing=medzera, **k)
    for d in deti:
        if d is not None: b.append(d)
    return trieda(b, triedy)
def rad(medzera, *d, **k): return skupina("h", medzera, *d, **k)
def stlpec(medzera, *d, **k): return skupina("v", medzera, *d, **k)
def ikona(meno, velkost=16, *t, **k): return trieda(Gtk.Image(icon_name=meno, pixel_size=velkost, **k), *t)
def tlacidlo(obsah, akcia, *t, tip="", **k):
    b = Gtk.Button(**k); b.set_child(obsah if isinstance(obsah, Gtk.Widget) else Gtk.Label(label=obsah)); b.connect("clicked", lambda *_: akcia())
    if tip: b.set_tooltip_text(tip); b.update_property([Gtk.AccessibleProperty.LABEL], [tip])
    return trieda(b, "y-tlacidlo" if not t else t[0], *t[1:])
def ikonove(meno, tip, akcia, *t): return tlacidlo(ikona(meno), akcia, "flat", "y-ikonove", *t, tip=tip, valign=CENTER)
def rolovanie(obsah, **k): s = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, **k); s.set_child(obsah); return s
def vyprazdni(b):
    while (d := b.get_first_child()): b.remove(d)

def hlavicka(ikonka, nazov, popis=""):
    """hlavička okna: ikona, tučný názov a tlmený popis vľavo; vráti (Adw.HeaderBar, názov, popis)"""
    h = Adw.HeaderBar(show_title=False); n = napis(nazov, "y-nazov"); p = napis(popis, "y-popis", ellipsize=Pango.EllipsizeMode.START); p.set_ellipsize(Pango.EllipsizeMode.START)
    h.pack_start(rad(9, ikona(ikonka, 24), n, p, triedy="y-hlavicka")); trieda(h, "y-lista"); return h, n, p

# ---------------------------------------------------------------- vzhľad aplikácie
def vzhlad():
    m = Adw.StyleManager.get_default(); c = ZDIELANE / "gtk/aplikacie.css"
    p = Gtk.CssProvider(); p.load_from_path(str(c)); Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)      # nad vzhľadom systému, inak by prefarbil aj vlastné tlačidlá
    def rezim(*_): p.set_property("prefers-color-scheme", Gtk.InterfaceColorScheme.DARK if m.get_dark() else Gtk.InterfaceColorScheme.LIGHT)
    m.connect("notify::dark", rezim); rezim()
    if Gio.Settings.new("org.gnome.desktop.interface").get_string("clock-format") == "12h": prehlady.HODINY = "%-I:%M %p"

# ---------------------------------------------------------------- služba relácie
class Praca:
    """asynchrónne spojenie s os.yuto.Praca; okno ostane použiteľné, aj keď služba nebeží"""
    MENO, CESTA = "os.yuto.Praca", "/os/yuto/Praca"
    def __init__(self, zmena=None):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None); self.stav = {}; self.zmena = zmena or (lambda _s: None)
        self.bus.signal_subscribe(self.MENO, "org.freedesktop.DBus.Properties", "PropertiesChanged", self.CESTA, self.MENO, 0, lambda _b, _s, _c, _i, _m, p: self._prislo(p.unpack()[1].get("Stav")))
        Gio.bus_watch_name_on_connection(self.bus, self.MENO, Gio.BusNameWatcherFlags.AUTO_START, lambda *_: self._zisti(), lambda *_: self._prislo("{}"))
    def _zisti(self):
        def po(b, r):
            try: self._prislo(b.call_finish(r).unpack()[0])
            except GLib.Error: pass
        self.bus.call(self.MENO, self.CESTA, "org.freedesktop.DBus.Properties", "Get", GLib.Variant("(ss)", (self.MENO, "Stav")), GLib.VariantType("(v)"), 0, 5000, None, po)
    def _prislo(self, t):
        if t is None: return
        try: self.stav = json.loads(t)
        except ValueError: return
        self.zmena(self.stav)
    def volaj(self, metoda, typ="()", hodnoty=(), navrat=None, hotovo=None, cas=120000):
        """hotovo(výsledok, chyba)"""
        def po(b, r):
            try: v = b.call_finish(r).unpack(); ch = ""
            except GLib.Error as e: v, ch = None, texty.z_dbus(e)
            if hotovo: hotovo(v, ch)
        self.bus.call(self.MENO, self.CESTA, self.MENO, metoda, GLib.Variant(typ, hodnoty), GLib.VariantType(navrat) if navrat else None, 0, cas, None, po)
def plocha(metoda, typ="()", hodnoty=()):
    Gio.bus_get_sync(Gio.BusType.SESSION, None).call("org.gnome.Shell", "/os/yuto/Shell", "os.yuto.Shell", metoda, GLib.Variant(typ, hodnoty), None, 0, 3000, None, None)
def projekt_plochy():
    """priečinok projektu, na ktorého ploche človek je; na Domove a bez prostredia prázdny text"""
    try: return Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync("org.gnome.Shell", "/os/yuto/Shell", "org.freedesktop.DBus.Properties", "Get", GLib.Variant("(ss)", ("os.yuto.Shell", "Projekt")), GLib.VariantType("(v)"), Gio.DBusCallFlags.NO_AUTO_START, 500, None).unpack()[0]
    except GLib.Error: return ""

# ---------------------------------------------------------------- systémová služba
class System:
    """os.yuto.System: verzie systému; postup(verzia, stav, podiel, text) hlási priebeh stavby"""
    MENO, CESTA = "os.yuto.System", "/os/yuto/System"
    def __init__(self, postup=None):
        try: self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        except GLib.Error: self.bus = None; return
        if postup: self.bus.signal_subscribe(self.MENO, self.MENO, "Postup", self.CESTA, None, 0, lambda _b, _s, _c, _i, _m, p: postup(*p.unpack()))
    def volaj(self, metoda, typ=None, hodnoty=(), navrat=None, hotovo=None):
        """hotovo(výsledok, chyba); na heslo sa môže čakať ľubovoľne dlho"""
        if not self.bus: return hotovo and hotovo(None, tr("Systémová zbernica nebeží."))
        def po(b, r):
            try: v = b.call_finish(r).unpack(); ch = ""
            except GLib.Error as e: v, ch = None, texty.z_dbus(e)
            if hotovo: hotovo(v, ch)
        self.bus.call(self.MENO, self.CESTA, self.MENO, metoda, GLib.Variant(typ, hodnoty) if typ else None, GLib.VariantType(navrat) if navrat else None, 0, GLib.MAXINT, None, po)
def restartuj():
    """okno s otázkou ukáže plocha, neuložená práca sa tak nestratí"""
    Gio.bus_get_sync(Gio.BusType.SESSION, None).call("org.gnome.SessionManager", "/org/gnome/SessionManager", "org.gnome.SessionManager", "Reboot", None, None, 0, -1, None, None)

# ---------------------------------------------------------------- aplikácia s jedným oknom
class Aplikacia(Adw.Application):
    """Každé spustenie prinesie to isté okno dopredu; `okno(app)` ho vytvorí a jeho `prepni(argv)` spracuje prepínače"""
    def __init__(self, ident, okno):
        super().__init__(application_id=ident, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE | Gio.ApplicationFlags.ALLOW_REPLACEMENT); self._okno = okno; self.okno = None
        for meno, klavesy, akcia in (("zavri", ["<Control>w", "<Control>q"], lambda: self.okno and self.okno.close()),): a = Gio.SimpleAction.new(meno, None); a.connect("activate", lambda *_, f=akcia: f()); self.add_action(a); self.set_accels_for_action(f"app.{meno}", klavesy)
    def do_startup(self): Adw.Application.do_startup(self); vzhlad()
    def do_command_line(self, p):
        if not self.okno: self.okno = self._okno(self); self.okno.connect("close-request", lambda *_: setattr(self, "okno", None) or False)
        self.okno.prepni(p.get_arguments()[1:]); self.okno.present(); return 0
def prepinac(argv, meno):
    """hodnota za --meno alebo v tvare --meno=hodnota"""
    for i, x in enumerate(argv):
        if x == f"--{meno}": return argv[i + 1] if i + 1 < len(argv) else ""
        if x.startswith(f"--{meno}="): return x.split("=", 1)[1]
    return None
def otazka(rodic, nadpis, text, ano, akcia, nebezpecne=False, nie=tr("Zrušiť")):
    d = Adw.AlertDialog(heading=nadpis, body=text, close_response="nie", default_response="nie" if nebezpecne else "ano"); d.add_response("nie", nie); d.add_response("ano", ano)
    d.set_response_appearance("ano", Adw.ResponseAppearance.DESTRUCTIVE if nebezpecne else Adw.ResponseAppearance.SUGGESTED); d.connect("response", lambda _d, r: akcia() if r == "ano" else None); d.present(rodic)
def sprava(rodic, nadpis, text): d = Adw.AlertDialog(heading=nadpis, body=text, close_response="ok"); d.add_response("ok", tr("Rozumiem")); d.present(rodic)
