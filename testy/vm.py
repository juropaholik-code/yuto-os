#!/usr/bin/python3 -I
"""Virtuálka na skúšanie YUTO OS: bez okna, fotí sa a ovláda sa zvonku. Ďalšia naraz: VM=meno vm.py …

  vm.py start [DISK.qcow2] [--iso SÚBOR] [--prazdny GiB] [--bez-siete]     zapne ju (disk sa nemení, zmeny idú do vrstvy vystup/vm)
  vm.py foto SÚBOR.png | klik X Y [1|2|3] | tahaj X1 Y1 X2 Y2 | mys X Y | klaves ctrl+alt+t … | pis TEXT | koliesko N
  (ZVUK=1 pred start: čo virtuálka hrá, nahráva sa do zvuk.wav pri jej disku)
  (OBRAZOVKY=2 pred start: vm.py druha 1280x1024 pripojí druhý monitor, 0x0 ho odpojí, foto2 SÚBOR.png ho odfotí; prva 1366x768 zmení veľkosť prvého)
  (DISKY=a.raw:b.raw pred start: ďalšie disky v počítači, v poradí pred tým hlavným; a.raw=MENO je disk SATA, ktorý sa tak volá)
  (AKO_DOSKA=1 pred start: hlavný disk je NVMe a čo sa spustí, určuje firmvér podľa svojich záznamov, ako v skutočnom počítači; iná hodnota než 1 je meno toho disku)
  (AKO_USB=1 pred start: obraz z --iso je USB kľúč, nie DVD)
  (NAVYSE='-device …' pred start: ďalšie prepínače pre QEMU)
  vm.py nahraj                 prenesie súbory z projektu do bežiacej virtuálky (do vypnutia), téma ide z posledného obrazu
  vm.py naozaj                 skutočný Claude Code sa odteraz rozpráva s vymysleným serverom vo virtuálke (po novom prihlásení)
  vm.py ty PRÍKAZ              spustí príkaz pod účtom yuto v jeho relácii (REC=en_US.UTF-8: po anglicky)
  vm.py ssh [príkaz…] | cakaj ssh|TEXT_V_ZÁZNAME | vypni | zabi | stav
"""
import json, os, shlex, signal, socket, subprocess, sys, time
from pathlib import Path
M = os.environ.get("VM", ""); K = Path(__file__).resolve().parent.parent / ("vystup/vm" + (f"-{M}" if M else "")); QMP, KONZOLA, PID = K / "qmp", K / "konzola.log", K / "pid"
OBRAZOVKY = int(os.environ.get("OBRAZOVKY", 1)); CID = 4550 + sum(map(ord, M)); S, V = map(int, os.environ.get("VELKOST", "1440x900").split("x"))

class Qmp:
    def __init__(self):
        self.s = socket.socket(socket.AF_UNIX); os.chdir(K); self.s.connect("qmp"); self.f = self.s.makefile("rw"); json.loads(self.f.readline()); self("qmp_capabilities")
    def __call__(self, meno, **a):
        self.f.write(json.dumps({"execute": meno, "arguments": a}) + "\n"); self.f.flush()
        while True:
            r = json.loads(self.f.readline())
            if "error" in r: raise SystemExit(f"{meno}: {r['error']['desc']}")
            if "return" in r: return r["return"]
    def udalosti(self, *e): self("input-send-event", events=list(e))

