# -*- coding: utf-8 -*-
"""namesake_prep.py —— 為「同名異人拆分覆核」準備輸入：python -I work/namesake_prep.py [每份名數]

程序曾按「官稱類別」把同一姓名的人物拆成幾號（文官／武官／宦官／宗室／勳臣）。拆分依據只是提及時的官銜字樣，
同一人歷官而官銜字樣不同、或抽取時官銜寫得不準，都會被錯拆。本程序把每個被拆的姓名整理成一份材料
（各號的類別、卷次範圍、履歷、事件列表），分份寫到 data/review/namesake_review/in_NN.json，供覆核員逐名判斷。
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
per_file = int(sys.argv[1]) if len(sys.argv) > 1 else 40
OUT = ROOT / "data" / "review" / "namesake_review"
OUT.mkdir(parents=True, exist_ok=True)

persons = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
events = [json.loads(l) for l in (ROOT / "data" / "events.jsonl").read_text(encoding="utf-8").splitlines()]
prec = {p["id"]: p for p in persons}
ev_of = defaultdict(list)
for e in events:
    for r, v in e["persons"].items():
        ev_of[r].append((e, v))

by_name = defaultdict(list)
for p in persons:
    if not p.get("generic") and p.get("namesake_group", 0) > 1:
        by_name[p["name"]].append(p)


def dstr(e):
    d = e["date"]
    return f"{d.get('era', '')}{d.get('era_year', '')}年{d.get('month', '')}月{d.get('day', '')}日"


items = []
for name in sorted(by_name, key=lambda n: -sum(q["n_events"] for q in by_name[n])):
    ps = sorted(by_name[name], key=lambda q: -q["n_events"])
    rows = []
    for q in ps:
        evs = sorted(ev_of[q["id"]], key=lambda t: (t[0]["juan"], t[0]["entry_id"]))
        show = evs if len(evs) <= 8 else evs[:4] + evs[-4:]
        rows.append({
            "id": q["id"], "class": q.get("disambig") or q.get("type"), "n_events": q["n_events"],
            "juans": [q["first_juan"], q["last_juan"]], "origin": q.get("origin", ""), "zi": q.get("zi", ""),
            "career": q.get("career", [])[:8], "note": (q.get("note") or "")[:200],
            "events": [{"entry_id": e["entry_id"], "juan": e["juan"], "date": dstr(e), "role": v["role"],
                        "as": v.get("as", ""), "title": v.get("title", ""), "action": v.get("action", ""),
                        "summary": e["summary"][:80]} for e, v in show],
            "n_events_shown": len(show),
        })
    items.append({"name": name, "persons": rows})

n = 0
for i in range(0, len(items), per_file):
    n += 1
    chunk = items[i:i + per_file]
    (OUT / f"in_{n:02d}.json").write_text(json.dumps(chunk, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"被拆分的姓名 {len(items)} 個，共 {sum(len(x['persons']) for x in items)} 號；分成 {n} 份 → {OUT}")
