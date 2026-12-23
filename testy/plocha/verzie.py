#!/usr/bin/python3 -I
"""Vymyslené verzie systému pre okno Návrat; beží ako root a len v skúšobnom kontajneri."""
import datetime, json, os, shutil, sys
from pathlib import Path
if not os.path.exists("/run/.containerenv"): sys.exit("Toto patrí len do skúšobného kontajnera.")
K = Path("/var/lib/yuto/verzie"); dnes = datetime.datetime.now()
for p in (K, Path("/var/lib/skuska")): shutil.rmtree(p, ignore_errors=True)
for f in Path("/src/testy/plocha/falosne").iterdir(): shutil.copy(f, "/usr/local/bin/"); os.chmod(f"/usr/local/bin/{f.name}", 0o755)
Path("/etc/polkit-1/rules.d").mkdir(parents=True, exist_ok=True); Path("/etc/polkit-1/rules.d/00-skuska.rules").write_text('polkit.addRule(function(a, s) { if (a.id.indexOf("os.yuto.") == 0) return polkit.Result.YES; });\n')
F = "FROM localhost/yuto-os:zaklad\n"; L = "RUN bootc container lint\n"; V = "RUN dnf -y install virt-manager && dnf clean all\n"; S = "RUN dnf -y install kdenlive ffmpeg && dnf clean all\n"; T = "RUN dnf -y install hplip && dnf clean all\nRUN systemctl enable cups.service\n"
def cas(dni, h, m): return (dnes.replace(hour=h, minute=m, second=0) - datetime.timedelta(days=dni)).timestamp()
for n, (popis, autor, c, r) in enumerate([("Prvé spustenie", "ty", cas(10, 9, 0), None), ("Virtuálne stroje", "claude", cas(7, 16, 10), F + V + L), ("Programy na strih videa", "ty", cas(3, 11, 25), F + V + S + L), ("Čerstvá Fedora a programy", "system", cas(1, 18, 20), F + V + S + L), ("Tlačiareň v pracovni", "claude", cas(0, 8, 40), F + V + S + T + L)], 1):
    p = K / str(n); p.mkdir(parents=True)
    if r: (p / "zdroj").mkdir(); (p / "zdroj/Containerfile").write_text(r)
    (p / "meta.json").write_text(json.dumps({"verzia": n, "cas": c, "popis": popis, "autor": autor, "zmeny": [], "stav": "pripravena", "obraz": f"localhost/yuto-os:{'0.1' if n == 1 else f'v{n}'}"}, ensure_ascii=False))
