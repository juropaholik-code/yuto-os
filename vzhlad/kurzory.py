"""Kurzory YUTO OS: kreslené vektorom, zapísané priamo do formátu Xcursor."""
import json
import math
import struct
import cairo
import gi
gi.require_version("Rsvg", "2.0")
from gi.repository import Rsvg
import tvary as t
from tvary import C, LEAF_L, LEAF_R, LEAF_O

VELKOSTI = (24, 32, 48, 64, 72, 96)
PAP, FIA, ZLE, INK, HL = C["paper"], C["pur"], "#A22E47", C["ink"], C["clay"]
def _tah(d, w, f): return f'<path d="{d}" fill="none" stroke="{f}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
def obrys(d, w=4, o=9): return _tah(d, o, PAP) + _tah(d, w, FIA)
def plocha(d): return f'<path d="{d}" fill="{FIA}" stroke="{PAP}" stroke-width="5" stroke-linejoin="round" paint-order="stroke"/>'
def otoc(u, k): return f'<g transform="rotate({u} 24 24)">{k}</g>'
SIPKA = "M9 7C8 6 7.6 7 7.7 8C8.6 20 13 30 20 38.6C21.2 40 22.8 39.6 23.2 38L25.4 29.6C25.8 28 27 26.8 28.6 26.4L37.2 24.4C38.8 24 39.4 22.4 38 21.2C29.6 14 20 9.6 9 7Z"
mala = f'<g transform="translate(-2.6 -2.4) scale(.86)">{plocha(SIPKA)}</g>'
def znacka(vnutro): return mala + f'<circle cx="35.4" cy="35.4" r="11" fill="{PAP}"/>' + vnutro
def listky(a, b, s=.3, x=9, y=8.4, sp=1):
    return f'<g transform="translate({x} {y}) scale({s})"><path d="{LEAF_L}" fill="{FIA}" opacity="{a:.2f}"/><path d="{LEAF_R}" fill="{HL}" opacity="{b:.2f}"/><path d="{LEAF_O}" fill="{INK}" opacity="{sp:.2f}"/></g>'
def striedanie(n, kresba):
    out = []
    for i in range(n):
        f = i / n * 2 * math.pi; a, b = .5 + .5 * math.cos(f), .5 - .5 * math.cos(f)
        out.append(kresba(.22 + .78 * a, .22 + .78 * b, .35 + .65 * (1 - abs(a - b))))
    return out
ruka = "M18 25V10.5a3.2 3.2 0 0 1 6.4 0V20a3 3 0 0 1 5.4 1.2a2.9 2.9 0 0 1 5 1.4a2.7 2.7 0 0 1 4.4 2.2V32C39.2 38.6 35 42.5 28.6 42.5C23.4 42.5 20.4 40 17.8 36L11.6 27.4C9.6 24.4 13.4 21.6 15.8 24.2Z"
dlan = "M14.6 26V14.2a2.7 2.7 0 0 1 5.4 0V11.2a2.8 2.8 0 0 1 5.6 0V13a2.7 2.7 0 0 1 5.4 0V17.4a2.6 2.6 0 0 1 5.2 0V31C36.2 38 32 42 26 42C20.6 42 17.8 39.4 15.4 35.6L9.4 27.4C7.4 24.4 11 21.8 13.2 24.2Z"
past = "M14.6 27V22.4a2.7 2.7 0 0 1 5.2-1a2.8 2.8 0 0 1 5.4-.4a2.7 2.7 0 0 1 5.4.6a2.6 2.6 0 0 1 5.2 1.4V31C35.8 38 31.8 41.6 26 41.6C20.6 41.6 17.8 39 15.6 35.6L13 31.4C12.2 29.4 13 27.6 14.6 27Z"
velk = "M9 24H39M15.5 16.5L8 24L15.5 31.5M32.5 16.5L40 24L32.5 31.5"
jedn = "M24 38V11M15.5 18.5L24 10L32.5 18.5M14 38.6H34"
posun = "M24 8V40M8 24H40M19 12.6L24 7.6L29 12.6M19 35.4L24 40.4L29 35.4M12.6 19L7.6 24L12.6 29M35.4 19L40.4 24L35.4 29"
stlpec = "M24 9V39M14.6 17.6L8 24L14.6 30.4M8.6 24H18M33.4 17.6L40 24L33.4 30.4M39.4 24H30"
text = "M17 8C21 8 24 9.6 24 13V35C24 38.4 21 40 17 40M31 8C27 8 24 9.6 24 13M31 40C27 40 24 38.4 24 35M20 24H28"
lupa = lambda z: f'<circle cx="20" cy="20" r="11.6" fill="{PAP}" fill-opacity=".85"/>' + obrys("M20 8.4A11.6 11.6 0 1 0 20 31.6A11.6 11.6 0 1 0 20 8.4ZM28.6 28.6L39 39", 4.2, 9.4) + _tah(z, 3.6, FIA)
zakazK = f'<circle cx="24" cy="24" r="17" fill="{PAP}"/><circle cx="24" cy="24" r="13" fill="none" stroke="{ZLE}" stroke-width="4.6"/><path d="M15 15L33 33" stroke="{ZLE}" stroke-width="4.6"/>'

