# -*- coding: utf-8 -*-
"""conflate_selfcheck.py —— 同名併人覆核的自檢：python -I work/conflate_selfcheck.py NN"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "review" / "conflate_review"
CLASSES = {"文官", "武官", "宦官", "宗室", "勳臣", "外戚", "僧道", "土官", "外族", "外國", "女性", "平民", "盜賊", "生員", "吏役", "軍餘"}

if len(sys.argv) != 2 or not sys.argv[1].isdigit():
    print(__doc__)
    sys.exit(2)
nn = sys.argv[1]
inp = json.loads((D / f"in_{nn}.json").read_text(encoding="utf-8"))
fp = D / f"out_{nn}.json"
if not fp.exists():
    print(f"輸出文件 {fp.name} 還不存在")
    sys.exit(1)
out = json.loads(fp.read_text(encoding="utf-8"))
bad = []
by = {}
for o in out:
    key = (o.get("name"), o.get("class"))
    if key in by:
        bad.append(f"{key} 出現多次")
    by[key] = o
n_one = n_mixed = n_unsure = 0
for it in inp:
    key = (it["name"], it["class"])
    o = by.get(key)
    if o is None:
        bad.append(f"{key} 沒有裁定")
        continue
    v = o.get("verdict")
    if v not in ("one", "mixed", "unsure"):
        bad.append(f"{key} verdict={v!r} 不合法")
    if v == "one":
        n_one += 1
    elif v == "unsure":
        n_unsure += 1
    if v == "mixed":
        n_mixed += 1
        groups = o.get("groups") or []
        if len(groups) < 2:
            bad.append(f"{key} mixed 但不足兩組")
        got = [e for g in groups for e in g.get("evs") or []]
        want = [e["ev"] for e in it["events"]]
        if sorted(got) != sorted(want):
            miss = sorted(set(want) - set(got))
            extra = sorted(set(got) - set(want))
            dup = sorted({e for e in got if got.count(e) > 1})
            bad.append(f"{key} 分組不齊：缺 {miss[:8]} 多 {extra[:8]} 重 {dup[:8]}")
        for g in groups:
            if not g.get("evs"):
                bad.append(f"{key} 有空組")
            if g.get("class") not in CLASSES:
                bad.append(f"{key} 組 {g.get('label')!r} class={g.get('class')!r} 不合法")
            if not (g.get("label") or "").strip():
                bad.append(f"{key} 有組缺 label")
    elif o.get("groups"):
        bad.append(f"{key} verdict={v} 卻有 groups")
print(f"第 {nn} 份：人物 {len(inp)} 人；一人 {n_one}、混入別人 {n_mixed}、拿不準 {n_unsure}")
for b in bad:
    print("問題:", b)
ok = not bad
print("自檢通過" if ok else "自檢未通過")
sys.exit(0 if ok else 1)
