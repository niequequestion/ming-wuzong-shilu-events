# -*- coding: utf-8 -*-
"""conflate_prep.py —— 為「同名併人覆核」準備輸入：python -I work/conflate_prep.py [每份最多人數=60] [最少事件數=8] [最多事件數=150] [每份事件上限=1100]

合併程序按姓名（再按官銜類別）歸併人物；同一類別裡的同名異人會被併成一個。本程序把事件數較多的人物
（它們在紀傳、網絡圖裡最顯眼）各連同其全部事件（卷、月、身份、原文稱呼、摘要）整理出來，
分份寫到 data/review/conflate_review/in_NN.json，供覆核員判斷是否混入了別人。
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
per_file = int(sys.argv[1]) if len(sys.argv) > 1 else 60     # 每份最多人數
min_ev = int(sys.argv[2]) if len(sys.argv) > 2 else 8          # 納入的最少事件數
max_ev = int(sys.argv[3]) if len(sys.argv) > 3 else 150        # 納入的最多事件數
cap = int(sys.argv[4]) if len(sys.argv) > 4 else 1100          # 每份事件總數上限
OUT = ROOT / "data" / "review" / "conflate_review"
OUT.mkdir(parents=True, exist_ok=True)
for old in OUT.glob("in_*.json"):
    old.unlink()

P = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
E = [json.loads(l) for l in (ROOT / "data" / "events.jsonl").read_text(encoding="utf-8").splitlines()]
prec = {p["id"]: p for p in P}
ev_of = defaultdict(list)
for e in E:
    for r, v in e["persons"].items():
        ev_of[r].append((e, v))

items = []
for p in P:
    if p.get("generic") or p["name"] == "朱厚照" or not (min_ev <= p["n_events"] <= max_ev):
        continue
    evs = sorted(ev_of[p["id"]], key=lambda t: (t[0]["juan"], t[0]["entry_id"], t[0]["k"]))
    rows = [{"ev": f"{e['entry_id']}.{e['k']}", "juan": e["juan"], "m": e["date"].get("month", 0),
             "r": "主" if v["role"] == "main" else "次", "as": (v.get("as") or "")[:12],
             "t": (v.get("title") or "")[:20], "a": v.get("action") or "", "s": e["summary"][:40]}
            for e, v in evs]
    items.append({"name": p["name"], "class": p.get("disambig") or p.get("type"), "n_events": p["n_events"],
                  "origin": p.get("origin", ""), "zi": p.get("zi", ""), "career": p.get("career", [])[:6],
                  "note": (p.get("note") or "")[:160], "aliases": p.get("aliases", [])[:6], "events": rows})
items.sort(key=lambda x: (-x["n_events"], x["name"]))
# 按事件總數分份（每份不超過 cap 個事件、且不超過 per_file 人），份與份的工作量才相當
n, chunk, load = 0, [], 0
for it in items:
    if chunk and (load + it["n_events"] > cap or len(chunk) >= per_file):
        n += 1
        (OUT / f"in_{n:02d}.json").write_text(json.dumps(chunk, ensure_ascii=False, indent=0), encoding="utf-8")
        chunk, load = [], 0
    chunk.append(it)
    load += it["n_events"]
if chunk:
    n += 1
    (OUT / f"in_{n:02d}.json").write_text(json.dumps(chunk, ensure_ascii=False, indent=0), encoding="utf-8")
print(f"人物 {len(items)} 人（事件數 {min_ev}–{max_ev}）；分成 {n} 份（每份事件數 ≤ {cap}）→ {OUT}")
