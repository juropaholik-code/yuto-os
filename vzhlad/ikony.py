"""Farebné ikony YUTO OS: aplikácie, priečinky, súbory, zariadenia, upozornenia, logo."""
import math
import re
import tvary as t
from tvary import c, C, ci, clipped, folder, FG, ftype, kos, lf, p, re_, st, tile, LEAF_L, LEAF_R, LEAF_O

def obluk(x, y, r1, r2, od, do, f):
    """výsek prstenca, uhly v stupňoch od hora v smere hodín"""
    b = lambda r, a: (x + r * math.sin(math.radians(a)), y - r * math.cos(math.radians(a)))
    v = 1 if do - od > 180 else 0
    (ax, ay), (bx, by), (dx, dy), (ex, ey) = b(r2, od), b(r2, do), b(r1, do), b(r1, od)
    return p(f"M{ax:.2f} {ay:.2f}A{r2} {r2} 0 {v} 1 {bx:.2f} {by:.2f}L{dx:.2f} {dy:.2f}A{r1} {r1} 0 {v} 0 {ex:.2f} {ey:.2f}Z", f)
def znacka(x, y, s, a=C["lil"], b=C["clay"], o=C["paper"]):
    return f'<g transform="translate({x} {y}) scale({s})"><path d="{LEAF_L}" fill="{a}"/><path d="{LEAF_R}" fill="{b}"/><path d="{LEAF_O}" fill="{o}"/></g>'

