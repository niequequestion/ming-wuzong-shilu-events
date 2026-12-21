# -*- coding: utf-8 -*-
"""apply_reviews.py —— 把覆核員的裁定併入人工裁定文件：python -I work/apply_reviews.py [--dry]

讀 data/review/namesake_review/out_NN.json（同名錯拆：verdict=same → merge_class）與
data/review/junk_review/out_NN.json（可疑人物：delete → delete；rename → rename），
更新 data/review/person_overrides.json（保留已有的手工裁定；同名鍵以覆核裁定覆蓋並提示）。
拿不準（unsure）的不動，列印出來留待主控處理。
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
dry = "--dry" in sys.argv
OV = ROOT / "data" / "review" / "person_overrides.json"
ov = json.loads(OV.read_text(encoding="utf-8"))
P = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
classes_of = {}
for p in P:
    if not p.get("generic"):
        classes_of.setdefault(p["name"], set()).add(p.get("disambig") or p.get("type"))

n_mc = n_del = n_ren = 0
unsure, warn = [], []
d = ROOT / "data" / "review" / "namesake_review"
for fp in sorted(d.glob("out_*.json")):
    for it in json.loads(fp.read_text(encoding="utf-8")):
        name = it["name"]
        for r in it.get("ruling") or []:
            if r.get("verdict") == "same":
                into = r.get("into")
                cls = r.get("class")
                if into not in classes_of.get(name, set()) or cls not in classes_of.get(name, set()):
                    warn.append(f"同名拆分 {name}：{cls}→{into} 的類別不在人物表裡（{sorted(classes_of.get(name, []))}），未採納")
                    continue
                if into == cls:
                    continue
                ov.setdefault("merge_class", {}).setdefault(name, {})[cls] = into
                n_mc += 1
            elif r.get("verdict") == "unsure":
                unsure.append(f"同名拆分 {name}／{r.get('class')}：{r.get('note', '')}")

d = ROOT / "data" / "review" / "junk_review"
dels, rens = [], {}
for fp in sorted(d.glob("out_*.json")):
    for r in json.loads(fp.read_text(encoding="utf-8")):
        nm, v = r.get("name"), r.get("verdict")
        if v == "delete":
            dels.append(nm)
        elif v == "rename":
            if r.get("to") and r["to"] != nm:
                rens[nm] = r["to"]
            else:
                warn.append(f"可疑人物 {nm}：rename 沒有給出 to，未採納")
        elif v == "unsure":
            unsure.append(f"可疑人物 {nm}：{r.get('note', '')}")
for nm, to in rens.items():
    if nm in dels:
        warn.append(f"{nm} 既是改名又是刪除，按改名處理")
        dels.remove(nm)
    if to in dels:
        warn.append(f"{nm} 改名到 {to}，而 {to} 被判刪除：未採納改名")
        continue
    if to in rens:                       # 鏈式改名：直接指向最終名字
        rens[nm] = rens[to]
    ov.setdefault("rename", {})[nm] = to
    n_ren += 1
existing = set(ov.setdefault("delete", []))
for nm in dels:
    if nm in ov.get("rename", {}):
        warn.append(f"{nm} 既在 rename 又被判刪除：按刪除處理")
        ov["rename"].pop(nm, None)
    if nm not in existing:
        ov["delete"].append(nm)
        n_del += 1

print(f"同名錯拆合併 {n_mc} 類；刪誤登記 {n_del}；改名併入 {n_ren}")
for w in warn:
    print("!", w)
print(f"拿不準 {len(unsure)} 處：")
for u in unsure:
    print("  ", u)
if not dry:
    OV.write_text(json.dumps(ov, ensure_ascii=False, indent=1), encoding="utf-8")
    print("已寫入 person_overrides.json：", {k: (len(v) if hasattr(v, "__len__") and not isinstance(v, str) else v)
                                          for k, v in ov.items() if k != "說明"})
