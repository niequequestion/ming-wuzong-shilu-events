# -*- coding: utf-8 -*-
"""hand_fix_3b.py —— 卷七十二 WZ072-005 主體人物刪盡後補標 no_person（s4b 新增 add_flags）。"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
fp = ROOT / "data" / "review" / "fixes" / "juan_072.json"
s = fp.read_text(encoding="utf-8")
d = json.loads(s)
n = 0
for f in d["fixes"]:
    if f.get("entry") == "WZ072-005" and "add_flags" not in f:
        f["add_flags"] = ["no_person"]
        f["note"] += "；主體人物刪盡後，本條行事者為山東鎮巡官、兵部（泛稱），標 no_person"
        n += 1
fp.write_text(json.dumps(d, ensure_ascii=False, indent=1) + ("\n" if s.endswith("\n") else ""), encoding="utf-8")
print("patched", n)