# ---------------------------------------------------------------- aplikácie, ktoré na plátne neboli
def dalsie():
    I = {}
    I["miesto"] = ("Miesto na disku", tile(c.moss) + obluk(64, 62, 13, 23, 0, 150, c.paper) + obluk(64, 62, 13, 23, 156, 354, c.leaf)
        + obluk(64, 62, 26, 37, 0, 84, c.och) + obluk(64, 62, 26, 37, 88, 150, c.paper) + obluk(64, 62, 26, 37, 156, 268, c.leaf) + ci(64, 62, 9, c.paper))
    I["skener"] = ("Skener", tile(c.sky2) + p("M33 58L87 30Q92 27.6 94.4 32.2Q96.6 37 92 39.4L42 65Z", c.ink) + re_(30, 62, 68, 30, 8, c.paper)
        + re_(38, 69, 52, 8, 3, c.sky3) + re_(38, 69, 17, 8, 3, c.och) + ci(88, 85, 3, c.sky2))
    I["pripojenia"] = ("Vzdialené plochy", tile(c.pur2) + re_(29, 33, 46, 33, 7, c.lil) + re_(35, 39, 34, 21, 3, c.pur) + re_(53, 57, 47, 34, 7, c.paper)
        + re_(59, 63, 35, 22, 3, c.ink) + st("M69 79L83 69M74 68.5H83.5V78", c.och, 4.5))
    I["tlaciaren"] = ("Tlačiarne", tile(c.grey) + re_(43, 30, 42, 26, 5, c.sky3) + re_(30, 48, 68, 34, 9, c.paper) + re_(43, 66, 42, 30, 5, c.lil2) + re_(50, 74, 28, 5, 2.5, c.lil) + re_(50, 84, 18, 5, 2.5, c.lil) + ci(88, 58, 3.4, c.moss))
    I["grafika"] = ("Grafická karta", tile(c.moss2) + re_(28, 40, 72, 42, 8, c.ink) + re_(28, 34, 7, 60, 3, c.paper) + ci(68, 61, 16, c.leaf) + "".join(f'<path transform="rotate({a} 68 61)" d="M68 61C64 54 66 48 72 47C76 52 74 58 68 61Z" fill="{c.moss2}"/>' for a in range(0, 360, 60)) + ci(68, 61, 4, c.paper) + re_(44, 82, 34, 7, 2, c.och) + re_(90, 47, 5, 28, 2.5, c.moss))
    I["rodina"] = ("Rodičovská kontrola", tile(c.och) + ci(49, 48, 12, c.paper) + p("M28 90C28 73 36 64 49 64C62 64 70 73 70 90Q70 94 66 94H32Q28 94 28 90Z", c.paper) + ci(82, 62, 9, c.pur) + p("M66 94C66 81 72 74 82 74C92 74 98 81 98 91Q98 94 95 94Z", c.pur))
    I["siet"] = ("Sieť", tile(c.sky2) + st("M64 46V62M42 78V70Q42 62 50 62H78Q86 62 86 70V78", c.sky3, 6) + re_(50, 28, 28, 22, 6, c.paper) + re_(29, 74, 26, 21, 6, c.paper) + re_(73, 74, 26, 21, 6, c.paper) + ci(64, 39, 4, c.sky2) + ci(42, 84.5, 4, c.sky2) + ci(86, 84.5, 4, c.och))
    I["farby"] = ("Farby obrazovky", tile(c.paper, c.sand2) + "".join(f'<g transform="rotate({a} 64 86)">{re_(55, 30, 18, 58, 5, f)}</g>' for a, f in ((-50, c.pur), (-25, c.clay), (0, c.och), (25, c.moss), (50, c.sky2))) + ci(64, 85, 5, c.paper))
    I["zlava"] = ("Archívy", tile(c.sand, c.sand2) + re_(34, 32, 60, 60, 9, c.och) + re_(34, 32, 60, 18, 9, c.och2) + "".join(re_(x, y, 7, 7, 1.5, c.paper) for x, y in ((57, 32), (64, 39), (57, 46), (64, 53))) + re_(55, 63, 18, 21, 5, c.paper) + re_(60.5, 73, 7, 7, 2, c.och2))
    I["dalsie"] = ("Aplikácia", tile(c.paper, c.sand2) + re_(33, 36, 62, 52, 9, c.lil) + p("M33 45Q33 36 42 36H86Q95 36 95 45V50H33Z", c.pur) + ci(42, 43, 2.6, c.lil2) + ci(50, 43, 2.6, c.lil2) + re_(41, 58, 30, 6, 3, c.paper) + re_(41, 70, 20, 6, 3, c.paper))
    I["orca"] = ("Čítačka obrazovky", tile(c.sky) + p("M30 52Q30 48 34 48H46L62 35Q68 31 68 38V86Q68 93 62 89L46 76H34Q30 76 30 72Z", c.paper) + st("M78 50A17 17 0 0 1 78 74M87 40A30 30 0 0 1 87 84", c.ink, 6.5))
    I["pismo_vstup"] = ("Vstup textu", tile(c.grey2) + re_(28, 42, 72, 42, 9, c.paper) + "".join(re_(x, y, 7, 7, 2, c.grey) for y in (50, 60) for x in (36, 48, 60, 72, 84)) + re_(46, 71, 36, 6, 3, c.pur))
    I["zalohy"] = ("Zálohy", tile(c.moss) + re_(33, 40, 62, 48, 8, c.paper) + re_(29, 32, 70, 15, 6, c.leaf) + st("M64 56V74M55 67L64 76L73 67", c.moss2, 6.5))
    I["bluetooth"] = ("Bluetooth", tile(c.sky) + st("M47 46L80 77L64 92V32L80 47L47 78", c.paper, 8))
    I["ucty"] = ("Účty služieb", tile(c.pur2) + p("M43.5 92A18.5 18.5 0 0 1 41.4 55.3A24 24 0 0 1 86.7 60.4A16 16 0 0 1 87.2 92Z", c.paper) + ci(64, 61, 8.2, c.pur) + p("M49 85C49 76 55 71.6 64 71.6C73 71.6 79 76 79 85Q79 87.5 76.5 87.5H51.5Q49 87.5 49 85Z", c.pur))
    I["mriezka"] = ("Všetky aplikácie", tile(c.paper, c.sand2) + "".join(re_(35 + 21 * x, 33 + 21 * y, 15, 15, 5, (c.lil, c.pur, c.lil, c.pur, c.och, c.pur, c.lil, c.pur, c.lil)[3 * y + x]) for y in range(3) for x in range(3)))
    return I

APP = {**t.icons(), **dalsie()}

