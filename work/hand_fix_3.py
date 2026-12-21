# -*- coding: utf-8 -*-
"""hand_fix_3.py —— 主控手改三卷補標文件（卷三十一、七十二、七十九）：只增補或改正指定對象，其餘不動。
python -I work/hand_fix_3.py → work/hand_fix_3.txt（改了什麼）
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
FX = ROOT / "data" / "review" / "fixes"
L = []


def load(j):
    fp = FX / f"juan_{j:03d}.json"
    s = fp.read_text(encoding="utf-8")
    return json.loads(s), s.endswith("\n")


def save(j, d, nl):
    (FX / f"juan_{j:03d}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + ("\n" if nl else ""), encoding="utf-8")


def has_fix(d, eid):
    return any(f.get("entry") == eid for f in d["fixes"])


# ── 卷七十九 WZ079-007：孝恭章皇后忌辰、祭景陵 ──────────────────────────────
d, nl = load(79)
if has_fix(d, "WZ079-007"):
    L.append("卷七十九：WZ079-007 已有對象，未改")
else:
    wl = json.loads((ROOT / "work" / "juan_079.json").read_text(encoding="utf-8"))
    known = "朱瞻基" in json.dumps(wl.get("known_persons"), ensure_ascii=False)
    obj = {
        "entry": "WZ079-007", "event": 1,
        "remove_other": ["朱見深", "孝恭章皇后"],
        "add_other": [
            {"name": "孝恭章皇后", "as": "孝恭章皇后", "title": "宣宗章皇帝之后孫氏", "action": "提及"},
            {"name": "朱瞻基", "as": "景陵", "title": "宣宗章皇帝（葬景陵）", "action": "提及"},
        ],
        "note": "主控覆核：景陵為宣宗陵寢，孝恭章皇后為宣宗之后；原掛朱見深（憲宗，葬茂陵）、頭銜「憲宗純皇帝之后」係誤認，據實改掛宣宗並正頭銜",
    }
    if not known:
        obj["persons_new"] = [{"name": "朱瞻基", "type": "皇帝", "aliases": [], "origin": "", "zi": "", "career": [],
                               "note": "宣宗章皇帝朱瞻基，葬景陵"}]
    d["fixes"].append(obj)
    save(79, d, nl)
    L.append(f"卷七十九：增補 WZ079-007（本卷詞表{'已' if known else '未'}收朱瞻基）：" + json.dumps(obj, ensure_ascii=False))

# ── 卷七十二 WZ072-005：撤去同卷第十條才出現的四個人、三個地名 ────────────────
d, nl = load(72)
if has_fix(d, "WZ072-005"):
    L.append("卷七十二：WZ072-005 已有對象，未改")
else:
    obj = {
        "entry": "WZ072-005", "event": 1,
        "remove_main": ["吳江", "王錦", "狄公唐", "楊繼宗"],
        "remove_places": ["青州府", "平度州", "安丘縣"],
        "note": "主控覆核：本條原文只說「山東鎮巡官奏盜賊猖獗……仍責各該軍衛有司、廵捕官俱白衣領職」；吳江、王錦、狄公唐、楊繼宗及青州等府、平度、安丘等州縣皆見於同卷第十條（余慶等奏），本條並無其名，不應掛入",
    }
    d["fixes"].append(obj)
    save(72, d, nl)
    L.append("卷七十二：增補 WZ072-005：" + json.dumps(obj, ensure_ascii=False))

# ── 卷三十一 WZ031-083：周太后頭銜改正 ───────────────────────────────────
d, nl = load(31)
hit = [f for f in d["fixes"] if f.get("entry") == "WZ031-083"]
obj = hit[-1]
old = json.dumps(obj.get("add_other"), ensure_ascii=False)
obj["add_other"] = [{
    "name": "孝肅太皇太后", "as": "周太后",
    "title": "太皇太后（英宗貴妃周氏，憲宗生母，弘治間為太皇太后，諡孝肅；原文稱周太后；此追敘弘治末事）",
    "action": "被訛傳鄭金蓮居其宮、為太子生母",
}]
obj["note"] = ("武成中衛係衛所番號（鄭旺隸籍），非事件發生地；事件發生在京師，東安門已記；主控覆核：「在周太后宮」之周太后即英宗貴妃、"
               "憲宗生母周氏（孝肅太皇太后，弘治十七年已崩），此追敘弘治末事；人無誤，原文稱周太后，稱呼與身份據實改記（前記「憲宗皇后周氏」有誤，更正）")
save(31, d, nl)
L.append("卷三十一 WZ031-083：舊 add_other " + old)
L.append("                  新 add_other " + json.dumps(obj["add_other"], ensure_ascii=False))
(ROOT / "work" / "hand_fix_3.txt").write_text("\n".join(L), encoding="utf-8")
print("ok")
