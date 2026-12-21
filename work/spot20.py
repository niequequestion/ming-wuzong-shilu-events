# -*- coding: utf-8 -*-
"""spot20.py —— 隨機抽 20 個事件，列出日期、類型、摘要、人物、地名與原條原文，供人工逐條對照。固定種子，可重現。
python -I work/spot20.py [種子] → work/spot20.txt"""
import json, random, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 20261221
persons = {p["id"]: p for p in json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))}
entries = {}
for line in (ROOT / "data" / "entries.jsonl").read_text(encoding="utf-8").splitlines():
    x = json.loads(line)
    entries[x["entry_id"]] = x
events = [json.loads(l) for l in (ROOT / "data" / "events.jsonl").read_text(encoding="utf-8").splitlines()]
ev_by = {}
for e in events:
    ev_by.setdefault(e["entry_id"], []).append(e)
sample = random.Random(seed).sample(events, 20)
L = [f"隨機抽樣：全書 {len(events):,} 個事件中抽 20 個（種子 {seed}）"]
for i, e in enumerate(sample, 1):
    x = entries[e["entry_id"]]
    d = e["date"]
    L.append(f"\n【{i}】{e['event_id']}  {d.get('era')}{d.get('era_year')}年{d.get('month')}月{d.get('ganzhi')}日"
             f"（儒略曆 {d.get('julian')}）｜類型 {e['type']}/{e.get('subtype')}｜標記 {e.get('flags') or ''}{' 皇帝' if e.get('emperor') else ''}")
    L.append(f"摘要：{e['summary']}")
    ms = [f"{persons[r]['name']}〔{v['title'] or ''}｜{v['as']}〕{v['action'] or ''}" for r, v in e["persons"].items() if v["role"] == "main"]
    ot = [f"{persons[r]['name']}〔{v['title'] or ''}｜{v['as']}〕" for r, v in e["persons"].items() if v["role"] == "other"]
    L.append("主體：" + "；".join(ms))
    L.append("次要：" + "；".join(ot[:30]) + (" …" if len(ot) > 30 else ""))
    L.append("地點：" + "、".join(e.get("place_names") or []))
    s = e.get("span")
    text = x["text"]
    if isinstance(s, list) and len(s) == 2 and isinstance(s[0], int):
        a, b = max(0, s[0] - 40), min(len(text), s[1] + 40)
        L.append(f"原文（本事件所佔句段，前後各帶 40 字；全條 {len(text)} 字，本段 {s[0]}–{s[1]}）：…{text[a:b]}…")
    else:
        L.append("原文：" + text[:600])
(ROOT / "work" / "spot20.txt").write_text("\n".join(L), encoding="utf-8")
print("ok", len(sample))
