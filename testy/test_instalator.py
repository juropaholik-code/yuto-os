"""Úprava inštalátora: vety o odloženej Fedore smú platiť len pre jej výmenu, zlyhanie musí povedať dôvod a chýbajúce miesto v kóde musí skončiť stavbu."""
import contextlib, io, runpy, shutil, subprocess, tempfile, unittest
from pathlib import Path
from pomoc import KOREN
I = runpy.run_path(str(KOREN / "stavba/instalator.py"), run_name="x")
JS = """var rh=()=>volba,Cr=x=>x,Ol=x=>x,y={format:(t,...a)=>a.reduce((s,v,i)=>s.replace("$"+i,v),t)};
var wV=({type:t})=>{let e=1,n=s=>s.casti,i=s=>y.format(Cr("Deletion of certain partitions may prevent $0 from booting: $1"),s["os-name"].v,n(s));return i};
var det=()=>Ol("I understand that some existing data will be erased"),pet=()=>{let{getButtonLabel:r}=rh(),l=r?.(),a=det(),n=a==="";return a};
"""
CHYBA = """var at={useContext:x=>x,default:{Fragment:"",createElement:(t,p,...d)=>typeof t=="function"?t(p):d.flat().filter(Boolean).join(" ")}},Un={},Ut=x=>x,Ee="telo",qo="formulár",De="pätička",cd="riadok",JH=()=>"hlásenie",MH=()=>"kľúč do Bugzilly";
var EH=({buttons:t,exception:e,idPrefix:o})=>{let l=(0,at.useContext)(Un).connected,n=Ut("Network not available.");return l?e?at.default.createElement(MH,{buttons:t,exception:e,idPrefix:o}):at.default.createElement(at.default.Fragment,null,at.default.createElement(Ee,null,at.default.createElement(qo,null,at.default.createElement(JH,{component:1}))),at.default.createElement(De,null,t)):at.default.createElement(at.default.Fragment,null,at.default.createElement(Ee,null,n),at.default.createElement(De,null,t))};
var DH=({exception:t,idPrefix:e})=>t.message,L=[at.default.createElement(cd,{id:"about-modal-dropdown-item-about",key:"about",onClick:1},Ut("About")),at.default.createElement(cd,{id:"about-modal-dropdown-item-report",key:"report issue",onClick:1},Ut("Report Issue"))];
"""

class Stranka(unittest.TestCase):
    def ukaz(self, tlacidlo, system="Fedora Linux 45"):
        """čo stránka povie pri danej voľbe: veta o systéme a veta pri zaškrtávacom políčku"""
        js = I["stranka"](JS) + f'var volba={{getButtonLabel:()=>{tlacidlo!r}}};console.log(wV({{type:"delete"}})({{"os-name":{{v:{system!r}}},casti:"nvme0n1p3 (fedora, home, root)"}}));console.log(pet())'
        return subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout.splitlines()
    @unittest.skipUnless(shutil.which("node"), "bez node sa stránka nedá spustiť")
    def test_uspokojiva_veta_len_pri_vymene(self):
        self.assertEqual(self.ukaz("Replace Fedora"), ["Fedora Linux 45 will be set aside on the same disk and stay in the boot menu", "I understand that YUTO OS will start instead of Fedora"])
        # pri každej inej voľbe sa Fedora naozaj maže, aj keď zoznam oddielov vyzerá rovnako
        self.assertEqual(self.ukaz("Erase data and install"), ["Deletion of certain partitions may prevent Fedora Linux 45 from booting: nvme0n1p3 (fedora, home, root)", "I understand that some existing data will be erased"])
        self.assertIn("may prevent Windows", self.ukaz("Replace Fedora", "Windows")[0])
    @unittest.skipUnless(shutil.which("node"), "bez node sa stránka nedá spustiť")
    def test_zlyhanie_povie_dovod_aj_bez_internetu(self):
        pokus = 'for(let siet of [true,false]){Un.connected=siet;console.log(EH({buttons:"Quit",exception:{message:"Málo miesta."},idPrefix:"x"}));console.log(EH({buttons:"Quit",exception:null,idPrefix:"x"}))}console.log(L.join())'
        self.assertEqual(subprocess.run(["node", "-e", I["zlyhanie"](CHYBA) + pokus], capture_output=True, text=True, check=True).stdout.splitlines(), ["Málo miesta. Quit", "hlásenie Quit", "Málo miesta. Quit", "Network not available. Quit", "About"])
    def test_neznamu_stranku_necha_tak(self):
        e = io.StringIO()
        with contextlib.redirect_stderr(e): self.assertEqual(I["stranka"]("iné"), "iné")
        self.assertIn("UPOZORNENIE", e.getvalue())
    def test_slovencina(self):
        t = I["slovencina"]('cockpit.locale({\n "": {},\n "Replace Fedora": [\n  null,\n  "Preinštalovať Fedoru"\n ]\n});'); self.assertNotIn("Preinštalovať", t)
        for k, v in I["VETY"].items(): self.assertEqual(t.count(f'"{k}": [\n  null,\n  "{v}"\n ]'), 1)

    def test_anglicka_veta_nehovori_o_preinstalovani(self):
        with contextlib.redirect_stderr(io.StringIO()): t = I["vety"](JS + 'var RL={getButtonLabel:()=>Ux("Reinstall Fedora"),getDetail:()=>Ux("Replace current installation, but keep files in home."),getLabel:()=>Ux("Reinstall Fedora")};')
        self.assertNotIn("Reinstall", t); self.assertNotIn("Replace current installation", t); self.assertEqual(t.count('"Replace Fedora"'), 4)
        for en in I["ANGLICKY"].values(): self.assertIn(en, t); self.assertIn(en, I["VETY"])

class Kod(unittest.TestCase):
    def test_kazde_miesto_prave_raz(self):
        with tempfile.TemporaryDirectory() as d:
            b = Path(d)
            for s, z in I["KOD"].items(): (b / s).parent.mkdir(parents=True, exist_ok=True); (b / s).write_text(I["LOG"] + "".join(x for x, _n in z))
            I["kod"](b, "/x/fedora.py"); self.assertEqual((b / "yuto_fedora.py").readlink(), Path("/x/fedora.py"))
            for s, z in I["KOD"].items(): t = (b / s).read_text(); [self.assertIn(n, t) for _x, n in z]; self.assertEqual("import yuto_fedora" in t, "yuto_fedora." in t)
            with self.assertRaises(SystemExit): I["kod"](b, "/x/fedora.py")      # druhýkrát tam pôvodné riadky nie sú: radšej žiadne médium než také, čo zmaže Windows
