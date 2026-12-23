"""Zvuky YUTO OS: drevené tóny (marimba) a papier. Krátke, tiché, bez napätia."""
import subprocess
import wave
import numpy as np
SR = 48000
rng = np.random.default_rng(7)
def ton(f, dlzka=1.1, sila=1.0, makko=1.0):
    t = np.arange(int(SR * dlzka)) / SR
    y = np.sin(2 * np.pi * f * t) * np.exp(-t * 5.2 / makko) + .26 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 15) + .09 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 38)
    uder = rng.normal(0, 1, len(t)) * np.exp(-t * 260) * .10
    n = min(len(t), int(SR * .004)); y[:n] *= np.linspace(0, 1, n)
    return sila * (y + uder)
def papier(dlzka=.22, sila=.5, stupa=True):
    n = int(SR * dlzka); x = rng.normal(0, 1, n); f = np.fft.rfft(x); q = np.fft.rfftfreq(n, 1 / SR)
    f *= np.exp(-((np.log(np.maximum(q, 1)) - np.log(3600)) ** 2) / .38); y = np.fft.irfft(f, n); y /= np.abs(y).max()
    o = np.sin(np.linspace(0, np.pi, n)) ** 1.6; return sila * y * (o * np.linspace(.4, 1, n) if stupa else o * np.linspace(1, .4, n))
def zloz(*casti, dlzka=None):
    d = dlzka or max(z + len(y) / SR for z, y, _ in casti) + .02; o = np.zeros((int(SR * d), 2))
    for z, y, p in casti:
        i = int(z * SR); y = y[: len(o) - i]; o[i:i + len(y), 0] += y * np.cos((p + 1) * np.pi / 4); o[i:i + len(y), 1] += y * np.sin((p + 1) * np.pi / 4)
    for od, z in ((.031, .13), (.053, .08), (.087, .05)):   # malá miestnosť
        k = int(od * SR); o[k:] += o[:-k, ::-1] * z
    n = int(SR * .03); o[-n:] *= np.linspace(1, 0, n)[:, None]; return o
D4, E4, G4, A4, H4, D5, E5, G5, A5, D6 = 293.66, 329.63, 392, 440, 493.88, 587.33, 659.26, 783.99, 880, 1174.66
Z = {   # (zloženie, hlasitosť)
 "si-na-tahu": (zloz((0, ton(G4), -.45), (.15, ton(D5, 1.3), .45)), .42),                 # ľavý a pravý list
 "hotovo": (zloz((0, ton(D5), -.3), (.1, ton(G5, 1.2, .8), .1), (.2, ton(D6, 1.3, .55), .4)), .36),
 "zadane": (zloz((0, papier(.2, .55), -.2), (.12, ton(A4, .5, .6), .3)), .30),
 "pauza": (zloz((0, ton(D5, .8), .3), (.13, ton(A4, .9), -.1), (.28, ton(D4, 1.3, 1, 1.3), -.3)), .40),
 "pokracuj": (zloz((0, ton(D4, .9), -.3), (.12, ton(A4, .9), .0), (.24, ton(D5, 1.2), .3)), .38),
 "povolenie": (zloz((0, ton(E4, .9), 0), (.17, ton(E4, 1.1), 0)), .42),
 "vitaj": (zloz((0, ton(G4, 1.6), -.4), (.2, ton(D5, 1.6), .4), (.42, ton(G5, 2, .7), 0), (.44, ton(H4, 2, .5), 0)), .42),
 "bell": (zloz((0, ton(A4, .6), 0)), .30), "dialog-error": (zloz((0, ton(D4, .7), 0), (.11, ton(261.63, .9), 0)), .40), "dialog-warning": (zloz((0, ton(A4, .6), 0), (.12, ton(G4, .8), 0)), .36),
 "message": (zloz((0, ton(D5, .7, .8), 0)), .26), "device-added": (zloz((0, ton(G4, .5), -.2), (.09, ton(H4, .7), .2)), .32), "device-removed": (zloz((0, ton(H4, .5), .2), (.09, ton(G4, .7), -.2)), .32),
 "volume": (zloz((0, ton(D5, .22, .8), 0)), .22), "shutter": (zloz((0, papier(.05, 1, False), -.2), (.07, papier(.07, .9), .2)), .40), "trash": (zloz((0, papier(.26, .9), -.4), (.17, papier(.2, .7, False), .3)), .34), "battery": (zloz((0, ton(D5, .5), 0), (.2, ton(D5, .8), 0)), .36), "power": (zloz((0, ton(D4, .5), 0), (.08, ton(D5, .9), 0)), .30),
}
MENA = {   # štandardné mená
 "bell": "bell bell-terminal bell-window-system button-pressed", "dialog-error": "dialog-error suspend-error", "dialog-warning": "dialog-warning dialog-information dialog-question", "message": "message message-new-instant message-new-email message-highlight phone-incoming-call alarm-clock-elapsed",
 "hotovo": "complete complete-download complete-copy completion-success", "device-added": "device-added", "device-removed": "device-removed", "volume": "audio-volume-change", "shutter": "camera-shutter screen-capture", "trash": "trash-empty", "battery": "battery-caution battery-low", "power": "power-plug power-unplug", "vitaj": "desktop-login service-login",
}
INDEX = "[Sound Theme]\nName=Yuto\nComment=Drevo a papier\nInherits=freedesktop\nDirectories=stereo\n\n[stereo]\nOutputProfile=stereo\n"
def zapis(kam, tmp):
    s = kam / "stereo"; s.mkdir(parents=True, exist_ok=True); (kam / "index.theme").write_text(INDEX); beh = []
    for m, (y, g) in Z.items():
        y = y / np.abs(y).max() * g; w = tmp / f"{m}.wav"
        with wave.open(str(w), "wb") as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((y * 32767).astype("<i2").tobytes())
        beh.append(subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-i", str(w), "-c:a", "libvorbis", "-q:a", "5", str(s / f"{m}.ogg")]))
    assert not any(b.wait() for b in beh), "ffmpeg zlyhal"
    for m, mena in MENA.items():
        for n in mena.split():
            if n != m: c = s / f"{n}.oga"; c.unlink(missing_ok=True); c.symlink_to(f"{m}.ogg")
            else: c = s / f"{n}.oga"; c.unlink(missing_ok=True); c.symlink_to(f"{m}.ogg")
    return len(Z)
