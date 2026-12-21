# -*- coding: utf-8 -*-
"""刷新待抽取各卷工作檔的人物詞表：python -I work/refresh_known.py [N …]

把全書已抽取各卷彙總的人物表中，本卷原文會出現的人（姓名或常用稱呼命中）注入該卷
work/juan_NNN.json 的 known_persons，讓抽取員沿用全書通行的名字與類型（避免同一人各卷
異名、異類）。不帶參數時處理全部 pending 卷；帶卷號時只處理指定卷（不改其他鍵）。
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import s3_worklist as S3  # noqa: E402  （取 is_generic、GENERIC_ALIAS_RE）


LABEL_NAMES = {"皇后", "皇太后", "太皇太后", "太后", "皇帝", "皇太子", "太子", "皇弟", "王妃", "親王"}
# 武宗朝兩宮的通行名（早期詞表曾把「太皇太后」誤配給已卒的孝肅周氏）：凡本卷原文提到即注入
STATIC_PERSONS = [
    {"name": "孝貞太皇太后", "aliases": ["太皇太后", "聖祖母皇太后", "聖祖母", "慈聖康壽太皇太后"], "type": "女性", "n": 99, "juan_range": [1, 197],
     "note": "憲宗皇后王氏；武宗朝太皇太后即此人（孝肅太皇太后周氏卒於弘治十七年，只有原文明稱孝肅時才掛她）"},
    {"name": "張皇后", "aliases": ["皇太后", "聖母皇太后", "聖母"], "type": "女性", "n": 99, "juan_range": [1, 197],
     "note": "孝宗皇后張氏；武宗朝皇太后即此人"},
]


def build_table():
    cnt, als, typ, rng = Counter(), {}, {}, {}
    for fp in sorted((ROOT / "data" / "extracted").glob("juan_*.json")):
        if fp.name.endswith(".status.json"):
            continue
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except ValueError:
            continue
        j = data.get("juan") or int(fp.stem.split("_")[1])
        for rec in data.get("entries", {}).values():
            for p in rec.get("persons_new", []):
                n = p.get("name")
                if n and not S3.is_generic(n) and n not in LABEL_NAMES and p.get("type"):
                    typ.setdefault(n, Counter())[p["type"]] += 1
            for ev in rec.get("events", []):
                for p in ev.get("main", []) + ev.get("other", []):
                    n = p.get("name")
                    if not n or S3.is_generic(n) or n in LABEL_NAMES:
                        continue
                    cnt[n] += 1
                    r = rng.setdefault(n, [j, j])
                    r[0], r[1] = min(r[0], j), max(r[1], j)
                    a = (p.get("as") or "").strip()
                    if a and a != n and 1 < len(a) <= 5 and n not in a and not S3.GENERIC_ALIAS_RE.search(a):
                        als.setdefault(n, Counter())[a] += 1
    table = {}
    for n, c in cnt.items():
        table[n] = {"name": n, "aliases": [a for a, _ in als.get(n, Counter()).most_common(3)],
                    "type": typ[n].most_common(1)[0][0] if typ.get(n) else "", "n": c, "juan_range": rng[n]}
    return table


def main():
    want = [int(a) for a in sys.argv[1:]]
    st = json.loads((ROOT / "work" / "batch_state.json").read_text(encoding="utf-8"))
    if not want:
        want = sorted(int(k) for k, v in st["volumes"].items() if v == "pending")
    if not want:
        print("沒有要刷新的卷")
        return
    text = {}
    with (ROOT / "data" / "entries.jsonl").open(encoding="utf-8") as fi:
        for line in fi:
            x = json.loads(line)
            if x["kind"] in ("dated", "undated", "preamble") and (want == [] or x["juan"] in want):
                text[x["juan"]] = text.get(x["juan"], "") + x["text"]
    table = build_table()
    for j in want:
        wfp = ROOT / "work" / f"juan_{j:03d}.json"
        if not wfp.exists() or j not in text:
            print(f"卷 {j}：沒有工作檔")
            continue
        w = json.loads(wfp.read_text(encoding="utf-8"))
        base = [p for p in (w.get("known_persons") or []) if "juan_range" not in p]   # 原始詞表；上次注入的條目捨去重算
        base = [p for p in base if p["name"] not in {s["name"] for s in STATIC_PERSONS}]          # 兩宮太后改用通行名
        for p in base:                             # 孝肅太皇太后的「聖祖母」等別名係誤配（指孝貞王氏），去掉
            if p["name"] == "孝肅太皇太后":
                p["aliases"] = [a for a in p.get("aliases", []) if not any(k in a for k in ("太皇太后", "聖祖母", "周氏"))]
        have = {p["name"] for p in base}
        t = text[j]
        cs = set(t)
        add = []
        for n, p in table.items():
            if n in have or n[0] not in cs:
                continue
            hit = n in t
            if not hit:
                hit = any(2 <= len(a) <= 5 and not S3.GENERIC_ALIAS_RE.search(a) and a not in table and a[0] in cs and a in t
                          for a in p["aliases"])
            if hit:
                add.append(p)
        add.sort(key=lambda p: -p["n"])
        for s in STATIC_PERSONS:
            if s["name"] not in have and s["name"] not in {p["name"] for p in add} and any(a in t for a in s["aliases"]):
                add.insert(0, dict(s))
        w["known_persons"] = base + add
        wfp.write_text(json.dumps(w, ensure_ascii=False, indent=0), encoding="utf-8")
        print(f"卷 {j}：詞表 {len(base)} → {len(base) + len(add)}（全書人物表 {len(table)} 人）")


if __name__ == "__main__":
    main()