# štandardné mená, pod ktorými ikonu hľadajú aplikácie
MENA = {
 "zadanie": "os.yuto.Zadanie", "natahu": "os.yuto.NaTahu", "dennik": "os.yuto.Dennik", "navrat": "os.yuto.Navrat", "vitaj": "os.yuto.Vitaj gnome-initial-setup org.gnome.InitialSetup org.gnome.Tour",
 "instalacia": "os.yuto.Instalacia org.fedoraproject.AnacondaInstaller anaconda",
 "subory": "org.gnome.Nautilus org.gnome.Files system-file-manager nautilus", "terminal": "os.yuto.Terminal org.gnome.Ptyxis org.gnome.Terminal utilities-terminal org.gnome.Console xterm",
 "internet": "org.mozilla.firefox firefox web-browser applications-internet internet-web-browser org.gnome.Epiphany", "editor": "org.gnome.TextEditor accessories-text-editor org.gnome.gedit text-editor",
 "kalendar": "org.gnome.Calendar office-calendar appointment-soon appointment-missed", "posta": "org.gnome.Geary org.gnome.Evolution internet-mail emblem-mail mail-client", "kontakty": "org.gnome.Contacts system-users x-office-address-book",
 "dokumenty": "org.gnome.Papers org.gnome.Evince evince", "kalkulacka": "org.gnome.Calculator accessories-calculator", "hodiny": "org.gnome.clocks org.gnome.Evolution-alarm-notify preferences-system-time", "pocasie": "org.gnome.Weather weather-app",
 "mapy": "org.gnome.Maps", "fotky": "org.gnome.Loupe org.gnome.eog org.gnome.Shotwell multimedia-photo-manager", "hudba": "org.gnome.Decibels org.gnome.Music org.gnome.Rhythmbox3 multimedia-audio-player", "videa": "org.gnome.Showtime org.gnome.Totem multimedia-video-player applications-multimedia",
 "kamera": "org.gnome.Snapshot org.gnome.Cheese", "zaznamnik": "org.gnome.SoundRecorder", "snimka": "applets-screenshooter org.gnome.Screenshot", "znaky": "org.gnome.Characters accessories-character-map org.freedesktop.IBus.Panel.Emojier",
 "pisma": "org.gnome.font-viewer preferences-desktop-font", "hesla": "org.gnome.seahorse.Application dialog-password org.gnome.Secrets security-high security-medium security-low gcr-gnupg gcr-key gcr-key-pair gcr-password gcr-smart-card goa-account-fedora", "softver": "org.gnome.Software system-software-install system-software-update", "nastavenia": "org.gnome.Settings preferences-system gnome-control-center preferences-desktop applications-system org.gnome.tweaks",
 "monitor": "org.gnome.SystemMonitor utilities-system-monitor", "disky": "org.gnome.DiskUtility gnome-disks", "virtual": "virt-manager org.gnome.Boxes", "kontajnery": "podman-desktop com.github.marhkb.Pods distrobox",
 "rozsirenia": "org.gnome.Extensions org.gnome.Shell.Extensions org.gnome.BrowserConnector", "zaznamy": "org.gnome.Logs", "pomoc": "org.gnome.Yelp help-browser system-help",
 "miesto": "org.gnome.baobab", "skener": "org.gnome.SimpleScan simple-scan scanner-app", "pripojenia": "org.gnome.Connections preferences-desktop-remote-desktop", "tlaciaren": "system-config-printer org.gnome.Settings.Printers document-print-preview",
 "grafika": "nvidia-settings nvidia-current-settings", "rodina": "org.freedesktop.MalcontentControl", "siet": "nm-connection-editor preferences-system-network network-workgroup rygel org.gnome.Shell.CaptivePortal nm-device-wireless", "farby": "gnome-color-manager preferences-color application-vnd.iccprofile applications-graphics",
 "bluetooth": "bluetooth bluetooth-active", "ucty": "goa-panel preferences-desktop-online-accounts",
 "zlava": "org.gnome.FileRoller", "mriezka": "yuto-mriezka view-app-grid", "dalsie": "application-x-executable-app applications-other yuto-aplikacia", "orca": "orca", "pismo_vstup": "ibus ibus-setup ibus-anthy ibus-typing-booster preferences-desktop-keyboard org.gnome.Tecla", "zalohy": "org.gnome.World.PikaBackup org.gnome.DejaDup",
}

