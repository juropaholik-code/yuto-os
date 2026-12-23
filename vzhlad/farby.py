"""Farby YUTO OS na jednom mieste a témy, ktoré z nich vznikajú (GTK, Shell, terminál, Claude Code)."""
import json
import re

DEN = dict(paper="#FFFDF9", chrome="#F4EEE3", side="#EDE6D9", line="#E1D8C7", ink="#221B28", ink2="#645B6E", you="#440075", youT="#440075", youSoft="#E9DFF8", ai="#CB6540", aiT="#9A4424", aiSoft="#F9E3D7",
 both="#241033", ok="#4C6633", okSoft="#E4ECD5", och="#EDB54C", ochT="#7A4F07", ochSoft="#FBEBC9", bad="#A22E47", badSoft="#F8DEE2", dim="#D5C9B3", onyou="#FFFDF9", btn="#E6DCCB", btn2="#DACEB9", up="#FFFDF9", up2="#F4EEE3",
 pillbg="#FFFDF9", pill2="#7E4FB0", youH="#5A1590", scrim="rgba(36, 16, 51, 0.46)", tien="rgba(36, 16, 51, 0.30)", tien2="rgba(36, 16, 51, 0.12)", tien3="rgba(36, 16, 51, 0.18)")
NOC = dict(paper="#1F1926", chrome="#2B2433", side="#251E2C", line="#443A50", ink="#F3ECDF", ink2="#BBB0C6", you="#B795F2", youT="#CDB4F8", youSoft="#3D2C5A", ai="#EC9168", aiT="#F4AC8A", aiSoft="#4B2D24",
 both="#F3ECDF", ok="#A9C585", okSoft="#303B25", och="#EDB54C", ochT="#F2C776", ochSoft="#43351A", bad="#F0899B", badSoft="#4A222C", dim="#55495F", onyou="#241033", btn="#443A50", btn2="#534762", up="#2E2738", up2="#3B3347",
 pillbg="#3B3245", pill2="#8D6CC4", youH="#C7ABF6", scrim="rgba(12, 8, 16, 0.60)", tien="rgba(0, 0, 0, 0.50)", tien2="rgba(0, 0, 0, 0.32)", tien3="rgba(0, 0, 0, 0.36)")
SANS, MONO, SERIF = "Atkinson Hyperlegible Next", "Atkinson Hyperlegible Mono", "Playfair Display"
ZNACKA = "/* YUTO OS: tento súbor spravuje systém. Keď prvý riadok zmažeš, systém ho prestane prepisovať. */\n"

# ---------------------------------------------------------------- GTK
def _gtk(f, noc):
    a = f["you"]
    return {
     "accent_bg_color": a, "accent_fg_color": f["onyou"], "accent_color": f["youT"], "destructive_bg_color": "#A22E47", "destructive_fg_color": "#FFFDF9", "destructive_color": f["bad"],
     "success_bg_color": "#4C6633", "success_fg_color": "#FFFDF9", "success_color": f["ok"], "warning_bg_color": f["och"], "warning_fg_color": "#221B28", "warning_color": f["ochT"], "error_bg_color": "#A22E47", "error_fg_color": "#FFFDF9", "error_color": f["bad"],
     "window_bg_color": f["paper"], "window_fg_color": f["ink"], "view_bg_color": f["paper"], "view_fg_color": f["ink"], "headerbar_bg_color": f["chrome"], "headerbar_fg_color": f["ink"], "headerbar_border_color": f["ink"], "headerbar_backdrop_color": f["chrome"],
     "headerbar_shade_color": "rgba(36, 16, 51, 0.10)" if not noc else "rgba(0, 0, 0, 0.36)", "headerbar_darker_shade_color": "rgba(36, 16, 51, 0.16)" if not noc else "rgba(0, 0, 0, 0.6)",
     "sidebar_bg_color": f["side"], "sidebar_fg_color": f["ink"], "sidebar_backdrop_color": f["side"], "sidebar_border_color": "rgba(36, 16, 51, 0.07)" if not noc else "rgba(0, 0, 0, 0.36)", "sidebar_shade_color": "rgba(36, 16, 51, 0.08)" if not noc else "rgba(0, 0, 0, 0.25)",
     "secondary_sidebar_bg_color": f["chrome"], "secondary_sidebar_fg_color": f["ink"], "secondary_sidebar_backdrop_color": f["chrome"], "secondary_sidebar_border_color": "rgba(36, 16, 51, 0.07)" if not noc else "rgba(0, 0, 0, 0.36)", "secondary_sidebar_shade_color": "rgba(36, 16, 51, 0.08)" if not noc else "rgba(0, 0, 0, 0.25)",
     "card_bg_color": f["chrome"] if not noc else f["up"], "card_fg_color": f["ink"], "card_shade_color": "rgba(36, 16, 51, 0.08)" if not noc else "rgba(0, 0, 0, 0.36)", "dialog_bg_color": f["paper"] if not noc else f["up"], "dialog_fg_color": f["ink"],
     "popover_bg_color": f["paper"] if not noc else f["up"], "popover_fg_color": f["ink"], "popover_shade_color": "rgba(36, 16, 51, 0.08)" if not noc else "rgba(0, 0, 0, 0.25)", "thumbnail_bg_color": f["up"] if noc else f["paper"], "thumbnail_fg_color": f["ink"],
     "shade_color": "rgba(36, 16, 51, 0.08)" if not noc else "rgba(0, 0, 0, 0.25)", "scrollbar_outline_color": f["paper"] if not noc else "rgba(0, 0, 0, 0.5)",
    }