def obraz(ktora="vnc", velkost=None):
    """aktuálna obrazovka cez VNC v súkromnom sockete (fotenie priamo v QEMU nevie čítať obraz z grafickej karty)"""
    import struct
    from PIL import Image
    os.chdir(K); s = socket.socket(socket.AF_UNIX); s.connect(ktora); s.settimeout(8)
    def cit(n):
        b = bytearray()
        while len(b) < n:
            x = s.recv(min(1 << 20, n - len(b)))
            if not x: raise SystemExit("VNC sa zavrelo")
            b += x
        return bytes(b)
    cit(12); s.sendall(b"RFB 003.008\n"); cit(cit(1)[0]); s.sendall(b"\x01"); cit(4); s.sendall(b"\x01"); w, h = struct.unpack(">HH", cit(4)); cit(16); cit(struct.unpack(">I", cit(4))[0])
    if velkost: s.sendall(struct.pack(">BxHi", 2, 1, -308) + struct.pack(">BxHHBxIHHHHI", 251, *velkost, 1, 0, 0, 0, *velkost, 0)); time.sleep(1); return
    s.sendall(struct.pack(">BxxxBBBBHHHBBBxxx", 0, 32, 24, 0, 1, 255, 255, 255, 16, 8, 0) + struct.pack(">BxHii", 2, 2, 0, -223)); im = Image.new("RGB", (w, h))
    for kolo in range(2):      # prvý obraz môže byť ešte starý, berie sa druhý
        s.sendall(struct.pack(">BBHHHH", 3, 0, 0, 0, w, h)); hotovo = False
        while not hotovo:
            t = cit(1)[0]
            if t == 2: continue
            if t == 3: cit(3); cit(struct.unpack(">I", cit(4))[0]); continue
            for _ in range(struct.unpack(">xH", cit(3))[0]):
                x, y, a, b, e = struct.unpack(">HHHHi", cit(12))
                if e == -223: w, h = a, b; im = Image.new("RGB", (w, h)); s.sendall(struct.pack(">BBHHHH", 3, 0, 0, 0, w, h)); continue
                im.paste(Image.frombytes("RGB", (a, b), cit(a * b * 4), "raw", "BGRX"), (x, y)); hotovo = True
        time.sleep(.12)
    return im

def os_(x, z): return {"type": "abs", "data": {"axis": x, "value": int(z)}}
def tlac(b, dole): return {"type": "btn", "data": {"button": b, "down": dole}}
def kl(q, dole): return {"type": "key", "data": {"key": {"type": "qcode", "data": q}, "down": dole}}
def mys(q, x, y): q.udalosti(os_("x", x * 32767 / S), os_("y", y * 32767 / V))
def klik(q, x, y, b=1, n=1):
    b = {1: "left", 2: "middle", 3: "right"}[int(b)]; mys(q, x, y); time.sleep(.12)
    for _ in range(n): q.udalosti(tlac(b, True)); time.sleep(.05); q.udalosti(tlac(b, False)); time.sleep(.06)

def tahaj(q, x1, y1, x2, y2, krokov=24):
    mys(q, x1, y1); time.sleep(.15); q.udalosti(tlac("left", True)); time.sleep(.2)
    for i in range(1, krokov + 1): mys(q, x1 + (x2 - x1) * i / krokov, y1 + (y2 - y1) * i / krokov); time.sleep(.03)
    time.sleep(.4); q.udalosti(tlac("left", False))

MENA = {"super": "meta_l", "ctrl": "ctrl", "alt": "alt", "shift": "shift", "altgr": "alt_r", "enter": "ret", "esc": "esc", "medzernik": "spc", "tab": "tab", "del": "delete", "back": "backspace"}
# slovenská QWERTZ klávesnica: znak → (kláves, prefarbovač)
SK = {" ": ("spc", ""), "-": ("slash", ""), ".": ("dot", ""), ",": ("comma", ""), "/": ("bracket_left", "shift"), "_": ("slash", "shift"), ":": ("dot", "shift"), "?": ("comma", "shift"), "=": ("minus", ""), "(": ("bracket_right", "shift"), "\"": ("semicolon", "shift"), "!": ("apostrophe", "shift"), "@": ("v", "altgr"), "\n": ("ret", ""), "\t": ("tab", ""),
      "+": ("1", ""), "ľ": ("2", ""), "š": ("3", ""), "č": ("4", ""), "ť": ("5", ""), "ž": ("6", ""), "ý": ("7", ""), "á": ("8", ""), "í": ("9", ""), "é": ("0", ""), "ú": ("bracket_left", ""), "ä": ("bracket_right", ""), "ň": ("backslash", ""), "ô": ("semicolon", ""), "§": ("apostrophe", "")}
