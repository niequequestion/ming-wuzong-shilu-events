# -*- coding: utf-8 -*-
"""inspect_as2.py —— 臨時診斷（收尾核查用）：
① 姓名、別名、所記稱呼都不在該條原文裡的掛人（皇帝除外），附末字上下文與事件句；
② 卷三十一 WZ031-083、卷一百一十 WZ110-001、卷一百二十二 WZ122-001 的原文與事件（孝肅／孝貞）；
③ 卷七十九 WZ079-007 的抽取原稿與本卷詞表裡有無朱瞻基；
④ 朱厚照的履歷「保安衞指揮同知」出自哪一卷；
⑤ 陵名與所掛皇帝是否對應；
⑥ 后妃頭銜所指皇帝是否一致。
python -I work/inspect_as2.py → work/inspect_as2.txt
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
forms_of = {p["id"]: {p["name"]} | set(p.get("aliases") or []) for p in persons}
texts = {}
def txt(eid):
    if eid not in texts:
        texts[eid] = entries[eid]["text"].translate(M.CHAR_FIX)
    return texts[eid]

L = []
def dump(eid):
    L.append(f"----- {eid} -----")
    L.append(entries[eid]["text"])
    for e in events:
        if e["entry_id"] == eid:
            who = [(e["persons"][r]["role"], prec[r]["name"], e["persons"][r]) for r in e["persons"]]
            L.append(f"  事件{e['k']}：{e['summary']}")
            for role, nm, info in who:
                L.append(f"      {role} {nm} {M.json.dumps(info, ensure_ascii=False)}")

# ①
L.append("===== ① 姓名、別名、稱呼都不在原文（皇帝除外）=====")
n = 0
for e in events:
    text = txt(e["entry_id"])
    etext = text[e["span"][0]:e["span"][1]]
    for r in list(e["main"]) + list(e["other"]):
        p = prec[r]
        as_ = (e["persons"][r].get("as") or "").strip().translate(M.CHAR_FIX)
        if not as_ or as_ in text or p["name"] == "朱厚照":
            continue
        forms = {f.translate(M.CHAR_FIX) for f in forms_of[r]}
        if any(f in text for f in forms if len(f) >= 2):
            continue
        n += 1
        info = e["persons"][r]
        tail = p["name"][-1]
        ctx = [etext[max(0, m.start() - 6):m.end() + 4] for m in re.finditer(re.escape(tail), etext)][:3]
        L.append(f"{e['entry_id']}.{e['k']} {p['name']}〔{p['type']}〕as=「{as_}」title=「{info.get('title', '')}」action=「{info.get('action', '')}」")
        L.append(f"    末字「{tail}」上下文：{ctx}")
        L.append(f"    事件句：{etext[:300]}")
L.append(f"共 {n}")

# ②
L.append("")
L.append("===== ② 孝肅／孝貞 =====")
for eid in ("WZ031-083", "WZ110-001", "WZ122-001", "WZ163-029", "WZ163-041"):
    dump(eid)
for p in persons:
    if p["name"] in ("孝肅太皇太后", "孝貞太皇太后", "孝恭章皇后", "P002002"):
        L.append(M.json.dumps(p, ensure_ascii=False))
L.append("孝貞太皇太后 所在各條：")
for e in events:
    if any(prec[r]["name"] == "孝貞太皇太后" for r in e["persons"]):
        L.append(f"  {e['entry_id']}.{e['k']}｜{e['summary'][:50]}")
L.append("孝肅太皇太后 所在各條：")
for e in events:
    if any(prec[r]["name"] == "孝肅太皇太后" for r in e["persons"]):
        L.append(f"  {e['entry_id']}.{e['k']}｜{e['summary'][:50]}")

# ③
L.append("")
L.append("===== ③ 卷七十九 WZ079-007 抽取原稿 =====")
d = json.loads((ROOT / "data" / "extracted" / "juan_079.json").read_text(encoding="utf-8"))
rec = d["entries"].get("WZ079-007")
L.append(M.json.dumps(rec, ensure_ascii=False))
kp = d.get("known_persons")
if isinstance(kp, dict):
    hit = {k: v for k, v in kp.items() if "朱瞻基" in k or "宣宗" in k or "孝恭" in k or "景陵" in k}
else:
    hit = [x for x in (kp or []) if re.search("朱瞻基|宣宗|孝恭|景陵", M.json.dumps(x, ensure_ascii=False))]
L.append("本卷詞表相關：" + M.json.dumps(hit, ensure_ascii=False)[:1500])
L.append("卷七十九補標文件現有對象：" + M.json.dumps(json.loads((ROOT / "data" / "review" / "fixes" / "juan_079.json").read_text(encoding="utf-8")).get("fixes", [])[-2:], ensure_ascii=False)[:1200])

# ④
L.append("")
L.append("===== ④ 朱厚照的登記 =====")
for fp in sorted((ROOT / "data" / "extracted").glob("juan_*.json")):
    if fp.name.endswith(".status.json"):
        continue
    dd = json.loads(fp.read_text(encoding="utf-8"))
    for eid, r in dd.get("entries", {}).items():
        for pn in r.get("persons_new", []) or []:
            if pn.get("name", "").strip() in ("朱厚照", "厚照") or "保安新城" in M.json.dumps(pn, ensure_ascii=False):
                L.append(f"{fp.name} {eid} {M.json.dumps(pn, ensure_ascii=False)[:500]}")

# ⑤
L.append("")
L.append("===== ⑤ 陵名與所掛皇帝 =====")
TOMB = {"孝陵": "朱元璋", "長陵": "朱棣", "獻陵": "朱高熾", "景陵": "朱瞻基", "裕陵": "朱祁鎮", "茂陵": "朱見深",
        "泰陵": "朱祐樘", "顯陵": "朱祐杬", "康陵": "朱厚照"}
n = 0
for e in events:
    etext = txt(e["entry_id"])[e["span"][0]:e["span"][1]]
    owners = {TOMB[t] for t in TOMB if t in etext}
    emps = {prec[r]["name"] for r in e["persons"] if prec[r]["type"] == "皇帝"} - {"朱厚照", "朱厚熜"}
    if owners and emps and not (owners & emps):
        n += 1
        L.append(f"{e['entry_id']}.{e['k']} 陵={sorted(t for t in TOMB if t in etext)} 掛={sorted(emps)}｜{etext[:120]}")
L.append(f"共 {n}")
names_all = {p["name"] for p in persons}
L.append("人物表裡的皇帝：" + "、".join(sorted(p["name"] + f"({p['n_events']})" for p in persons if p["type"] == "皇帝")))

# ⑥
L.append("")
L.append("===== ⑥ 后妃頭銜所指皇帝 =====")
REFS = ["太祖", "成祖", "太宗", "仁宗", "宣宗", "英宗", "代宗", "景帝", "景泰", "憲宗", "孝宗", "武宗", "睿宗", "興獻", "興王"]
for p in persons:
    if p["type"] not in ("女性",) or not re.search(r"皇后$|太后$|^孝", p["name"]):
        continue
    c = collections.Counter()
    for e in events:
        v = e["persons"].get(p["id"])
        if v:
            t = (v.get("title") or "") + "｜" + (v.get("as") or "")
            refs = [x for x in REFS if x in t]
            c["/".join(refs) or "（未指明）"] += 1
    if len([k for k in c if k != "（未指明）"]) >= 2:
        L.append(f"{p['name']}：{dict(c)}")
(ROOT / "work" / "inspect_as2.txt").write_text("\n".join(L), encoding="utf-8")
print("ok", len(L))
