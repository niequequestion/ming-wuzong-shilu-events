# -*- coding: utf-8 -*-
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
want = {"WZ060-045", "WZ099-017", "WZ114-026", "WZ172-033", "WZ060-044", "WZ060-046", "WZ001-001", "WZ001-002", "WZ001-003"}
out = []
for l in (ROOT / "data/entries.jsonl").read_text(encoding="utf-8").splitlines():
    e = json.loads(l)
    if e["entry_id"] in want:
        out.append(json.dumps({k: (v[:60] if isinstance(v, str) else v) for k, v in e.items()}, ensure_ascii=False))
(ROOT / "work/final_stats5.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
