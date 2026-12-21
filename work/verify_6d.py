# -*- coding: utf-8 -*-
"""verify_6d.py —— 收尾核查：逐項核對本輪改動在合併結果裡是否生效。→ work/verify_6d.txt"""
import collections
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import s5_merge as M  # noqa: E402

persons = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
events = M.load_jsonl(ROOT / "data" / "events.jsonl")
entries = {x["entry_id"]: x for x in M.load_jsonl(ROOT / "data" / "entries.jsonl")}
prec = {p["id"]: p for p in persons}
L = []


def show(eid):
    for e in events:
        if e["entry_id"] == eid:
            L.append(f"{eid}.{e['k']} 地點={e['place_names']} flags={e['flags']} emperor={e['emperor']}")
            for r, v in e["persons"].items():
                L.append(f"    {v['role']} {prec[r]['display']} as=「{v['as']}」title=「{v['title']}」action=「{v['action']}」")


L.append("===== ① 朱壽 =====")
for p in persons:
    if p["name"] in ("朱壽", "朱厚照"):
        L.append(f"{p['id']} {p['display']}〔{p['type']}〕事件 {p['n_events']}（主 {p['n_main']}／次 {p['n_other']}）卷 {p['first_juan']}–{p['last_juan']}｜別名：{'、'.join(p['aliases'])}｜履歷：{'；'.join(p['career'])[:80]}｜{p['note'][:120]}")
for e in events:
    for r, v in e["persons"].items():
        if prec[r]["name"] in ("朱壽",) or "朱壽" in (v.get("as") or ""):
            L.append(f"  {e['entry_id']}.{e['k']} 卷{e['juan']} {prec[r]['display']} as=「{v['as']}」｜{e['summary'][:40]}｜emperor={e['emperor']}")

L.append("")
L.append("===== ② 皇帝 =====")
for p in persons:
    if p["type"] == "皇帝":
        L.append(f"{p['id']} {p['display']} 事件 {p['n_events']} 卷 {p['first_juan']}–{p['last_juan']}｜別名：{'、'.join(p['aliases'][:12])}")

L.append("")
L.append("===== ③ 孝肅／孝貞 =====")
for p in persons:
    if "太皇太后" in p["name"]:
        L.append(f"{p['id']} {p['display']} 事件 {p['n_events']} 卷 {p['first_juan']}–{p['last_juan']}")
show("WZ110-001")
show("WZ122-001")
show("WZ031-083")

L.append("")
L.append("===== ④ 卷七十九、卷七十二 =====")
show("WZ079-007")
show("WZ072-005")

L.append("")
L.append("===== ⑤ 神祇 =====")
deity_ev = collections.defaultdict(list)
for e in events:
    for r in e["persons"]:
        if prec[r]["type"] == "神祇":
            deity_ev[r].append(f"{e['entry_id']}.{e['k']}")
for r, evs in deity_ev.items():
    L.append(f"{prec[r]['name']}：{len(evs)}｜{'、'.join(evs)}")

L.append("")
L.append("===== ⑥ 稱呼不在原文的殘留 =====")
n = 0
cnt = collections.Counter()
for e in events:
    text = entries[e["entry_id"]]["text"].translate(M.CHAR_FIX)
    for r, v in e["persons"].items():
        a = (v.get("as") or "").strip().translate(M.CHAR_FIX)
        if a and a not in text:
            n += 1
            cnt[(prec[r]["name"], a)] += 1
L.append(f"{n} 處：{'；'.join(f'{k[0]}「{k[1]}」×{m}' for k, m in cnt.most_common(20))}")
bad = [(p["display"], a) for p in persons for a in p["aliases"] if re.search(r"[、，,（）()〔〕；;：:「」]", a)]
L.append(f"帶標點的別名：{len(bad)}｜{bad[:10]}")
L.append("神祇類以外、名稱像神祇者：" + "；".join(f"{p['display']}〔{p['type']}〕" for p in persons if p["type"] != "神祇" and re.search(r"之神$|等神$", p["name"])))

L.append("")
L.append("===== ⑦ 陜巴（卒後仍掛）=====")
for p in persons:
    if p["name"] == "陜巴":
        L.append(f"{p['id']} {p['display']} 事件 {p['n_events']} 卷 {p['first_juan']}–{p['last_juan']}｜{p['note'][:100]}")
for e in events:
    if any(prec[r]["name"] == "陜巴" for r in e["persons"]):
        t = entries[e["entry_id"]]["text"].translate(M.CHAR_FIX)
        L.append(f"{e['entry_id']}.{e['k']} 卷{e['juan']}｜{e['summary'][:60]}｜{[e['persons'][r] for r in e['persons'] if prec[r]['name'] == '陜巴'][0]['as']}｜原文：{t[:150]}")
L.append("")
L.append("===== ⑧ 別名殘留抽查 =====")
bad = [(p["display"], a) for p in persons for a in p["aliases"] if re.search(r"(母|妻|媳|婦|氏|府|陵|宮|廟|殿|司|監|衛|倉|庫|[公侯伯])$", a)]
L.append(f"以親屬稱謂、藩府陵寢、衙門、爵位結尾的別名：{len(bad)}｜{bad[:15]}")
L.append("事件數最多的 12 人：" + "；".join(f"{p['display']}（{p['n_events']}，別名 {'、'.join(p['aliases'][:8])}）" for p in sorted(persons, key=lambda q: -q["n_events"])[:12]))
(ROOT / "work" / "verify_6d.txt").write_text("\n".join(L), encoding="utf-8")
print("ok", n, len(bad))
