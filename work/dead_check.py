# -*- coding: utf-8 -*-
"""dead_check.py —— 核查「已卒人物事後仍掛」：python -I work/dead_check.py

同一人物（尤其是以爵號稱呼的親王、勳臣）已有卒／薨條，之後的卷卻仍以該爵號把事件掛到他名下，
多半是襲封的新一代被掛到了舊人身上。規則：先找出每個人物的卒年（事件裡 action=卒 且摘要含「卒」「薨」，
或人物表的 note 裡記了卒），再列出卒後 60 日以後仍掛著他、且動作不是追贈／賜祭葬／諡／追封的事件。
輸出 work/dead_check.txt。
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
P = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
E = [json.loads(l) for l in (ROOT / "data" / "events.jsonl").read_text(encoding="utf-8").splitlines()]
prec = {p["id"]: p for p in P}
ev_of = {}
for e in E:
    for r, v in e["persons"].items():
        ev_of.setdefault(r, []).append((e, v))
POST = ("贈", "諡", "祭", "葬", "追", "賜", "祀", "錄", "蔭", "建", "立", "改", "議", "提及", "卒")
out = []
n_flag = 0
for p in P:
    if p.get("generic"):
        continue
    evs = ev_of.get(p["id"], [])
    death = None
    for e, v in evs:
        if v.get("action") == "卒" and ("卒" in e["summary"] or "薨" in e["summary"]) and v["role"] == "main":
            if death is None or e["date"]["jdn"] > death["date"]["jdn"]:
                death = e
    if death is None:
        continue
    dj = death["date"]["jdn"]
    later = []
    for e, v in evs:
        if e["date"]["jdn"] >= dj + 60 and e["event_id"] != death["event_id"]:
            s = e["summary"]
            if any(k in s for k in ("追封", "追贈", "追諡", "賜祭", "祭葬", "諡曰", "諡", "贈", "錄", "蔭", "祀", "陪祀", "配享", "神主", "墳", "墓", "陵")):
                continue
            if v.get("action") in ("提及", "卒", "贈", "諡", "祭", "賜", "賞") and v["role"] != "main":
                continue
            later.append((e["juan"], e["entry_id"], e["date"].get("era", "") + str(e["date"].get("era_year", "")) + "年" + str(e["date"].get("month", "")) + "月",
                          v["role"], v.get("as", ""), v.get("title", ""), s[:60]))
    if later:
        n_flag += 1
        d = death["date"]
        out.append(f"{p['id']} {p['name']}〔{p.get('type')}〕 卒於 卷{death['juan']} {d.get('era', '')}{d.get('era_year', '')}年{d.get('month', '')}月（{death['summary'][:40]}）→ 之後仍掛 {len(later)} 件：")
        for row in later[:6]:
            out.append("     " + " | ".join(str(x) for x in row))
(ROOT / "work" / "dead_check.txt").write_text(f"卒後仍掛的人物 {n_flag} 人\n" + "\n".join(out), encoding="utf-8")
print(f"卒後仍掛的人物 {n_flag} 人 → work/dead_check.txt")