# pomenované farby, ktoré aplikácie používajú priamo (kalendáre, značky, grafy), od svetlej po tmavú; oranžová je medová, hlinená patrí Claudovi
RADY = {"blue": "#BFDCEC #8DBEDD #4D84AC #3B7099 #2F5F85", "green": "#D3E0B6 #BDD09A #8FAA66 #6D8B4B #4C6633", "yellow": "#FBEBC9 #F6D48F #EDB54C #DDA23A #C98B2B", "orange": "#F3CF9B #E9B368 #DB9440 #C07C2C #9A5F1E",
        "red": "#EBA9B4 #DB7F90 #C4405B #A22E47 #84233A", "purple": "#E1D3F8 #B795F2 #7E4FB0 #5A1590 #440075", "brown": "#E9DEC9 #CFBF9F #A9946F #857250 #5F5138"}
PISMENA = [("#4D84AC", "#F3F9FD"), ("#35658C", "#D2E6F1"), ("#4C6633", "#E4ECD5"), ("#6D8B4B", "#FAFCF4"), ("#EDB54C", "#3A2606"), ("#A87018", "#FFF6DF"), ("#CFBF9F", "#3B2F14"),
           ("#A6485F", "#FBE3E8"), ("#DB7F90", "#3A0F19"), ("#6A2FA8", "#EEDDFF"), ("#B795F2", "#241033"), ("#7A6F8E", "#FFFFFF"), ("#440075", "#E1D3F8"), ("#5D5470", "#F1ECF6")]
