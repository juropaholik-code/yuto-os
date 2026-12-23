"""Pauza: zmrazí všetko, čo Claude robí (systemd, cgroup freezer), a zase to pustí."""
import os
from gi.repository import Gio, GLib
from .jazyk import preklad

tr = preklad("pauza")

SLICE = "yuto-claude.slice"
_SYS = ("org.freedesktop.systemd1", "/org/freedesktop/systemd1", "org.freedesktop.systemd1.Manager")

def _volaj(bus, metoda, arg, navrat=None): return bus.call_sync(*_SYS, metoda, arg, GLib.VariantType(navrat) if navrat else None, Gio.DBusCallFlags.NONE, 8000, None)

def cgroup(pid):
    try:
        with open(f"/proc/{pid}/cgroup") as f: return f.read().strip().split("::", 1)[-1]
    except OSError: return ""

def potomkovia(pid):
    """proces a všetky jeho deti"""
    o, rad = [], [pid]
    while rad:
        p = rad.pop()
        if p in o: continue
        o.append(p)
        try:
            for t in os.listdir(f"/proc/{p}/task"):
                with open(f"/proc/{p}/task/{t}/children") as f: rad += [int(x) for x in f.read().split()]
        except (OSError, ValueError): pass
    return o

def predkovia(pid):
    """proces a jeho rodičia, aby sa dalo nájsť okno, v ktorom beží"""
    o = []
    while pid > 1 and pid not in o and len(o) < 24:
        o.append(pid)
        try:
            with open(f"/proc/{pid}/stat") as f: pid = int(f.read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError): break
    return o

def zober(bus, pidy, n):
    """relácie spustené mimo nášho obalu (napríklad z editora) presunie k ostatným, aby pauza platila aj pre ne"""
    cudzie = [p for h in pidy for p in potomkovia(h) if SLICE not in cgroup(p) and "/user@" in cgroup(p)]
    if not cudzie: return 0
    v = [("PIDs", GLib.Variant("au", cudzie)), ("Slice", GLib.Variant("s", SLICE)), ("Description", GLib.Variant("s", tr("Claude Code (prevzaté)")))]
    try: _volaj(bus, "StartTransientUnit", GLib.Variant("(ssa(sv)a(sa(sv)))", (f"yuto-claude-prevzate-{n}.scope", "fail", v, [])), "(o)")
    except GLib.Error: return 0
    return len(cudzie)

def zmraz(bus): _volaj(bus, "FreezeUnit", GLib.Variant("(s)", (SLICE,)))
def pust(bus): _volaj(bus, "ThawUnit", GLib.Variant("(s)", (SLICE,)))

def stoji(bus):
    """skutočný stav z jadra, aby pauza prežila aj reštart služby"""
    try:
        c = _volaj(bus, "LoadUnit", GLib.Variant("(s)", (SLICE,)), "(o)").unpack()[0]
        return bus.call_sync(_SYS[0], c, "org.freedesktop.DBus.Properties", "Get", GLib.Variant("(ss)", ("org.freedesktop.systemd1.Unit", "FreezerState")), GLib.VariantType("(v)"), Gio.DBusCallFlags.NONE, 3000, None).unpack()[0] in ("frozen", "freezing")
    except GLib.Error: return False
