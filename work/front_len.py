# -*- coding: utf-8 -*-
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
d = json.loads((ROOT / "app/data/front.json").read_text(encoding="utf-8"))
items = d if isinstance(d, list) else d.get("items") or d.get("docs") or list(d.values())
tot = 0
for it in items:
    if isinstance(it, dict):
        t = next((v for k, v in it.items() if isinstance(v, str) and len(v) > 50), "")
        tot += len(t)
        print(it.get("title") or it.get("name") or it.get("id"), len(t))
    else:
        tot += len(str(it))
print("total", tot)
