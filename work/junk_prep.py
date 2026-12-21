# -*- coding: utf-8 -*-
"""junk_prep.py —— 為「人物表清洗覆核」準備輸入：python -I work/junk_prep.py [每份人數]

人物表裡混有三類問題人物：①詞語被登記成人物（「十七」「白金」「馬政」）；②人名截字（「王崇」←王崇慶、「于江」←漁于江口）；
③本名首字不是姓氏的可疑登記。本程序把可疑人物整理成材料（每人的事件、原文裡名字出現的上下文、同條裡包含該名字的更長人名／地名），
分份寫到 data/review/junk_review/in_NN.json，供覆核員逐人判斷。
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

per_file = int(sys.argv[1]) if len(sys.argv) > 1 else 60
OUT = ROOT / "data" / "review" / "junk_review"
OUT.mkdir(parents=True, exist_ok=True)

persons = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
events = [json.loads(l) for l in (ROOT / "data" / "events.jsonl").read_text(encoding="utf-8").splitlines()]
entries = {x["entry_id"]: x for x in M.load_jsonl(ROOT / "data" / "entries.jsonl")}
text_of = {k: x["text"].translate(M.CHAR_FIX) for k, x in entries.items()}
prec = {p["id"]: p for p in persons}
places = json.loads((ROOT / "data" / "places.json").read_text(encoding="utf-8"))
place_names = {q["name"] for q in places}
gaz = M.load_gazetteer()
inst_names = {i for e in events for i in e.get("institutions", [])}

linked = defaultdict(set)
ev_of = defaultdict(list)
for e in events:
    for r, v in e["persons"].items():
        linked[r].add(e["entry_id"])
        ev_of[r].append((e, v))
strs = set()
for p in persons:
    if not p.get("generic") and len(p["name"]) >= 2:
        strs.add(p["name"])
        strs.update(a for a in p.get("aliases", []) if len(a) >= 2)
strs_by_len = sorted(strs, key=len, reverse=True)
appear = defaultdict(set)
for eid, t in text_of.items():
    for s in strs_by_len:
        if s in t:
            appear[s].add(eid)

full_names = sorted({p["name"] for p in persons if not p.get("generic") and len(p["name"]) >= 3}, key=len, reverse=True)
place_like = sorted(place_names | set(gaz) | inst_names, key=len, reverse=True)

cand = set()
tdir = ROOT / "data" / "review" / "fix_tasks"
for fp in tdir.glob("juan_*.json"):
    t = json.loads(fp.read_text(encoding="utf-8"))
    for e in t["entries"]:
        cand.update(e.get("person_candidates", []))


def ctx(t, nm, width=22):
    out = []
    for m in re.finditer(re.escape(nm), t):
        out.append(t[max(0, m.start() - width):m.end() + width])
        if len(out) >= 2:
            break
    return out


items = []
for p in persons:
    nm = p["name"]
    if p.get("generic") or len(nm) < 2 or p.get("disambig"):
        continue
    a, l = len(appear[nm]), len(linked[p["id"]])
    is_cand = nm in cand
    if not is_cand and not (p["n_events"] <= 2 and a >= 3 and l * 3 <= a):
        continue
    evs = sorted(ev_of[p["id"]], key=lambda t: (t[0]["juan"], t[0]["entry_id"]))[:3]
    rows = []
    longer_p, longer_l = set(), set()
    for e, v in evs:
        t = text_of[e["entry_id"]]
        linked_names = {prec[r]["name"] for r in e["persons"]}
        for y in full_names:
            if nm != y and nm in y and y in t:
                longer_p.add(y + ("（同條已掛）" if y in linked_names else ""))
        for z in place_like:
            if nm != z and nm in z and z in t:
                longer_l.add(z)
        rows.append({"entry_id": e["entry_id"], "juan": e["juan"], "role": v["role"], "as": v.get("as", ""),
                     "title": v.get("title", ""), "summary": e["summary"][:60],
                     "ctx": [c.replace("\n", "") for c in ctx(t, v.get("as") or nm)]})
    items.append({"id": p["id"], "name": nm, "type": p.get("type"), "n_events": p["n_events"],
                  "appear_entries": a, "linked_entries": l, "sweep_candidate": is_cand,
                  "origin": p.get("origin", ""), "career": p.get("career", [])[:4], "note": (p.get("note") or "")[:120],
                  "events": rows,
                  "longer_person_names_in_text": sorted(longer_p)[:6],
                  "longer_place_or_inst_names_in_text": sorted(longer_l)[:6]})

items.sort(key=lambda x: (-x["sweep_candidate"], x["n_events"], -x["appear_entries"]))
n = 0
for i in range(0, len(items), per_file):
    n += 1
    (OUT / f"in_{n:02d}.json").write_text(json.dumps(items[i:i + per_file], ensure_ascii=False, indent=1), encoding="utf-8")
print(f"可疑人物 {len(items)} 人（其中回查候選 {sum(1 for x in items if x['sweep_candidate'])}）；分成 {n} 份 → {OUT}")