K = {   # názov súboru: (snímky, hrot x, hrot y, milisekundy, ďalšie mená)
 "default": ([plocha(SIPKA)], 8.4, 7, 0, "left_ptr arrow top_left_arrow left-arrow"),
 "pointer": ([plocha(ruka)], 21, 8.4, 0, "hand hand1 hand2 pointing_hand e29285e634086352946a0e7090d73106 9d800788f1b08800ae810202380a0822"),
 "text": ([obrys(text, 3.6, 9)], 24, 24, 0, "xterm ibeam"), "vertical-text": ([otoc(90, obrys(text, 3.6, 9))], 24, 24, 0, ""),
 "wait": (striedanie(20, lambda a, b, s: f'<circle cx="24" cy="24" r="20" fill="{PAP}"/>' + listky(a, b, sp=s)), 24, 24, 70, "watch"),
 "progress": (striedanie(20, lambda a, b, s: znacka(listky(a, b, .165, 27.2, 26.8, s))), 5, 3.8, 70, "left_ptr_watch half-busy 00000000000000020006000e7e9ffc3f 08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599"),
 "help": ([znacka(_tah("M31.6 32.4Q31.8 29.4 35.4 29.4Q39 29.4 39 32.4Q39 34.4 36.8 35.4Q35.4 36.2 35.4 37.6", 3, FIA) + f'<circle cx="35.4" cy="41.6" r="1.9" fill="{FIA}"/>')], 5, 3.8, 0, "question_arrow whats_this left_ptr_help d9ce0ab605698f320427677b458ad60b 5c6cd98b3f3ebcb1f9c7f1c204630408"),
 "context-menu": ([znacka(_tah("M30.6 31.2H40.2M30.6 35.4H40.2M30.6 39.6H37", 2.8, FIA))], 5, 3.8, 0, ""),
 "copy": ([znacka(_tah("M35.4 30.2V40.6M30.2 35.4H40.6", 3.4, FIA))], 5, 3.8, 0, "dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8"),
 "alias": ([znacka(_tah("M31.4 39.4L39 31.8M33 31.2H39.6V37.8", 3.2, FIA))], 5, 3.8, 0, "link dnd-link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8"),
 "no-drop": ([znacka(f'<circle cx="35.4" cy="35.4" r="7" fill="none" stroke="{ZLE}" stroke-width="3"/>' + _tah("M30.6 30.6L40.2 40.2", 3, ZLE))], 5, 3.8, 0, "dnd-no-drop dnd-none 03b6e0fcb3499374a867c041f52298f0"),
 "not-allowed": ([zakazK], 24, 24, 0, "crossed_circle forbidden circle"), "move": ([obrys(posun, 3.8, 9)], 24, 24, 0, "dnd-move 4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff"),
 "all-scroll": ([obrys(posun, 3.8, 9)], 24, 24, 0, "fleur size_all all-resize"), "grab": ([plocha(dlan)], 24, 24, 0, "openhand 5aca4d189052212118709018842178c0"), "grabbing": ([plocha(past)], 24, 28, 0, "closedhand 208530c400c041818281048008011002"),
 "crosshair": ([obrys("M24 7V18M24 30V41M7 24H18M30 24H41", 3.4, 8.5)], 24, 24, 0, "cross tcross diamond_cross cross_reverse"), "cell": ([obrys("M24 11V37M11 24H37", 5.4, 11)], 24, 24, 0, "plus"),
 "zoom-in": ([lupa("M20 15V25M15 20H25")], 20, 20, 0, ""), "zoom-out": ([lupa("M15 20H25")], 20, 20, 0, ""),
 "ew-resize": ([obrys(velk, 4.2, 9.5)], 24, 24, 0, "sb_h_double_arrow h_double_arrow size_hor 028006030e0e7ebffc7f7070c0600140 14fef782d02440884392942c11205230"), "ns-resize": ([otoc(90, obrys(velk, 4.2, 9.5))], 24, 24, 0, "sb_v_double_arrow v_double_arrow double_arrow size_ver 00008160000006810000408080010102 2870a09082c103050810ffdffffe0204"),
 "nwse-resize": ([otoc(45, obrys(velk, 4.2, 9.5))], 24, 24, 0, "bd_double_arrow size_fdiag c7088f0f3e6c8088236ef8e1e3e70000"), "nesw-resize": ([otoc(-45, obrys(velk, 4.2, 9.5))], 24, 24, 0, "fd_double_arrow size_bdiag fcf1c3c7cd4491d801f1e1c78f100000"),
 "col-resize": ([obrys(stlpec, 3.8, 9)], 24, 24, 0, "split_h"), "row-resize": ([otoc(90, obrys(stlpec, 3.8, 9))], 24, 24, 0, "split_v"),
}
for meno, uhol, dalsie in (("n-resize", 0, "top_side"), ("ne-resize", 45, "top_right_corner"), ("e-resize", 90, "right_side"), ("se-resize", 135, "bottom_right_corner"), ("s-resize", 180, "bottom_side"), ("sw-resize", 225, "bottom_left_corner"), ("w-resize", 270, "left_side"), ("nw-resize", 315, "top_left_corner")):
    K[meno] = ([otoc(uhol, obrys(jedn, 4.2, 9.5))], 24, 24, 0, dalsie)
