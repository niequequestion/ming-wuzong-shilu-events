# -*- coding: utf-8 -*-
"""geo_prep.py —— 為「未定位地名考訂」準備輸入：python -I work/geo_prep.py [每份地名數] [最少事件數]

地名表裡還沒有坐標的地名（data/review/places_unlocated.json），按事件數由多到少排，連同每個地名的上下文材料
（出現的卷、事件摘要、同事件已記的其他地名、原文裡地名前後的字）分份寫到 data/review/geo_review/in_NN.json，
供考訂員判斷今地。另寫 all.json（全部未定位地名的清單，帶份號），便於之後把考訂結果併回地名表。
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import s5_merge as M  # noqa: E402

per_file = int(sys.argv[1]) if len(sys.argv) > 1 else 80
min_ev = int(sys.argv[2]) if len(sys.argv) > 2 else 1
OUT = ROOT / "data" / "review" / "geo_review"
OUT.mkdir(parents=True, exist_ok=True)
for old in OUT.glob("in_*.json"):
    old.unlink()

unloc = json.loads((ROOT / "data" / "review" / "places_unlocated.json").read_text(encoding="utf-8"))
places = {q["name"]: q for q in json.loads((ROOT / "data" / "places.json").read_text(encoding="utf-8"))}
entries = {x["entry_id"]: x for x in M.load_jsonl(ROOT / "data" / "entries.jsonl")}
text_of = {k: x["text"].translate(M.CHAR_FIX) for k, x in entries.items()}
events = [json.loads(l) for l in (ROOT / "data" / "events.jsonl").read_text(encoding="utf-8").splitlines()]
ev_of = defaultdict(list)
for e in events:
    for nm in e["place_names"]:
        ev_of[nm].append(e)
# 同一地名字串在已定位地名裡的別名中出現的（如「廬溝橋」是「蘆溝橋」的異寫）：提示給考訂員
alias_owner = set()
for q in places.values():
    g = q.get("geo") or {}
    for k in [g.get("name")] + list(g.get("aliases") or []):
        if k:
            alias_owner.add(M.norm_place(k))


def dstr(e):
    d = e["date"]
    return f"{d.get('era', '')}{d.get('era_year', '')}年{d.get('month', '')}月"


def ctx(t, nm, width=24):
    out = []
    for m in re.finditer(re.escape(nm), t):
        out.append(t[max(0, m.start() - width):m.end() + width].replace("\n", ""))
        if len(out) >= 3:
            break
    return out


items = []
for z in unloc:
    nm = z["name"]
    if z["n_events"] < min_ev:
        continue
    evs = sorted(ev_of.get(nm, []), key=lambda e: e["juan"])
    show = evs[:3] + (evs[-1:] if len(evs) > 3 else [])
    rows, ctxs = [], []
    for e in show:
        others = [p for p in e["place_names"] if p != nm]
        geo = [places[p]["name"] + "→" + ((places[p].get("geo") or {}).get("modern") or "") for p in others if p in places]
        rows.append({"juan": e["juan"], "date": dstr(e), "entry_id": e["entry_id"], "type": e["type"],
                     "summary": e["summary"][:70], "other_places": geo[:6]})
        if len(ctxs) < 3:
            ctxs += ctx(text_of.get(e["entry_id"], ""), nm)[:1]
    near = sorted(k for k in alias_owner if k != nm and nm in k)[:6]
    items.append({"name": nm, "n_events": z["n_events"], "juans": [z["first_juan"], evs[-1]["juan"] if evs else z["first_juan"]],
                  "events": rows, "ctx": ctxs, "similar_located_names": near})

n = 0
index = {}
for i in range(0, len(items), per_file):
    n += 1
    chunk = items[i:i + per_file]
    (OUT / f"in_{n:02d}.json").write_text(json.dumps(chunk, ensure_ascii=False, indent=1), encoding="utf-8")
    for it in chunk:
        index[it["name"]] = n
(OUT / "all.json").write_text(json.dumps({"n_files": n, "per_file": per_file, "file_of": index}, ensure_ascii=False, indent=0),
                              encoding="utf-8")
print(f"未定位地名 {len(unloc)} 個；本次納入（事件數≥{min_ev}）{len(items)} 個；分成 {n} 份 → {OUT}")