# dlaždice kategórií v Obchode: ktorá dvojica z písmen im patrí
KATEGORIE = {"create": 10, "work": 4, "play": 8, "socialize": 0, "learn": 2, "develop": 12}
def gtk4():
    def blok(f, noc):
        v = _gtk(f, noc); v |= {"yuto_oznam_bg": f["both"], "yuto_oznam_fg": f["onyou"]}; r = "".join(f"  --{k.replace('_', '-')}: {x};\n" for k, x in v.items())
        r += f"  --active-toggle-bg-color: {f['paper'] if not noc else f['btn2']};\n  --active-toggle-fg-color: {f['ink']};\n  --overview-bg-color: {f['chrome']};\n  --overview-fg-color: {f['ink']};\n"
        r += f"  --yuto-pas: {'#9A87B2' if noc else '#B69960'};\n"
        r += "  --yuto-neutral: rgb(216, 190, 248);\n  --yuto-tlacidlo: rgba(151, 121, 203, 0.16);\n" if noc else "  --yuto-neutral: rgb(122, 90, 30);\n  --yuto-tlacidlo: rgba(214, 168, 72, 0.16);\n"
        return "".join(f"@define-color {k} {x};\n" for k, x in v.items()) + ":root {\n  --window-radius: 20px;\n" + r + "}\n"
    pravidla = """
/* hlavička okna je z hrubšieho papiera než obsah */
toolbarview > .top-bar:not(.raised) { background-color: var(--headerbar-bg-color); }
.osd toolbarview > .top-bar, toolbarview.osd > .top-bar, toolbarview.extend-top > .top-bar { background-color: transparent; }
/* krátke oznámenia: atrament na papieri, v noci naopak */
toast { background-color: @yuto_oznam_bg; color: @yuto_oznam_fg; }
toast button:hover { background-color: color-mix(in srgb, currentColor 14%, transparent); }
/* pás s upozornením nad obsahom okna */
banner { --banner-color: var(--yuto-pas); }
/* krúžok s písmenom namiesto fotky; hlinená medzi nimi nie je, tá patrí Claudovi */
""" + "".join(f"avatar.color{i}:not(.image) {{ background-image: none; background-color: {p}; color: {t}; }}\n" for i, (p, t) in enumerate(PISMENA, 1)) + """/* Súbory: vybrané je tvoje, teda fialové; cesta je z papiera */
.nautilus-grid-view gridview > child:selected, .nautilus-list-view columnview > listview > row:selected { background-color: color-mix(in srgb, var(--accent-bg-color) 16%, transparent); }
.nautilus-pathbar, .nautilus-query-editor { box-shadow: inset 0 100px 0 0 color-mix(in srgb, var(--yuto-neutral) 20%, transparent); }
/* Obchod: kategórie z jednofarebného papiera */
""" + "".join(f".category-tile.category-{k} {{ background: {PISMENA[i][0]}; color: {PISMENA[i][1]}; padding: 20px 10px; }}\n" for k, i in KATEGORIE.items()) + """.category-tile:hover { background-image: image(rgba(255, 255, 255, 0.12)); }
.category-tile:active { background-image: image(rgba(0, 0, 0, 0.08)); }
"""
    rady = [(f"{k}-{i}", x) for k, r in RADY.items() for i, x in enumerate(r.split(), 1)]
    rady = "".join(f"@define-color {k.replace('-', '_')} {x};\n" for k, x in rady) + ":root { " + " ".join(f"--{k}: {x};" for k, x in rady) + " }\n"
    return ZNACKA + rady + blok(DEN, False) + "@media (prefers-color-scheme: dark) {\n" + re.sub(r"(?m)^", "  ", blok(NOC, True)).rstrip() + "\n}\n" + pravidla
_PLOCHY = {"entry", "spinbutton", "trough", "fill", "switch", "tab", "toggle", "treeview", "slider", "block", "modelbutton"}
_NEUTRAL = re.compile(r"color-mix\(in srgb, currentColor (\d+)%, transparent\)")
def _delit(s, cim=","):
    """rozdelí na čiarkach, ktoré nie sú v zátvorkách"""
    o, h, z = [], 0, ""
    for c in s:
        h += (c == "(") - (c == ")")
        if c == cim and not h: o.append(z); z = ""
        else: z += c
    return [" ".join(x.split()) for x in o + [z] if x.strip()]
def _pravidla(css):
    """pravidlá najvyššej úrovne; bloky @media a @keyframes vynechá"""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S); i = 0
    while (a := css.find("{", i)) >= 0:
        hlava = css[i:a].split(";")[-1].strip(); h, b = 1, a + 1
        while h and b < len(css): h += (css[b] == "{") - (css[b] == "}"); b += 1
        if not hlava.startswith("@"): yield hlava, css[a + 1:b - 1]
        i = b
