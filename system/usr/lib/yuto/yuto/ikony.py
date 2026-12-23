"""Ikony cudzích programov dostanú papierovú dlaždicu, aby sadli k ostatným."""
import configparser
import hashlib
import json
from pathlib import Path

VEL = 256
_PORADIE = ["scalable", "512x512", "256x256", "192x192", "128x128", "96x96", "72x72", "64x64", "48x48"]

def _aplikacie(cesty):
    videne = {}
    for c in cesty:
        for f in sorted((Path(c) / "applications").rglob("*.desktop")) if (Path(c) / "applications").is_dir() else []:
            i = str(f.relative_to(Path(c) / "applications")).replace("/", "-")
            if i in videne: continue
            p = configparser.RawConfigParser(strict=False, interpolation=None)
            try: p.read(f, encoding="utf-8"); d = p["Desktop Entry"]
            except (configparser.Error, KeyError, OSError, UnicodeDecodeError): continue
            videne[i] = None if d.get("NoDisplay", "").lower() == "true" or d.get("Hidden", "").lower() == "true" or d.get("Type") != "Application" else d.get("Icon", "").strip()
    return {x for x in videne.values() if x}

def _najdi(meno, cesty):
    if meno.startswith("/"): return Path(meno) if Path(meno).is_file() else None
    if meno.endswith((".png", ".svg", ".xpm")): meno = meno[:-4]
    for c in cesty:
        for v in _PORADIE:
            for k in ("svg", "png"):
                f = Path(c) / f"icons/hicolor/{v}/apps/{meno}.{k}"
                if f.is_file(): return f
        for k in ("svg", "png"):
            f = Path(c) / f"pixmaps/{meno}.{k}"
            if f.is_file(): return f
    return None

def _nakresli(zdroj, dlazdica, kam):
    import cairo
    import gi
    gi.require_version("Rsvg", "2.0"); gi.require_version("GdkPixbuf", "2.0"); gi.require_version("Gdk", "4.0")
    from gi.repository import GdkPixbuf, Rsvg
    im = cairo.ImageSurface(cairo.FORMAT_ARGB32, VEL, VEL); k = cairo.Context(im)
    def svg(c, x, w): r = Rsvg.Rectangle(); r.x = r.y = x; r.width = r.height = w; Rsvg.Handle.new_from_file(str(c)).render_document(k, r)
    svg(dlazdica, 0, VEL); w = VEL * .60; x = (VEL - w) / 2 - VEL * .004
    if zdroj.suffix == ".svg": svg(zdroj, x, w)
    else:
        p = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(zdroj), int(w), int(w), True); ok, data = p.save_to_bufferv("png", [], [])
        import io
        o = cairo.ImageSurface.create_from_png(io.BytesIO(data)); k.set_source_surface(o, x + (w - o.get_width()) / 2, x + (w - o.get_height()) / 2); k.paint()
    kam.parent.mkdir(parents=True, exist_ok=True); im.write_to_png(str(kam))

def oblec(cesty, moje):
    """vyrobí chýbajúce ikony, nepotrebné zmaže; vráti mená nových"""
    ciel = Path(moje) / "icons/Yuto/png/apps"; zapis = Path(moje) / "yuto/ikony.json"
    try: stav = json.loads(zapis.read_text()); assert isinstance(stav, dict)
    except (OSError, ValueError, AssertionError): stav = {}
    nase = set()
    for c in cesty:
        for d in ("scalable", "png"):
            p = Path(c) / f"icons/Yuto/{d}/apps"
            if p.is_dir() and p != ciel: nase |= {x.stem for x in p.iterdir()}
    dlazdica = next((Path(c) / "yuto/dlazdica.svg" for c in cesty if (Path(c) / "yuto/dlazdica.svg").is_file()), None)
    if not dlazdica: return []
    novy, vyrobene = {}, []
    for m in sorted(_aplikacie(cesty)):
        if m in nase or m.startswith("/"): continue          # ikonu zadanú cestou téma nahradiť nevie
        z = _najdi(m, cesty)
        if not z: continue
        try: odt = hashlib.sha1(z.read_bytes()).hexdigest()
        except OSError: continue
        f = ciel / f"{m}.png"
        if stav.get(m) == odt and f.exists(): novy[m] = odt; continue
        try: _nakresli(z, dlazdica, f)
        except Exception: f.unlink(missing_ok=True); continue  # poškodená cudzia ikona nesmie zastaviť ostatné
        novy[m] = odt; vyrobene.append(m)
    for m in stav:
        if m not in novy: (ciel / f"{m}.png").unlink(missing_ok=True)
    if novy != stav: zapis.parent.mkdir(parents=True, exist_ok=True); zapis.write_text(json.dumps(novy, indent=1, sort_keys=True))
    return vyrobene
