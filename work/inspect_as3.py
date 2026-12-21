# -*- coding: utf-8 -*-
"""inspect_as3.py —— 臨時診斷：
① 先帝（皇帝型與以諡號廟號為名者）在人物表裡各有哪些條目；
② 朱壽：哪些事件以朱壽掛在皇帝名下、合併日誌與人工裁定怎麼說；
③ 卷七十二 吳江、王錦、狄公唐、楊繼宗 出自哪一條；
④ 人物別名裡的垃圾（帶標點、含「曰」「旨」等）。
python -I work/inspect_as3.py → work/inspect_as3.txt
"""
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
ov = json.loads((ROOT / "data" / "review" / "person_overrides.json").read_text(encoding="utf-8"))
L = []

L.append("===== ① 先帝條目 =====")
EMP = re.compile(r"太祖|成祖|太宗|仁祖|懿祖|熙祖|德祖|仁宗|宣宗|英宗|憲宗|孝宗|武宗|景帝|景皇帝|興獻|獻皇帝|睿皇帝|"
                 r"^朱元璋$|^朱棣$|^朱高熾$|^朱瞻基$|^朱祁鎮$|^朱祁鈺$|^朱見深$|^朱祐樘$|^朱祐杬$|^朱厚熜$|^朱厚照$|^朱標$|皇帝$")
for p in persons:
    if p["type"] == "皇帝" or EMP.search(p["name"]):
        L.append(f"{p['id']} {p['display']}〔{p['type']}〕事件 {p['n_events']} 卷 {p['first_juan']}–{p['last_juan']}｜別名：{'、'.join(p['aliases'][:10])}｜{(p['note'] or '')[:60]}")

L.append("")
L.append("===== ② 朱壽 =====")
for e in events:
    for r, v in e["persons"].items():
        if v.get("as") and "朱壽" in v["as"]:
            L.append(f"{e['entry_id']}.{e['k']} 卷{e['juan']} {prec[r]['display']} as=「{v['as']}」title=「{v['title']}」action=「{v['action']}」｜{e['summary'][:60]}")
ml = json.loads((ROOT / "data" / "review" / "person_merges.json").read_text(encoding="utf-8"))
for z in ml:
    if "朱壽" in M.json.dumps(z, ensure_ascii=False):
        L.append("合併日誌：" + M.json.dumps(z, ensure_ascii=False)[:300])
for key, val in ov.items():
    s = M.json.dumps(val, ensure_ascii=False)
    if "朱壽" in s:
        L.append(f"人工裁定 {key}：" + s[:600])
for fp in sorted((ROOT / "data" / "extracted").glob("juan_*.json")):
    if fp.name.endswith(".status.json"):
        continue
    dd = json.loads(fp.read_text(encoding="utf-8"))
    for eid, r in dd.get("entries", {}).items():
        for ev in r.get("events", []):
            for role in ("main", "other"):
                for pn in ev.get(role, []) or []:
                    if pn.get("name") == "朱壽" or (pn.get("as") or "").strip() == "朱壽":
                        L.append(f"抽取原稿 {fp.name} {eid} {role} {M.json.dumps(pn, ensure_ascii=False)}｜{ev['summary'][:40]}")

L.append("")
L.append("===== ③ 卷七十二 吳江 王錦 狄公唐 楊繼宗 =====")
for eid in sorted(entries):
    if eid.startswith("WZ072-"):
        t = entries[eid]["text"]
        if any(n in t for n in ("吳江", "王錦", "狄公唐", "楊繼宗")):
            i = min(t.find(n) for n in ("吳江", "王錦", "狄公唐", "楊繼宗") if n in t)
            L.append(f"{eid}：…{t[max(0, i - 120):i + 160]}…")

L.append("")
L.append("===== ④ 帶標點的別名 =====")
n = 0
for p in persons:
    bad = [a for a in p["aliases"] if re.search(r"[、，,（）()〔〕「」；;：:　 ]", a) or a.endswith(("曰", "旨", "云")) or len(a) > 8]
    if bad:
        n += len(bad)
        L.append(f"{p['display']}：{'、'.join(bad)}")
L.append(f"共 {n}")
(ROOT / "work" / "inspect_as3.txt").write_text("\n".join(L), encoding="utf-8")
print("ok", len(L))