def neutralne(css):
    """Neutrálne plochy libadwaity sú priehľadná farba textu, teda sivé; dostanú odtieň papiera. Výber aj poradie pravidiel sú z libadwaity.

    Tlačidlám sa odtieň kladie navrch: keď má aplikácia tlačidlo vlastnej farby, tá ostane."""
    o = []
    for hlava, telo in _pravidla(css):
        d = [x.partition(":")[2].strip() for x in telo.split(";") if x.partition(":")[0].strip() in ("background", "background-color")]
        if not d: continue
        m = _NEUTRAL.search(d[-1]); plochy, tlac = [], []
        for v in _delit(hlava):
            k = _delit(v.replace(">", " ").replace("+", " ").replace("~", " "), " ")[-1]; uzol = re.match(r"[a-z]*", k).group(0)
            if uzol == "button": tlac.append(v)
            elif uzol in _PLOCHY or uzol == "image" and "windowcontrols" in v or k.startswith(".keycap") or uzol in ("row", "child", "flowboxchild") and (".navigation-sidebar" in v or "popover.menu" in v): plochy.append(v)
        farba = _NEUTRAL.sub(lambda x: f"color-mix(in srgb, var(--yuto-neutral) {round(100 * (1 - (1 - int(x.group(1)) / 100) ** 2.1))}%, transparent)", d[-1])
        if plochy: o.append(f"{', '.join(plochy)} {{ background-color: {farba}; }}" if m or not d[-1].startswith(("image(", "linear-gradient(", "url(", "none")) else f"{', '.join(plochy)} {{ background: {d[-1]}; }}")
        if tlac: o.append(f"{', '.join(tlac)} {{ background-image: {'image(var(--yuto-tlacidlo))' if m else 'none'}; }}")
    return "\n/* neutrálne plochy: odtieň papiera namiesto sivej (odvodené zo štýlu libadwaita) */\n@media (prefers-contrast: no-preference) {\n" + "\n".join(o) + "\n}\n"
def gtk3_zaklad(css, kde=""):
    """Téma adw-gtk3 s papierovými plochami namiesto sivých; čiary, písmo a tiene ostanú."""
    y = lambda x: f"{1 - (1 - float(x)) ** 2.1:.2f}".rstrip("0")
    def plocha(m):
        t = re.sub(r"alpha\(currentColor, ?([\d.]+)\)", lambda x: f"alpha(@yuto_neutral,{y(x.group(1))})", m.group(0))
        return re.sub(r"mix\((?:currentColor|@window_fg_color), ?(@\w+), ?([\d.]+)\)", lambda x: f"mix(@yuto_neutral,{x.group(1)},{float(x.group(2)) ** 2.1:.2f})", t)
    def pravidlo(m): return m.group(0) if "separator" in m.group(1) else m.group(1) + "{" + re.sub(r"(?<![\w-])background(?:-color|-image)?\s*:[^;}]*", plocha, m.group(2)) + "}"
    css = re.sub(r"([^{}]*)\{([^{}]*)\}", pravidlo, css)
    return re.sub(r'url\("(?!file:|resource:|data:|/)([^"]*)"\)', lambda m: f'url("file://{kde}/{m.group(1)}")', css) if kde else css
def aplikacie(text):
    """štýly okien YUTO OS; farby sú premenné, deň a noc si prepína GTK samo"""
    b = lambda f: ":root {\n" + "".join(f"  --y-{k}: {v};\n" for k, v in f.items()) + "}\n"
    return b(DEN) + "@media (prefers-color-scheme: dark) {\n" + b(NOC) + "}\n" + text.replace("@sans@", SANS).replace("@mono@", MONO).replace("@serif@", SERIF)
def gtk3(noc):
    v = _gtk(NOC if noc else DEN, noc) | {"yuto_neutral": "#D8BEF8" if noc else "#7A5A1E"}
    return f'@import url("zaklad{"-noc" if noc else ""}.css");\n' + "".join(f"@define-color {k} {x};\n" for k, x in v.items()) + "\ndecoration { border-radius: 20px 20px 0 0; }\nwindow.csd > headerbar.titlebar, window headerbar:first-child, window headerbar:first-child:backdrop { border-top-left-radius: 20px; }\nwindow.csd > headerbar.titlebar, window headerbar:last-child, window headerbar:last-child:backdrop { border-top-right-radius: 20px; }\n" + "".join(f"{x} decoration, window{x} headerbar.titlebar, window{x} headerbar:first-child, window{x} headerbar:last-child {{ border-radius: 0; }}\n" for x in (".maximized", ".fullscreen", ".tiled", ".tiled-left", ".tiled-right", ".tiled-top", ".tiled-bottom")) + ".csd.popup decoration { border-radius: 9px; }\ntooltip.csd decoration { border-radius: 5px; }\nmessagedialog.csd decoration { border-radius: 20px; }\n"

