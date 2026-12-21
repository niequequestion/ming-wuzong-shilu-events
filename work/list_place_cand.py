# -*- coding: utf-8 -*-
"""列出仍待裁定的地點候選（含上下文），寫入 work/measure3.txt。"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
fl = json.load(open(ROOT / "data" / "review" / "sweep_flags.json", encoding="utf-8"))
E = {}
for line in open(ROOT / "data" / "entries.jsonl", encoding="utf-8"):
    r = json.loads(line)
    E[r["entry_id"]] = r
evs = {}
for line in open(ROOT / "data" / "events.jsonl", encoding="utf-8"):
    e = json.loads(line)
    evs.setdefault(e["entry_id"], []).append((e["k"], e["subtype"][:10], e["place_names"]))
fx = {}
for j in range(1, 6):
    for f in json.load(open(ROOT / f"data/review/fixes/juan_{j:03d}.json", encoding="utf-8"))["fixes"]:
        fx[f["entry"]] = f
out = []
n = 0
for f in fl["place"]:
    if not f.get("candidate"):
        continue
    n += 1
    t = E[f["entry_id"]]["text"]
    out.append(f"[{f['entry_id']}] 候選{f['candidate']} | 已繫: " + "; ".join(f"k{k}{p}" for k, s, p in evs.get(f["entry_id"], [])) + f" | skip候選已記: {fx.get(f['entry_id'], {}).get('skip_candidates')}")
    for nm in f["candidate"]:
        i = t.find(nm)
        out.append(f"     〔{nm}〕…{t[max(0, i - 30):i]}【{nm}】{t[i + len(nm):i + len(nm) + 22]}…")
out.append(f"\n== 共 {n} 條")
out.append("== unknown 片語：" + json.dumps(fl["unknown_place_candidates"], ensure_ascii=False))
(ROOT / "work" / "measure3.txt").write_text("\n".join(out), encoding="utf-8")
print(n)
