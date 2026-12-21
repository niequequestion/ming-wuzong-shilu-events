# -*- coding: utf-8 -*-
import collections, json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
pm = json.loads((ROOT / "data/review/person_merges.json").read_text(encoding="utf-8"))
out = [f"person_merges {len(pm)}；split 條目 {sum(1 for x in pm if 'split' in x)}；合併條目 {sum(1 for x in pm if 'merged' in x)}（其中稱號型 {sum(1 for x in pm if x.get('why'))}）"]
out.append("稱號型：" + str([(x.get("merged"), x.get("into"), x.get("why")) for x in pm if x.get("why")]))
out.append("宗室姓名歸併樣本：" + str([(x["merged"], x["into"]) for x in pm if "merged" in x and not x.get("why")][:40]))
ps = json.loads((ROOT / "data/persons.json").read_text(encoding="utf-8"))
for p in ps:
    if p["name"] in ("劉麟", "潞城王"):
        out.append(f'{p["id"]} {p["display"]} note={p["note"][:400]}')
out.append("含「陝西右參政、雲南按察使」的人物：" + str([p["display"] for p in ps if "陝西右參政、雲南按察使" in (p.get("note") or "")]))
(ROOT / "work/final_stats7.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
