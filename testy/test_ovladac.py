"""Ovládač NVIDIA: do obrazu patrí ten, ktorý je presne pre jadro vo Fedore. Spoločná značka býva popredu a stavba by na tom spadla."""
import os, subprocess, tempfile, unittest
from pathlib import Path
import pomoc
from yuto import verzie as v

TERAZ, NOVSIE, STARSIE = (f"7.3.{n}-300.fc45.x86_64" for n in (10, 11, 9))
KROK = '\nError: building at STEP "RUN bash /tmp/stavba/05-ovladac.sh": while running runtime: exit status 1\n'
PRIKAZY = {"rpm": f"#!/usr/bin/bash\necho {TERAZ}\n",        # jadro vo Fedore, z ktorej sa stavia
           "skopeo": r"""#!/usr/bin/bash
# náhradný register: značka pre každé jadro z $REGISTER a spoločná, ktorá patrí poslednému z nich
odkial=${@: -2:1} kam=${@: -1}; kam=${kam#dir:}; znacka=${odkial##*:}; o=${odkial#docker://}
[ -n "$REGISTER" ] || { echo "Error: initializing source $odkial: pinging container registry ghcr.io: Get \"https://ghcr.io/v2/\": dial tcp: lookup ghcr.io: Temporary failure in name resolution" >&2; exit 1; }
for j in $REGISTER; do [ "$znacka" = "main-45-$j" ] && ma=$j; done; [ "$znacka" = main-45 ] && ma=${REGISTER##* }
[ -n "${ma:-}" ] || { echo "Error: parsing image name \"$odkial\": reading manifest $znacka in ${o%:*}: manifest unknown" >&2; exit 1; }
t=$(mktemp -d); mkdir -p "$t/rpms/kmods"; echo "KERNEL_VERSION=$ma" > "$t/rpms/kmods/nvidia-vars"; tar -czf "$kam/abc123" -C "$t" rpms; rm -r "$t"
echo '{"config":{"digest":"sha256:def456"},"layers":[{"digest":"sha256:abc123"}]}' > "$kam/manifest.json"; echo '{}' > "$kam/def456"
"""}

class Ovladac(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.k = Path(t.name); (self.k / "bin").mkdir(); (self.k / "tmp").mkdir()
        for meno, telo in PRIKAZY.items(): p = self.k / "bin" / meno; p.write_text(telo, encoding="utf-8"); p.chmod(0o755)
    def stiahni(self, *register):
        return subprocess.run(["bash", pomoc.KOREN / "stavba/05-ovladac.sh", "ghcr.io/ublue-os/akmods-nvidia-open:main-45", self.k / "von"], capture_output=True, text=True,
                              env={**os.environ, "PATH": f"{self.k}/bin:{os.environ['PATH']}", "TMPDIR": str(self.k / "tmp"), "REGISTER": " ".join(register)})
    def test_je_pre_jadro_vo_fedore(self):
        r = self.stiahni(STARSIE, TERAZ, NOVSIE); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.k / "von/rpms/kmods/nvidia-vars").read_text(), f"KERNEL_VERSION={TERAZ}\n"); self.assertEqual(list((self.k / "tmp").iterdir()), [], "stiahnutý obraz po sebe uprace")
    def test_ked_este_nevysiel(self):
        """Fedora je popredu: stavba sa zastaví hneď a človek sa dozvie, čo s tým"""
        r = self.stiahni(STARSIE); self.assertNotEqual(r.returncode, 0); self.assertEqual(v.pricina(r.stdout + r.stderr + KROK), "Ovládač NVIDIA pre nové jadro ešte nevyšiel. Skús to o deň neskôr.")
    def test_bez_internetu(self):
        r = self.stiahni(); self.assertNotEqual(r.returncode, 0); self.assertEqual(v.pricina(r.stdout + r.stderr + KROK), v.BEZ_SIETE)
    def test_recept_ho_vybera_podla_jadra(self):
        self.assertRegex((pomoc.KOREN / "Containerfile").read_text(encoding="utf-8"), r"(?m)^FROM fedora AS nvidia\n(?:(?!FROM ).*\n)*RUN bash \S+/05-ovladac\.sh ")

if __name__ == "__main__": unittest.main()