# ---------------------------------------------------------------- GNOME Shell: neutrálne šedé sa premenia na papier, prízvuk na fialovú
_RAMPA = {
 False: [(0, "#120A1A"), (.133, "#221B28"), (.20, "#2B2433"), (.24, "#322A3C"), (.42, "#645B6E"), (.47, "#73697D"), (.70, "#B9AC97"), (.82, "#D5C9B3"), (.885, "#E6DCCB"), (.905, "#E1D8C7"), (.94, "#EDE6D9"), (.981, "#F4EEE3"), (1, "#FFFDF9")],
 True: [(0, "#000000"), (.133, "#1F1926"), (.18, "#2B2433"), (.212, "#2E2738"), (.222, "#322A3C"), (.28, "#3B3347"), (.42, "#645B6E"), (.60, "#A69BB1"), (.70, "#BBB0C6"), (.98, "#F3ECDF"), (1, "#F3ECDF")],
}
def _rgb(h): h = h.lstrip("#"); h = "".join(c * 2 for c in h) if len(h) == 3 else h; return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def _neutral(rgb, noc):
    l = sum(rgb) / 765; r = _RAMPA[noc]
    for (a, x), (b, y) in zip(r, r[1:]):
        if l <= b: t = (l - a) / (b - a); return tuple(round(p + (q - p) * t) for p, q in zip(_rgb(x), _rgb(y)))
    return _rgb(r[-1][1])
_INE = {"#e5a50a": ("#7A4F07", "#EDB54C"), "#cd9309": ("#7A4F07", "#EDB54C"), "#c01c28": ("#A22E47", "#A22E47"), "#ff7b63": ("#A22E47", "#F0899B"), "#e01b24": ("#A22E47", "#F0899B"), "#26a269": ("#4C6633", "#A9C585")}
def mapa(odkial, kam, more, pevnina):
    """dvojfarebnú mapu prekreslí do našich farieb; vyhladené pobrežie ostane vyhladené"""
    import cairo
    from collections import Counter
    im = cairo.ImageSurface.create_from_png(odkial); im.flush(); d = im.get_data(); cervena = bytes(d[2::4]); m = Counter(cervena).most_common(2); tmava, svetla = sorted(x for x, _ in m); a, b = _rgb(more), _rgb(pevnina)
    def odtien(x): t = min(1, max(0, (x - tmava) / (svetla - tmava))); r, g, u = (round(i + (j - i) * t) for i, j in zip(a, b)); return bytes((u, g, r, 255))
    farba = [odtien(x) for x in range(256)]; d[:] = b"".join(farba[x] for x in cervena); im.mark_dirty(); im.write_to_png(kam)
def _papier(m):
    """Sivé plochy prostredia sú cez deň priesvitný atrament; dostanú odtieň papiera, rovnako silný ako v aplikáciách."""
    sila = lambda x: 1 - (1 - x) ** 2.1; a = _neutral(_rgb("#222226"), False); h = re.sub(rf"rgba\({a[0]}, {a[1]}, {a[2]}, (0\.[0-2]\d*|0\.3)\)", lambda x: f"rgba(122, 90, 30, {sila(float(x.group(1))):.2g})", m.group(2))
    return m.group(1) + re.sub(r"st-mix\(#%02X%02X%02X, (#\w{6}), (\d+)%%\)" % a, r"st-mix(#7A5A1E, \1, \2%)", h)      # na papieri z toho vyjde presne farba tlačidiel
