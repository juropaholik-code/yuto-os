"""Tapety YUTO OS: výhonok na kopci vo dne a v noci, a dve tiché verzie."""
import re
import sys
import cairo
import gi
gi.require_version("Rsvg", "2.0")
from gi.repository import Rsvg
sys.path.insert(0, __file__.rsplit("/", 1)[0] + "/predloha")
import ui
from tvary import LEAF_L, LEAF_R, LEAF_O, lf

def kopec(rezim, vyhonok=True):
    return re.sub(r'<svg [^>]*>', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMax slice">', ui.wall(mode=rezim, sprout=vyhonok), count=1)

def vzor(rezim):
    """vystrihované listy, veľmi tiché: nič neruší ikony ani okná"""
    bg, a, b = ("#EFE6F9", "#E3D5F4", "#F8F1E4") if rezim == "day" else ("#1D1628", "#261D35", "#181221")
    o = f'<rect width="1440" height="900" fill="{bg}"/>'
    for r in range(-1, 8):
        for s in range(-1, 13):
            x, y = s * 124 + (62 if r % 2 else 0), r * 132
            f = a if (s + r) % 3 else b
            o += f'<g transform="translate({x} {y}) scale(.86) rotate({-14 if (s * 7 + r * 5) % 4 < 2 else 16} 50 60)"><path d="{LEAF_L}" fill="{f}"/><path d="{LEAF_R}" fill="{f}"/><path d="{LEAF_O}" fill="{bg}" opacity=".5"/></g>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice">{o}</svg>'

def uvod():
    """prvá strana prvého nastavenia: výhonok priamo pred slnkom, výrez na šírku"""
    return re.sub(r'<svg [^>]*>', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 206 1440 634" preserveAspectRatio="xMidYMax slice">', ui.wall(sx=720, small=((250, 566, 74), (326, 560, 52), (1130, 618, 60))), count=1)

TAPETY = {"kopec": ("Kopec", kopec, "Hill"), "vzor": ("Lístie", vzor, "Leaves"), "krajina": ("Krajina", lambda r: kopec(r, False), "Landscape")}
def png(svg, cesta, w=3840, h=2400):
    im = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); k = cairo.Context(im)
    r = Rsvg.Rectangle(); r.x = r.y = 0; r.width, r.height = w, h
    Rsvg.Handle.new_from_data(svg.encode()).render_document(k, r); im.write_to_png(str(cesta))