# ---------------------------------------------------------------- miesta
def miesta():
    M = {}
    f = lambda k, stav=None: folder(FG.get(k, ""), stav)
    M["folder"] = ("priecinok", folder(), "folder-open folder-visiting folder-drag-accept inode-directory folder-saved-search")
    for k, m in (("Dokumenty", "folder-documents"), ("Stiahnuté", "folder-download folder-downloads"), ("Hudba", "folder-music"), ("Obrázky", "folder-pictures"), ("Videá", "folder-videos"),
                 ("Verejné", "folder-publicshare"), ("Šablóny", "folder-templates"), ("Sieť", "folder-remote network-server network-workgroup"), ("Projekty", "folder-projects"),
                 ("Domov", "user-home"), ("Plocha", "user-desktop"), ("Zamknutý", "folder-locked"), ("Odkaz", "folder-link user-bookmarks")):
        a = m.split(); M[a[0]] = (k, f(k), " ".join(a[1:]))
    G = FG["Projekty"]
    vlastny = f'<g transform="translate(43 54) scale(.42)"><path d="{LEAF_L}" fill="{c.pur}"/><path d="{LEAF_R}" fill="{c.pur}" stroke="{c.lil}" stroke-width="7"/><path d="{LEAF_R}" fill="{c.pur}"/></g>'
    M["folder-yuto"] = ("projekt", folder(vlastny), "folder-yuto-projekt")
    for s in ("praca", "tah", "hotovo"): M[f"folder-yuto-{s}"] = (s, folder(vlastny, s), "")
    M["user-trash"] = ("kos", kos(False), ""); M["user-trash-full"] = ("kos plny", kos(True), "")
    return M

# ---------------------------------------------------------------- typy súborov
def list_(a, e, f, znak): return (p("M24 18Q24 8 34 8H76L104 36V112Q104 122 94 122H34Q24 122 24 112Z", e) + p("M24 16Q24 6 34 6H76L104 34V107Q104 117 94 117H34Q24 117 24 107Z", a) + p("M76 6L104 34H86Q76 34 76 24Z", f) + znak)
PAP = ("#F1E6D2", "#CDBB99", "#DCCBAA")
KOD = ("text-html text-css text-xml application-xml application-json application-javascript application-toml application-yaml application-sql application-vnd.dart application-x-ipynb+json text-julia text-rust text-tcl text-x-source "
       "text-x-" + " text-x-".join("ada basic c++hdr c++src chdr cmake cobol common-lisp crystal csharp csrc dockerfile dsrc eiffel elixir emacs-lisp erlang fortran go gradle groovy haskell java kotlin literate-haskell lua makefile matlab meson nim nix "
       "objc++src objcsrc ocaml opencl-src pascal patch python python3 qml sagemath sass scala scheme scons scss svhdr svsrc systemd-unit vb verilog vhdl".split()))
