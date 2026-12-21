# -*- coding: utf-8 -*-
"""det_cmp.py —— 比對三次 s5 的 events.jsonl：語義上是否相同（忽略鍵序、無序列表的順序）"""
import collections, json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
load = lambda d: {json.loads(l)["event_id"]: json.loads(l) for l in (ROOT / "work" / d / "events.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
A, B, C = load("det_a"), load("det_b"), load("det_c")
out = [f"事件數 a/b/c = {len(A)}/{len(B)}/{len(C)}；事件編號集合相同 = {set(A) == set(B) == set(C)}"]
UNORD = ("places", "main", "other", "sents", "place_names", "institutions", "flags", "date_flags")
fld = collections.Counter(); strict = 0; sem = 0; samples = []
for eid, a in A.items():
    for tag, X in (("b", B), ("c", C)):
        x = X.get(eid)
        if x is None:
            out.append(f"{eid} 在 {tag} 缺失"); continue
        if a == x:
            continue
        strict += 1
        diff_keys = [k for k in set(a) | set(x) if a.get(k) != x.get(k)]
        same_sem = True
        for k in diff_keys:
            va, vx = a.get(k), x.get(k)
            if k in UNORD and isinstance(va, list) and isinstance(vx, list) and sorted(map(str, va)) == sorted(map(str, vx)):
                fld[k + "（僅順序）"] += 1; continue
            if k == "persons" and isinstance(va, dict) and isinstance(vx, dict) and va == vx:
                fld["persons（僅鍵序）"] += 1; continue
            same_sem = False
            fld[k] += 1
            if len(samples) < 12:
                samples.append((eid, tag, k, json.dumps(va, ensure_ascii=False)[:200], json.dumps(vx, ensure_ascii=False)[:200]))
        if same_sem: sem += 1
out.append(f"文本不同的事件（a 對 b、c 合計）{strict}；其中語義相同（只是順序）{sem}")
out.append("各欄差異計數：" + json.dumps(dict(fld), ensure_ascii=False))
for s in samples:
    out.append("  " + " | ".join(s))
(ROOT / "work/det_cmp.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