def shell(css, noc):
    f = NOC if noc else DEN
    css = css.replace("-st-accent-fg-color", f["onyou"]).replace("-st-accent-color", f["you"])
    def hx(m):
        h = m.group(0).lower()
        if h in _INE: return _INE[h][noc]
        r = _rgb(h[:7]) if len(h) in (4, 7, 9) else None
        if r is None or max(r) - min(r) > 14 or h.upper() in (f["you"], f["onyou"]): return m.group(0)
        return "#%02X%02X%02X" % _neutral(r, noc)
    def ra(m):
        c = [float(x) for x in m.group(2).split(",")]; r = tuple(int(x) for x in c[:3])
        if max(r) - min(r) > 14 or r == (0, 0, 0): return m.group(0)
        n = _neutral(r, noc); return f"rgba({n[0]}, {n[1]}, {n[2]}, {c[3] if len(c) > 3 else 1:g})"
    css = re.sub(r"#[0-9a-fA-F]{3,8}\b", hx, css)
    css = re.sub(r"(rgba?)\(([\d., ]+)\)", ra, css)
    return css if noc else re.sub(r"(background(?:-color)?:)([^;}]*)", _papier, css)

# ---------------------------------------------------------------- terminál a Claude Code
TERMINAL = {
 "den": {"bg": DEN["paper"], "fg": DEN["ink"], "kurzor": DEN["you"], "vyber": "#D9C7F5", "paleta": "#221B28 #A22E47 #4C6633 #7A4F07 #2F6690 #6A2FA8 #1F6F74 #D5C9B3 #645B6E #C4405B #5F7F3F #A36B0C #3F7FB0 #8A4FD0 #2A8A90 #F4EEE3".split()},
 "noc": {"bg": NOC["paper"], "fg": NOC["ink"], "kurzor": NOC["you"], "vyber": "#4D3A72", "paleta": "#2B2433 #F0899B #A9C585 #F2C776 #8DBEDD #B795F2 #8FD0CC #D9D0C4 #8C7F99 #F7A9B6 #C2D9A2 #F8DA9E #B0D5EC #CDB4F8 #B2E3DF #FFFBF3".split()},
}
def claude(noc):
    f = NOC if noc else DEN
    if noc: x = dict(claude=f["ai"], claudeShimmer="#F8BFA3", subtle="#55495F", suggestion=f["you"], permission=f["you"], permissionShimmer="#D9C7FA", remember=f["youT"], warning=f["ochT"], warningShimmer="#F8DA9E", merged=f["youT"], promptBorder="#6F5B8C", planMode="#8DBEDD", autoAccept=f["you"], bashBorder="#F0899B", ide="#8DBEDD", fastMode=f["ochT"], diffAdded="#2F3F22", diffRemoved="#4E232E", diffAddedDimmed="#28301F", diffRemovedDimmed="#3A2028", diffAddedWord="#4F6B35", diffRemovedWord="#81374A", userMessageBackground="#2E2440", userMessageBackgroundHover="#3D2C5A", bashMessageBackgroundColor=f["chrome"], memoryBackgroundColor="#3D2C5A", selectionBg="#4D3A72", composerSidebarBackground=f["side"])
    else: x = dict(claude=f["ai"], claudeShimmer="#E59A7B", subtle="#CFC3AE", suggestion=f["you"], permission=f["you"], permissionShimmer="#8A4FD0", remember="#6A2FA8", warning=f["ochT"], warningShimmer="#A36B0C", merged="#6A2FA8", promptBorder="#B9A7CC", planMode="#2F6690", autoAccept="#6A2FA8", bashBorder="#A6485F", ide="#2F6690", fastMode=f["ochT"], diffAdded="#DCE7C7", diffRemoved="#F6D5DA", diffAddedDimmed="#EAF0DD", diffRemovedDimmed="#FAE8EA", diffAddedWord="#B9D08F", diffRemovedWord="#EBA9B4", userMessageBackground="#F1EAFB", userMessageBackgroundHover="#E9DFF8", bashMessageBackgroundColor=f["chrome"], memoryBackgroundColor="#E9DFF8", selectionBg="#D9C7F5", composerSidebarBackground=f["chrome"])
    x |= dict(text=f["ink"], inverseText=f["paper"], inactive=f["ink2"], success=f["ok"], error=f["bad"], rate_limit_fill=f["you"], rate_limit_empty=f["line"], briefLabelYou=f["youT"], briefLabelClaude=f["aiT"])
    return json.dumps({"name": "Yuto", "base": "dark" if noc else "light", "overrides": x}, indent=2, ensure_ascii=False) + "\n"