def typy():
    T = {k: (ftype(k), "") for k in ()}
    def g(meno, kresba, mena=""): T[meno] = (kresba, mena)
    g("text-x-generic", ftype("text"), "text-x-preview text-plain")
    g("text-x-script", ftype("kod"), KOD)
    g("image-x-generic", ftype("obrazok"), "image-loading"); g("application-pdf", ftype("pdf"), "x-office-document-pdf")
    g("x-office-spreadsheet", ftype("tabulka"), "x-office-spreadsheet-template"); g("audio-x-generic", ftype("zvuk")); g("video-x-generic", ftype("video")); g("package-x-generic", ftype("archiv"), "application-vnd.android.package-archive application-vnd.flatpak application-vnd.flatpak.ref application-vnd.flatpak.repo x-package-repository application-zip application-x-compressed-tar application-x-archive")
    g("x-office-document", list_("#D9CBF3", "#A78ED6", c.lil, re_(38, 46, 26, 9, 4, c.pur) + "".join(re_(38, y, w, 6.5, 3.2, c.pur2) for y, w in ((64, 52), (80, 52), (96, 32)))), "x-office-document-template")
    g("x-office-presentation", list_("#FBE6BE", "#D6B476", c.och, re_(36, 50, 56, 38, 6, c.rose2) + "".join(re_(x, 80 - h, 8, h, 2, c.paper) for x, h in ((46, 12), (60, 22), (74, 17))) + st("M54 104L64 90L74 104", c.rose2, 6)), "x-office-presentation-template")
    g("x-office-drawing", list_(c.lil2, "#BBA6DE", c.lil, ci(54, 66, 13, c.och) + re_(60, 74, 28, 28, 5, c.pur) + p("M40 102L56 78L70 102Z", c.rose2)))
    g("x-office-address-book", list_(c.sky3, "#9DBFD2", c.sky, ci(64, 62, 12, c.sky2) + p("M40 102C40 86 50 80 64 80C78 80 88 86 88 102Z", c.sky2)), "x-office-addressbook text-vcard")
    g("x-office-calendar", list_(c.paper, c.sand2, c.lil2, re_(36, 46, 56, 14, 4, c.pur) + "".join(ci(43 + 14 * i, 72 + 14 * j, 4.4, c.pur if (i, j) == (2, 1) else c.sand2) for j in range(3) for i in range(4))), "text-calendar")
    g("font-x-generic", list_(*PAP, p("M58.6 50H69.4L87 102H76L71.8 89H56.2L52 102H41ZM59 80H69L64 64.4Z", c.ink)))
    g("application-certificate", list_(c.leaf, "#93A872", c.moss, p("M50 78L44 106L64 96L84 106L78 78Z", c.moss2) + ci(64, 68, 19, c.paper) + ci(64, 68, 9, c.moss)))
    g("application-x-addon", list_(c.leaf, "#93A872", c.moss, '<g transform="translate(20 28) scale(.68)">' + p("M36 47Q36 42 41 42H54C50 34 55 27 62 27C69 27 74 34 70 42H83Q88 42 88 47V59C96 55 103 60 103 67C103 74 96 79 88 75V89Q88 94 83 94H41Q36 94 36 89V75C44 79 50 74 50 67C50 60 44 55 36 59Z", c.moss2) + "</g>"))
    zub = "".join(f'<rect x="59" y="44" width="10" height="16" rx="3" fill="{c.paper}" transform="rotate({a} 64 74)"/>' for a in range(0, 360, 45)) + ci(64, 74, 21, c.paper)
    g("application-x-executable", list_(c.grey, c.grey2, "#B5AEC2", zub + ci(64, 74, 8, c.grey)), "application-x-sharedlib application-x-firmware application-x-desktop")
    g("application-x-generic", list_(*PAP, re_(46, 58, 36, 36, 9, c.sand2)), "unknown application-octet-stream")
    g("inode-symlink", list_(*PAP, st("M48 92L80 60M56 58H82V84", c.pur, 9))); g("model", list_(c.sky3, "#9DBFD2", c.sky, p("M64 48L88 61V88L64 101L40 88V61Z", c.sky2) + p("M64 48L88 61L64 74L40 61Z", c.paper) + p("M64 74L88 61V88L64 101Z", c.sky)))
    g("application-x-cd-image", list_(c.lil2, "#BBA6DE", c.lil, ci(64, 76, 25, c.pur) + ci(64, 76, 9, c.lil2)), "application-x-raw-disk-image application-vnd.efi.iso application-vnd.efi.img application-x-qemu-disk application-x-vdi-disk application-x-vmdk-disk application-x-vhd-disk application-x-vhdx-disk")
    g("application-rss+xml", list_(c.och, "#C08A2C", "#F8D791", ci(47, 98, 6, c.paper) + st("M42 78A25 25 0 0 1 67 103M42 60A43 43 0 0 1 85 103", c.paper, 8)))
    return T