SK |= {str(i): (str(i), "shift") for i in range(10)} | {c: ({"y": "z", "z": "y"}.get(c, c), "") for c in "abcdefghijklmnopqrstuvwxyz"}; SK |= {c.upper(): (SK[c][0], "shift") for c in "abcdefghijklmnopqrstuvwxyz"}
US = {" ": ("spc", ""), "-": ("minus", ""), ".": ("dot", ""), "/": ("slash", ""), "=": ("equal", ""), "\n": ("ret", "")} | {c: (c, "") for c in "abcdefghijklmnopqrstuvwxyz0123456789"} | {c.upper(): (c, "shift") for c in "abcdefghijklmnopqrstuvwxyz"}
def stlac(q, *kl_):
    for k in kl_: q.udalosti(kl(k, True)); time.sleep(.025)
    for k in reversed(kl_): q.udalosti(kl(k, False)); time.sleep(.015)
def pis(q, t, mapa=SK):
    for c in t:
        if c not in mapa: raise SystemExit(f"neviem napísať {c!r}")
        k, m = mapa[c]; stlac(q, *([MENA[m]] if m else []), k); time.sleep(.02)

def ssh(prikaz, **k):
    a = ["ssh", "-F", "none", "-i", str(K / "kluc"), "-o", "ProxyCommand=/usr/lib/systemd/systemd-ssh-proxy vsock/%d 22" % CID, "-o", "ProxyUseFdpass=yes", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "-o", "ConnectTimeout=5", "root@vm"]
    return subprocess.run(a + ([prikaz] if isinstance(prikaz, str) else [shlex.join(prikaz)] if prikaz else []), **k)

def bezi():
    try: p = int(PID.read_text()); return p if b"yuto-vm" in Path(f"/proc/{p}/cmdline").read_bytes() else 0
    except (OSError, ValueError): return 0
