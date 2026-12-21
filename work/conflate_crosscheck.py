# -*- coding: utf-8 -*-
"""conflate_crosscheck.py —— 同名併人覆核的結果裡，有沒有「另立的新號其實與表裡已有的同姓名同類別人物重複」：
python -I work/conflate_crosscheck.py → work/conflate_crosscheck.txt

覆核員只看輸入類別（如宦官）的事件；分出來的組若屬別的類別（勳臣），而人物表裡原本就有同姓名同類別的一號
（可能是同一人），就列出來供主控裁定。裁定寫進 person_overrides.json 的 conflate_redirect（併入已有的一號）。
"""
import collections
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "review" / "conflate_review"
persons = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
ov = json.loads((ROOT / "data" / "review" / "person_overrides.json").read_text(encoding="utf-8"))
redirect = {(r.get("name"), r.get("tag")) for r in ov.get("conflate_redirect") or []}
keep = {(r.get("name"), r.get("tag")) for r in ov.get("conflate_keep_separate") or []}   # 主控裁定確為另一人，不併
events = [json.loads(l) for l in (ROOT / "data" / "events.jsonl").read_text(encoding="utf-8").splitlines()]
evs_of = collections.defaultdict(list)
for e in events:
    for r in list(e["main"]) + list(e["other"]):
        evs_of[r].append(f"{e['entry_id']}.{e['k']}")
by = collections.defaultdict(list)
for p in persons:
    by[(p["name"], p["type"])].append(p)


def tag_of(label):
    return (label or "").split("，")[0].split("、")[0].split("（")[0][:10]


L, n = [], 0
for fp in sorted(D.glob("out_*.json")):
    for it in json.loads(fp.read_text(encoding="utf-8")):
        if it.get("verdict") != "mixed":
            continue
        for g in it["groups"][1:]:
            cls = g.get("class") or it["class"]
            if cls == it["class"]:
                continue
            others = [p for p in by.get((it["name"], cls), []) if not (p.get("note") or "").startswith("同名覆核")]
            tag = tag_of(g.get("label"))
            if others and (it["name"], tag) not in redirect and (it["name"], tag) not in keep:
                n += 1
                L.append(f"〔{fp.stem[-2:]}〕{it['name']}：輸入類別 {it['class']} → 組類別 {cls}｜{g.get('label', '')[:40]}｜事件 {len(g['evs'])}"
                         + ("｜已裁定併入" if (it["name"], tag) in redirect else ("｜已裁定不併" if (it["name"], tag) in keep else "｜!! 待裁定")))
                for p in others:
                    L.append(f"      表中已有 {p['id']}｜tag {p.get('tag')}｜事件 {p['n_events']}｜{(p.get('note') or '')[:60]}｜{evs_of[p['id']][:6]}")
L.insert(0, f"類別變動而表裡已有同姓名同類別人物：{n} 組")
(ROOT / "work" / "conflate_crosscheck.txt").write_text("\n".join(L), encoding="utf-8")
print(n)
