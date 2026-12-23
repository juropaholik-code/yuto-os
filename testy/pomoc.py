import os
import sys
from pathlib import Path
KOREN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOREN / "system/usr/lib/yuto"))
os.environ["YUTO_JAZYK"] = "sk"            # testy čakajú slovenské texty; angličtinu overuje test_jazyk.py
