# -*- coding: utf-8 -*-
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
want = set(sys.argv[1:])
for fp in sorted((ROOT/"data"/"review"/"conflate_review").glob("out_*.json")):
    for it in json.loads(fp.read_text(encoding="utf-8")):
        if it.get("name") in want:
            print("■", fp.name, it.get("name"), "verdict=", it.get("verdict"), "class=", it.get("class"), "keys=", sorted(it.keys()))
            for i, g in enumerate(it.get("groups") or []):
                print(f"   g{i} keys={sorted(g.keys())} class={g.get('class')} label={str(g.get('label'))[:80]} n_ev={len(g.get('evs') or [])}")
                print("      evs:", g.get("evs"))
            for k in it:
                if k not in ("name", "verdict", "class", "groups"):
                    print("   ", k, "=", str(it[k])[:200])