def disk_navyse(i, meno): return ("-device", f"ich9-ahci,id=sata{i}", "-device", f"ide-hd,drive=c{i},bus=sata{i}.0,rotation_rate=1,model={meno}") if meno else ("-device", f"virtio-blk-pci,drive=c{i}")
def start(a):
    if bezi(): raise SystemExit("už beží")
    iso = prazdny = disk = None; siet = True; i = 0; doska = os.environ.get("AKO_DOSKA")
    while i < len(a):
        if a[i] == "--iso": iso = Path(a[i + 1]).resolve(); i += 2
        elif a[i] == "--prazdny": prazdny = int(a[i + 1]); i += 2
        elif a[i] == "--bez-siete": siet = False; i += 1
        else: disk = Path(a[i]).resolve(); i += 1
    K.mkdir(parents=True, exist_ok=True); D = K / "disk.qcow2"; KONZOLA.unlink(missing_ok=True); [(K / x).unlink(missing_ok=True) for x in ("qmp", "vnc", "vnc2")]
    if disk: D.unlink(missing_ok=True); subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", "-F", "qcow2", "-b", str(disk), str(D)], check=True); (K / "vars.qcow2").unlink(missing_ok=True)
    if prazdny: D.unlink(missing_ok=True); subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", str(D), f"{prazdny}G"], check=True); (K / "vars.qcow2").unlink(missing_ok=True)
    if not D.exists(): raise SystemExit("chýba disk")
    if not (K / "vars.qcow2").exists(): subprocess.run(["cp", "/usr/share/edk2/ovmf/OVMF_VARS_4M.qcow2", str(K / "vars.qcow2")], check=True)
    if not (K / "kluc").exists(): subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "yuto-vm", "-f", str(K / "kluc")], check=True)
    import base64; kluc = base64.b64encode((K / "kluc.pub").read_bytes()).decode()
    q = ["qemu-system-x86_64", "-name", "yuto-vm", "-machine", "q35,smm=on", "-accel", "kvm", "-cpu", "host", "-smp", "6", "-m", "10G", "-nodefaults", "-no-user-config",
         "-drive", "if=pflash,format=qcow2,unit=0,readonly=on,file=/usr/share/edk2/ovmf/OVMF_CODE_4M.qcow2", "-drive", f"if=pflash,format=qcow2,unit=1,file={K}/vars.qcow2",
         *(x for i, (f, _, m) in enumerate(d.partition("=") for d in filter(None, os.environ.get("DISKY", "").split(":"))) for x in ("-drive", f"if=none,id=c{i},format=raw,file={f}", *disk_navyse(i, m))),
         "-drive", f"if=none,id=d,format=qcow2,discard=unmap,cache=unsafe,file={D}", "-device", "nvme,drive=d,serial=yuto" + (f",model={doska}" if doska != "1" else "") if doska else "virtio-blk-pci,drive=d,bootindex=1",
         "-device", f"virtio-vga-gl,id=karta,max_outputs={OBRAZOVKY},xres={S},yres={V}", "-display", "egl-headless,rendernode=/dev/dri/renderD128", "-device", "qemu-xhci", "-device", "usb-kbd", "-device", "usb-tablet", "-device", "virtio-rng-pci",
         "-device", f"vhost-vsock-pci,guest-cid={CID}", "-smbios", f"type=11,value=io.systemd.credential.binary:ssh.authorized_keys.root={kluc}", "-audiodev", f"wav,id=z,path={K}/zvuk.wav" if os.environ.get("ZVUK") else "none,id=z", "-device", "ich9-intel-hda", "-device", "hda-duplex,audiodev=z",
         "-vnc", "unix:vnc", "-qmp", "unix:qmp,server=on,wait=off", "-chardev", f"file,id=k,path={KONZOLA}", "-serial", "chardev:k"]
    if OBRAZOVKY > 1: q += ["-vnc", "unix:vnc2,display=karta,head=1"]
    if siet: q += ["-netdev", "user,id=n", "-device", "virtio-net-pci,netdev=n"]
    q += shlex.split(os.environ.get("NAVYSE", ""))
    if iso and os.environ.get("AKO_USB"): q += ["-drive", f"if=none,id=kluc,format=raw,readonly=on,file={iso}", "-device", "usb-storage,drive=kluc,removable=on" + ("" if doska else ",bootindex=0")]
    elif iso: q += ["-drive", f"if=none,id=cd,format=raw,readonly=on,media=cdrom,file={iso}", "-device", "ich9-ahci,id=ahci", "-device", "ide-cd,drive=cd,bus=ahci.0" + ("" if doska else ",bootindex=0")]
    p = subprocess.Popen(q, cwd=K, stdin=subprocess.DEVNULL, stdout=open(K / "qemu.log", "w"), stderr=subprocess.STDOUT, start_new_session=True); PID.write_text(str(p.pid)); time.sleep(1)
    if p.poll() is not None: raise SystemExit((K / "qemu.log").read_text())
    print("beží, pid", p.pid)

