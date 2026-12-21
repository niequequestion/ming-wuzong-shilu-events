# -*- coding: utf-8 -*-
"""resplit_restore.py —— 把重切過的卷還原成重切前的樣子：python -I work/resplit_restore.py 154 155

還原三樣：data/entries.jsonl 中該卷的行、data/extracted/juan_NNN.json、work/juan_NNN.json
（都取自 work/resplit_backup/juan_NNN/）。供重切出錯後重做之用。
"""
import json
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
vols = [int(a) for a in sys.argv[1:]]
lines = (ROOT / "data" / "entries.jsonl").read_text(encoding="utf-8").splitlines()
recs = [json.loads(l) for l in lines]
first = min(i for i, x in enumerate(recs) if x["juan"] in vols)
new = [l for l, x in zip(lines, recs) if x["juan"] not in vols]
ins = []
for j in sorted(vols):
    old = json.loads((ROOT / "work" / "resplit_backup" / f"juan_{j:03d}" / "entries.json").read_text(encoding="utf-8"))
    ins += [json.dumps(x, ensure_ascii=False) for x in old]
new[first:first] = ins
js = [json.loads(l)["juan"] for l in new]
ids = [json.loads(l)["entry_id"] for l in new]
assert js == sorted(js) and len(set(ids)) == len(ids), "還原後的條序列有誤，未寫入"
(ROOT / "data" / "entries.jsonl").write_text("\n".join(new) + "\n", encoding="utf-8")
for j in vols:
    bk = ROOT / "work" / "resplit_backup" / f"juan_{j:03d}"
    shutil.copy2(bk / "extracted.json", ROOT / "data" / "extracted" / f"juan_{j:03d}.json")
    shutil.copy2(bk / "work.json", ROOT / "work" / f"juan_{j:03d}.json")
    n = sum(1 for u in js if u == j)
    print(f"卷 {j}：已還原（條數 {n}；總行數 {len(new)}）")