def editor(noc):
    """farby kódu pre GtkSourceView (Textový editor a iné); slovenské meno má v stavba/preklad/gtksourceview-5.po"""
    f, t = (NOC, TERMINAL["noc"]) if noc else (DEN, TERMINAL["den"]); p = t["paleta"]
    st = {"text": (f["ink"], f["paper"], ""), "selection": (None, t["vyber"], ""), "cursor": (f["you"], None, ""), "current-line": (None, f["chrome"], ""), "line-numbers": (f["ink2"], f["paper"], ""), "current-line-number": (f["ink"], f["chrome"], "bold"),
     "bracket-match": (f["youT"], f["youSoft"], "bold"), "bracket-mismatch": (f["bad"], f["badSoft"], "bold"), "search-match": (f["ochT"], f["ochSoft"], ""), "right-margin": (f["ink2"], f["line"], ""), "draw-spaces": (f["dim"], None, ""), "background-pattern": (None, f["chrome"], ""), "snippet-focus": (None, f["youSoft"], ""),
     "def:comment": (f["ink2"], None, "italic"), "def:string": (f["ok"], None, ""), "def:special-char": (p[6], None, ""), "def:number": (p[4], None, ""), "def:boolean": (p[4], None, "bold"), "def:constant": (p[4], None, ""), "def:keyword": (f["youT"], None, "bold"), "def:statement": (f["youT"], None, "bold"),
     "def:type": (f["ochT"], None, ""), "def:function": (f["aiT"], None, ""), "def:builtin": (p[6], None, ""), "def:identifier": (f["ink"], None, ""), "def:preprocessor": (p[5], None, ""), "def:error": (f["bad"], None, "underline"), "def:warning": (f["ochT"], None, "underline"), "def:note": (f["ochT"], None, "bold"),
     "def:heading": (f["youT"], None, "bold"), "def:strong-emphasis": (None, None, "bold"), "def:emphasis": (None, None, "italic"), "def:link-text": (f["youT"], None, ""), "def:link-destination": (p[4], None, "underline"), "def:inline-code": (f["aiT"], f["chrome"], ""), "def:list-marker": (f["aiT"], None, "bold"),
     "def:inserted": (f["ok"], f["okSoft"], ""), "def:deleted": (f["bad"], f["badSoft"], ""), "diff:added-line": (f["ok"], f["okSoft"], ""), "diff:removed-line": (f["bad"], f["badSoft"], ""), "xml:tags": (f["youT"], None, ""), "xml:attribute-name": (f["aiT"], None, ""), "json:keyname": (f["youT"], None, ""), "css:keyword": (f["aiT"], None, "")}
    a = {"bold": ' bold="true"', "italic": ' italic="true"', "underline": ' underline="single"', "": ""}
    r = "".join(f'  <style name="{n}"' + (f' foreground="{x}"' if x else "") + (f' background="{y}"' if y else "") + a[z] + "/>\n" for n, (x, y, z) in st.items())
    ja, ten = ("yuto-noc", "yuto") if noc else ("yuto", "yuto-noc")
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<style-scheme id="{ja}" _name="Yuto{" night" if noc else ""}" version="1.0">\n  <author>YUTO OS</author>\n  <_description>Ink on paper</_description>\n  <metadata>\n    <property name="variant">{"dark" if noc else "light"}</property>\n    <property name="{"light" if noc else "dark"}-variant">{ten}</property>\n  </metadata>\n{r}</style-scheme>\n'

def sablona(text, noc):
    """@meno@ v predlohe nahradí farbou; veľkosť písma prepočíta na body, aby platilo aj nastavenie väčšieho písma"""
    f = NOC if noc else DEN
    text = re.sub(r"font-size: ([\d.]+)px", lambda m: f"font-size: {float(m.group(1)) * .75:g}pt", text)
    return re.sub(r"@([a-zA-Z0-9]+)@", lambda m: {"sans": SANS, "mono": MONO, "serif": SERIF, "rezim": "noc" if noc else "den", "koren": "@koren@"}.get(m.group(1)) or f[m.group(1)], text)