def main(a):
    p, a = (a[0], a[1:]) if a else ("", [])
    if p == "start": return start(a)
    if p == "stav": print("beží" if bezi() else "nebeží"); return
    if p == "nahraj":
        Y = K.parent.parent; T = "usr/share/gnome-shell/gnome-shell-theme.gresource usr/share/yuto/gtk usr/share/themes/Yuto usr/share/themes/Yuto-noc"
        ssh("mount | grep -q ' on /usr type overlay' || bootc usroverlay", stdout=subprocess.DEVNULL)
        davka = f"tar -C {shlex.quote(str(Y / 'vzhlad/hotove'))} -cf - .; tar -C {shlex.quote(str(Y / 'system'))} -cf - .; tar -C {shlex.quote(str(Y))} --transform 's|^|usr/share/yuto/zdroj/|' -cf - Containerfile stavba"
        ssh("tar -C / --no-same-owner --no-overwrite-dir -ixf - && chmod -R go+rX /usr/share/yuto /usr/lib/yuto && python3 -m compileall -q -f --invalidation-mode unchecked-hash /usr/lib/yuto", input=subprocess.run(davka, shell=True, stdout=subprocess.PIPE, check=True).stdout, check=True)
        ssh("tar -C / --no-same-owner --no-overwrite-dir -xf - && bash /usr/share/yuto/zdroj/stavba/50-nastavenia.sh && systemctl daemon-reload", input=subprocess.run(["podman", "run", "--rm", "--network=none", "localhost/yuto-os:0.1", "tar", "-C", "/", "-cf", "-", *T.split()], stdout=subprocess.PIPE, check=True).stdout, check=True); return
    if p == "ty":
        k = a[0] if len(a) == 1 else shlex.join(a)
        sys.exit(ssh(f"runuser -u yuto -- env -u XDG_DATA_DIRS XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus WAYLAND_DISPLAY=wayland-0 LANG={os.environ.get('REC', 'sk_SK.UTF-8')} HOME=/var/home/yuto bash -c {shlex.quote('cd; ' + k)}").returncode)
    if p == "naozaj":
        ssh("install -D -m755 /dev/stdin /var/skuska/api.py", input=(Path(__file__).resolve().parent / "plocha/api.py").read_bytes(), check=True)
        ssh("""cd /var/home/yuto; runuser -u yuto -- mkdir -p .config/environment.d .config/systemd/user/default.target.wants
printf 'ANTHROPIC_BASE_URL=http://127.0.0.1:8787\nANTHROPIC_AUTH_TOKEN=skuska\nCLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1\n' > .config/environment.d/90-skuska.conf
printf '[Service]\nExecStart=/var/skuska/api.py\n[Install]\nWantedBy=default.target\n' > .config/systemd/user/api.service; ln -sf ../api.service .config/systemd/user/default.target.wants/api.service; chown -R yuto:yuto .config""", check=True); return
    if p == "ssh": sys.exit(ssh(a if len(a) != 1 else a[0]).returncode)
    if p == "cakaj":
        koniec = time.time() + int(a[1] if len(a) > 1 else 180)
        while time.time() < koniec:
            if a[0] == "ssh":
                if ssh("true", capture_output=True).returncode == 0: return
            elif KONZOLA.exists() and a[0] in KONZOLA.read_text(errors="replace"): return
            time.sleep(1)
        raise SystemExit("nedočkal som sa")
    if p in ("zabi", "vypni"):
        pid = bezi()
        if not pid: return
        if p == "vypni": Qmp()("system_powerdown")
        else: os.kill(pid, signal.SIGTERM)
        for _ in range(90):
            if not bezi(): PID.unlink(missing_ok=True); return
            time.sleep(1)
        raise SystemExit("ešte beží")
    if p in ("foto", "foto2"): ciel = Path(a[0]).resolve(); return obraz("vnc" + p[4:]).save(ciel)
    if p in ("prva", "druha"): return obraz("vnc" if p == "prva" else "vnc2", tuple(map(int, a[0].split("x"))))
    q = Qmp()
    if p == "klik": klik(q, float(a[0]), float(a[1]), *(a[2:3]))
    elif p == "dvojklik": klik(q, float(a[0]), float(a[1]), 1, 2)
    elif p == "tahaj": tahaj(q, *map(float, a[:4]))
    elif p == "mys": mys(q, float(a[0]), float(a[1]))
    elif p == "klaves":
        for x in a: stlac(q, *(MENA.get(y, y) for y in x.split("+"))); time.sleep(.08)
    elif p == "pis": pis(q, " ".join(a))
    elif p == "pis-us": pis(q, " ".join(a), US)
    elif p == "koliesko":
        for _ in range(abs(int(a[0]))): b = "wheel-down" if int(a[0]) > 0 else "wheel-up"; q.udalosti(tlac(b, True)); q.udalosti(tlac(b, False)); time.sleep(.03)
    else: raise SystemExit(__doc__)
if __name__ == "__main__": main(sys.argv[1:])
