# -*- coding: utf-8 -*-
"""geo_selfcheck.py —— 考訂結果自檢：python -I work/geo_selfcheck.py NN

核對 data/review/geo_review/out_NN.json：輸入地名是否各有去處且只出現一次、經緯度是否為數字並在合理範圍、欄位是否齊全。
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "review" / "geo_review"
KEYS = ("name", "aliases", "type", "region", "prefecture", "modern", "lng", "lat", "precision", "confidence", "note")
PREC = {"exact", "town", "county", "prefecture", "region", "approx"}
CONF = {"high", "medium", "low"}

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
names_in = [x["name"] for x in inp]
seen = {}
bad = []
for key in ("rows", "unresolved", "not_place"):
    for r in out.get(key) or []:
        nm = r.get("name")
        seen[nm] = seen.get(nm, 0) + 1
        if nm not in names_in:
            bad.append(f"{key} 裡的「{nm}」不在輸入裡")
for r in out.get("rows") or []:
    nm = r.get("name")
    miss = [k for k in KEYS if k not in r]
    if miss:
        bad.append(f"{nm} 缺欄位 {miss}")
    if r.get("precision") not in PREC:
        bad.append(f"{nm} precision={r.get('precision')!r} 不合法")
    if r.get("confidence") not in CONF:
        bad.append(f"{nm} confidence={r.get('confidence')!r} 不合法")
    for k in ("lng", "lat"):
        v = r.get(k)
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            bad.append(f"{nm} {k}={v!r} 不是數字")
    if isinstance(r.get("lng"), (int, float)) and isinstance(r.get("lat"), (int, float)):
        if not (60 <= r["lng"] <= 150 and -10 <= r["lat"] <= 55):
            bad.append(f"{nm} 經緯度 {r['lng']},{r['lat']} 超出合理範圍")
    if not isinstance(r.get("aliases"), list):
        bad.append(f"{nm} aliases 必須是列表")
missing = [n for n in names_in if n not in seen]
dup = [n for n, c in seen.items() if c > 1]
print(f"第 {nn} 份：輸入 {len(names_in)} 個；考訂 {len(out.get('rows') or [])}、未定 {len(out.get('unresolved') or [])}、非地名 {len(out.get('not_place') or [])}")
if missing:
    print("沒有去處的地名:", missing)
if dup:
    print("出現多次的地名:", dup)
for b in bad:
    print("問題:", b)
ok = not (missing or dup or bad)
print("自檢通過" if ok else "自檢未通過")
sys.exit(0 if ok else 1)
