# -*- coding: utf-8 -*-
"""det_persons.py —— 比對去重前後的 persons.json：應當只有被併回人物的備註變了"""
import collections, json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
load = lambda fp: {p["id"]: p for p in json.loads((ROOT / "work" / "det_a" / fp).read_text(encoding="utf-8"))}
B, A = load("persons_before_dedupe.json"), load("persons_after_dedupe.json")
out = [f"人物數 前/後 = {len(B)}/{len(A)}；編號集合相同 = {set(B) == set(A)}"]
fld = collections.Counter(); changed = []
for pid in A:
    if pid not in B or A[pid] == B[pid]:
        continue
    ks = [k for k in set(A[pid]) | set(B[pid]) if A[pid].get(k) != B[pid].get(k)]
    for k in ks:
        fld[k] += 1
    changed.append((pid, A[pid]["display"], ks, [(k, len(B[pid].get(k) or []), len(A[pid].get(k) or [])) if isinstance(A[pid].get(k), list) else (k, B[pid].get(k), A[pid].get(k)) for k in ks]))
out.append(f"有變化的人物 {len(changed)}；各欄 {dict(fld)}")
for c in changed[:40]:
    out.append("  " + json.dumps(c, ensure_ascii=False)[:300])
(ROOT / "work/det_persons.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