K["pencil"] = ([f'<g transform="translate(24 24) scale(1.5) translate(-10 -10)">' + plocha("M12.6 3.3Q14.1 1.8 15.6 3.3L16.7 4.4Q18.2 5.9 16.7 7.4L7.6 16.5Q7.1 17 6.3 17.2L3.4 17.8Q2 18 2.2 16.6L2.8 13.7Q3 12.9 3.5 12.4Z").replace('width="5"', 'width="3.4"') + "</g>"], 11, 36, 0, "draft_large")
K["sb_up_arrow"] = ([otoc(0, obrys("M24 38V10M15.5 18.5L24 10L32.5 18.5", 4.2, 9.5))], 24, 10, 0, "up-arrow center_ptr")

def obraz(vnutro, s):
    im = cairo.ImageSurface(cairo.FORMAT_ARGB32, s, s); k = cairo.Context(im)
    h = Rsvg.Handle.new_from_data(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">{vnutro}</svg>'.encode())
    r = Rsvg.Rectangle(); r.x = r.y = 0; r.width = r.height = s
    h.render_document(k, r); im.flush(); return bytes(im.get_data())

def xcursor(snimky, hx, hy, ms):
    obr = [(s, obraz(k, s)) for s in VELKOSTI for k in snimky]
    pos, toc, telo = 16 + 12 * len(obr), b"", b""
    for s, px in obr:
        toc += struct.pack("<III", 0xFFFD0002, s, pos + len(telo))
        telo += struct.pack("<IIIIIIIII", 36, 0xFFFD0002, s, 1, s, s, round(hx / 48 * s), round(hy / 48 * s), ms) + px
    return b"Xcur" + struct.pack("<III", 16, 0x10000, len(obr)) + toc + telo

def vektorove(kam):
    """to isté pre GNOME Shell 51: kurzor je priečinok s metadata.json a kresbou SVG"""
    for meno, (sn, hx, hy, ms, mena) in K.items():
        d = kam / meno; d.mkdir(parents=True, exist_ok=True); opis = []
        for i, k in enumerate(sn):
            f = f"{meno}.svg" if len(sn) == 1 else f"{meno}-{i + 1:02}.svg"
            (d / f).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="24" height="24">{k}</svg>\n')
            opis.append({"filename": f, "hotspot_x": hx / 2, "hotspot_y": hy / 2, "nominal_size": 24.0} | ({"delay": ms} if ms else {}))
        (d / "metadata.json").write_text(json.dumps(opis, indent=1) + "\n")
        for m in mena.split():
            c = kam / m; c.unlink(missing_ok=True); c.symlink_to(meno)

def zapis(kam):
    kam.mkdir(parents=True, exist_ok=True); vektorove(kam.parent / "cursors_scalable")
    for meno, (sn, hx, hy, ms, mena) in K.items():
        (kam / meno).write_bytes(xcursor(sn, hx, hy, ms))
        for m in mena.split():
            c = kam / m; c.unlink(missing_ok=True); c.symlink_to(meno)
    return len(K)