# ---------------------------------------------------------------- zariadenia a upozornenia (voľné tvary bez dlaždice)
def zariadenia():
    Z = {}
    def g(meno, kresba, mena=""): Z[meno] = (kresba, mena)
    disk = lambda f, x="": p("M20 74L30 34Q33 24 43 24H85Q95 24 98 34L108 74Z", c.sand) + re_(16, 68, 96, 40, 13, dark_(f)) + re_(16, 64, 96, 40, 13, f) + ci(94, 84, 5.5, c.och) + re_(30, 80, 34, 8, 4, dark_(f)) + x
    dark_ = t.dark
    g("drive-harddisk", disk(c.grey), "drive-harddisk-system drive-multidisk drive-harddisk-ieee1394"); g("drive-harddisk-solidstate", re_(18, 28, 92, 78, 14, dark_(c.pur2)) + re_(18, 24, 92, 78, 14, c.pur2) + re_(32, 38, 42, 34, 6, c.lil) + re_(32, 80, 24, 7, 3.5, c.lil) + ci(94, 84, 5.5, c.och))
    g("drive-harddisk-usb", disk(c.sky2)); g("drive-removable-media", re_(46, 10, 36, 34, 7, c.sand2) + re_(54, 18, 7, 11, 2, c.grey2) + re_(67, 18, 7, 11, 2, c.grey2) + re_(32, 42, 64, 78, 17, dark_(c.pur2)) + re_(32, 38, 64, 78, 17, c.pur2) + znacka(47, 60, .34, c.lil, c.lil, c.lil2), "drive-removable drive-removable-media-usb media-removable drive-harddisk-usb-old")
    g("drive-optical", re_(14, 46, 100, 40, 12, dark_(c.grey)) + re_(14, 42, 100, 40, 12, c.grey) + re_(24, 56, 80, 9, 4, c.ink) + ci(94, 74, 4, c.och)); g("media-optical", ci(64, 67, 50, "#BBA6DE") + ci(64, 63, 50, c.lil2) + obluk(64, 63, 16, 48, 20, 70, c.lil) + obluk(64, 63, 16, 48, 200, 250, c.lil) + ci(64, 63, 16, c.paper) + ci(64, 63, 7, c.pur2), "media-optical-cd media-optical-dvd media-optical-bd media-optical-cd-audio")
    g("media-flash", p("M30 24Q30 12 42 12H76L98 34V104Q98 116 86 116H42Q30 116 30 104Z", c.ink) + "".join(re_(x, 20, 7, 18, 3, c.och) for x in (42, 54, 66)) + re_(40, 60, 48, 44, 6, c.lil), "media-floppy media-zip")
    obr = lambda: re_(12, 22, 104, 70, 13, c.ink) + re_(20, 30, 88, 54, 6, c.pur2) + f'<clipPath id="ob"><rect x="20" y="30" width="88" height="54" rx="6"/></clipPath><g clip-path="url(#ob)">{ci(84, 54, 13, c.och)}{p("M14 76C36 60 60 62 78 72C92 78 104 74 116 68V92H14Z", c.lil)}</g>'
    g("video-display", obr() + re_(56, 92, 16, 14, 0, c.grey) + re_(38, 102, 52, 9, 4.5, c.grey2), "computer preferences-desktop-display tv video-single-display"); g("computer-laptop", obr() + re_(4, 94, 120, 13, 6, c.grey) + re_(48, 94, 32, 5, 2.5, c.grey2))
    tel = lambda w, x, m: re_(x, 10, w, 110, 14, dark_(c.ink)) + re_(x, 8, w, 110, 14, c.ink) + re_(x + 6, 16, w - 12, 88, 7, c.lil) + ci(x + w / 2, 111, 3, c.grey)
    g("phone", tel(58, 35, 0), "multimedia-player pda phone-apple-iphone"); g("ebook-reader", tel(82, 23, 0), "tablet"); g("printer", re_(36, 12, 56, 40, 8, c.sky3) + re_(12, 46, 104, 50, 16, dark_(c.grey)) + re_(12, 42, 104, 50, 16, c.grey) + re_(34, 70, 60, 46, 7, c.paper) + re_(44, 82, 40, 7, 3.5, c.sand2) + re_(44, 96, 26, 7, 3.5, c.sand2) + ci(101, 56, 4.5, c.leaf), "printer-network printer-error printer-warning printer-info printer-printing printer-paused")
    g("scanner", p("M16 62L98 24Q106 21 109 28Q112 36 104 40L28 74Z", c.ink) + re_(12, 68, 104, 40, 13, dark_(c.grey)) + re_(12, 64, 104, 40, 13, c.grey) + re_(24, 74, 74, 10, 4, c.sky3) + re_(24, 74, 24, 10, 4, c.och)); g("camera-photo", re_(12, 38, 104, 72, 17, dark_(c.grey2)) + re_(12, 34, 104, 72, 17, c.grey2) + re_(42, 22, 44, 24, 9, c.grey2) + ci(64, 70, 28, c.paper) + ci(64, 70, 21, c.ink) + ci(64, 70, 13, c.sky2) + ci(100, 48, 4.5, c.och), "camera-video")
    g("camera-web", re_(48, 88, 32, 22, 6, c.grey2) + re_(32, 104, 64, 11, 5.5, c.grey) + ci(64, 56, 42, c.ink) + ci(64, 56, 29, c.sky2) + ci(64, 56, 14, c.ink) + ci(74, 46, 6, c.paper)); g("input-keyboard", re_(6, 36, 116, 62, 14, dark_(c.grey)) + re_(6, 32, 116, 62, 14, c.sand) + "".join(re_(x, y, 11, 11, 3, c.paper) for y in (42, 57) for x in range(17, 103, 16)) + re_(36, 74, 56, 11, 4, c.pur2))
    g("input-mouse", re_(36, 14, 56, 104, 28, dark_(c.sand2)) + re_(36, 10, 56, 104, 28, c.sand) + re_(60, 24, 8, 22, 4, c.pur)); g("input-gaming", p("M34 34H94C114 34 124 62 122 90C121 106 110 110 102 104C94 98 92 86 82 86H46C36 86 34 98 26 104C18 110 7 106 6 90C4 62 14 34 34 34Z", c.ink) + st("M40 50V70M30 60H50", c.lil, 7) + ci(86, 66, 6, c.och) + ci(98, 54, 6, c.rose), "applications-games")
    g("input-tablet", re_(10, 30, 108, 72, 14, c.grey2) + re_(20, 38, 88, 56, 7, c.paper) + st("M44 80L88 26", c.pur, 10)); g("audio-headphones", st("M22 80V66A42 42 0 0 1 106 66V80", c.ink, 11) + re_(12, 68, 28, 46, 12, c.pur2) + re_(88, 68, 28, 46, 12, c.pur2)); g("audio-headset", st("M22 80V66A42 42 0 0 1 106 66V80", c.ink, 11) + st("M102 104Q100 116 74 116", c.ink, 6) + re_(12, 64, 28, 46, 12, c.pur2) + re_(88, 64, 28, 46, 12, c.pur2) + ci(70, 116, 7, c.och))
    g("audio-speakers", re_(30, 14, 68, 106, 16, dark_(c.ink)) + re_(30, 10, 68, 106, 16, c.ink) + ci(64, 76, 24, c.lil) + ci(64, 76, 10, c.pur) + ci(64, 32, 10, c.lil), "audio-card multimedia-volume-control"); g("microphone", re_(46, 10, 36, 66, 18, c.pur2) + st("M30 58V62A34 34 0 0 0 98 62V58M64 98V114M46 114H82", c.ink, 8), "audio-input-microphone")
    g("battery", re_(40, 10, 48, 14, 6, c.grey2) + re_(26, 20, 76, 98, 16, c.grey) + re_(35, 48, 58, 61, 9, c.moss)); g("network-wired", re_(48, 14, 32, 28, 7, c.sky2) + re_(12, 86, 34, 28, 7, c.sky2) + re_(82, 86, 34, 28, 7, c.sky2) + st("M64 44V66M29 84V74Q29 66 37 66H91Q99 66 99 74V84", c.grey2, 7), "network-wireless modem")
    # upozornenia
    kr = lambda f, x: ci(64, 68, 50, dark_(f)) + ci(64, 64, 50, f) + x
    g("dialog-information", kr(c.sky2, ci(64, 42, 7.5, c.paper) + st("M64 60V88", c.paper, 12))); g("dialog-question", kr(c.pur2, st("M49 50Q50 36 64 36Q79 36 79 50Q79 59 70 64Q64 68 64 75", c.paper, 11) + ci(64, 92, 7, c.paper)))
    g("dialog-error", kr("#A22E47", st("M46 46L82 82M82 46L46 82", c.paper, 12)), "process-stop"); g("dialog-warning", p("M50 22Q64 0 78 22L118 90Q126 114 104 116H24Q2 114 10 90Z", dark_(c.och)) + p("M50 18Q64 -4 78 18L118 86Q126 110 104 112H24Q2 110 10 86Z", c.och) + st("M64 42V70", c.ink, 11) + ci(64, 90, 7, c.ink)); g("dialog-password-big", ""); g("ready-to-go", kr(c.moss2, st("M44 65L58 79L86 49", c.paper, 12)))      # posledná strana prvého nastavenia
    del Z["dialog-password-big"]
    g("avatar-default", ci(64, 64, 56, c.lil) + f'<clipPath id="av"><circle cx="64" cy="64" r="56"/></clipPath><g clip-path="url(#av)">{ci(64, 52, 21, c.paper)}{p("M20 128C20 94 38 82 64 82C90 82 108 94 108 128Z", c.paper)}</g>', "user-info")
    g("image-missing", list_(*PAP, ci(80, 56, 7, c.sand2) + p("M36 100L56 70L70 88L78 78L92 100Z", c.sand2) + st("M40 44L90 106", "#A22E47", 6)))
    return Z

def svg(vnutro, s=128): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 128 128">{vnutro}</svg>\n'
def logo_svg(you, ai, both, s=128): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="-6 -6 112 112"><path d="{LEAF_L}" fill="{you}"/><path d="{LEAF_R}" fill="{ai}"/><path d="{LEAF_O}" fill="{both}" stroke="{both}" stroke-width=".7" stroke-linejoin="round"/></svg>\n'

if __name__ == "__main__":
    print(len(APP), "aplikácií,", len(miesta()), "miest,", len(typy()), "typov,", len(zariadenia()), "zariadení")
