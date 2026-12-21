# -*- coding: utf-8 -*-
"""conflate_diag.py —— 同名併人的信號診斷：python -I work/conflate_diag.py

程序按姓名合併人物，同一類別裡的同名異人會被併成一個。這裡找幾種明確的信號：
  ① 同一人有兩個以上的「卒／薨」條；
  ② 同一姓名在各卷登記的籍貫、字不止一種；
  ③ 卒後 60 日以外仍掛著事件（見 dead_check.py，這裡只列姓名）。
輸出 work/conflate_diag.txt。
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
P = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
E = [json.loads(l) for l in (ROOT / "data" / "events.jsonl").read_text(encoding="utf-8").splitlines()]
prec = {p["id"]: p for p in P}
out = []
# ① 兩個以上的卒條
deaths = defaultdict(list)
for e in E:
    for r, v in e["persons"].items():
        if v.get("action") == "卒" and v["role"] == "main" and ("卒" in e["summary"] or "薨" in e["summary"]):
            deaths[r].append((e["juan"], e["entry_id"], e["summary"][:36]))
multi = [(r, d) for r, d in deaths.items() if len({x[1] for x in d}) > 1]
out.append(f"① 有兩個以上卒／薨條的人物 {len(multi)} 人")
for r, d in sorted(multi, key=lambda t: prec[t[0]]["name"]):
    p = prec[r]
    out.append(f"{p['name']}〔{p.get('type')}〕事件{p['n_events']}：" + "；".join(f"卷{j} {s}" for j, eid, s in d))

# ② 籍貫／字不止一種
reg = defaultdict(lambda: defaultdict(set))
for fp in sorted((ROOT / "data" / "extracted").glob("juan_*.json")):
    d = json.loads(fp.read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        continue
    for eid, rec in d.get("entries", {}).items():
        for pn in rec.get("persons_new", []):
            for k in ("origin", "zi"):
                v = (pn.get(k) or "").strip()
                if v:
                    reg[pn["name"].strip()][k].add(v[:12])
out.append("")
out.append("② 同名而登記的籍貫／字不止一種：")
n2 = 0
for name, kv in sorted(reg.items()):
    for k in ("origin", "zi"):
        if len(kv[k]) > 1 and name in {p["name"] for p in P}:
            n2 += 1
            out.append(f"{name} {k}：" + "｜".join(sorted(kv[k])))
out.append(f"（共 {n2} 人項）")
(ROOT / "work" / "conflate_diag.txt").write_text("\n".join(out), encoding="utf-8")
print(f"多個卒條 {len(multi)} 人；籍貫／字不一 {n2} 人項 → work/conflate_diag.txt")
