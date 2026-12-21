# -*- coding: utf-8 -*-
"""兩宮太后正名：python -I work/fix_empress.py scan | apply [N …]

正德朝的太皇太后是憲宗皇后王氏（孝貞，正德五年上徽號慈聖康壽）；孝肅太皇太后周氏卒於弘治十七年。
抽取與詞表曾把原文只稱「太皇太后」「聖祖母」的人物掛到「孝肅太皇太后」，又因「周氏」是其別名，
把若干泛稱的周氏婦女也併了進去。本程序逐卷找出這類事件：
  · 原文無「孝肅」二字而掛了孝肅太皇太后、稱呼含「太皇太后」→ 改掛「孝貞太皇太后」；
  · 稱呼是「周氏」「周太后」等泛稱 → 改為該卷自己的泛稱人物（登記 persons_new）。
更正寫進各卷補標文件（同一條已有對象時合併進去）；只處理指定的卷（默認為已 clean 的卷）。
"""
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
NEW = {"name": "孝貞太皇太后", "type": "女性", "aliases": ["太皇太后", "聖祖母皇太后", "慈聖康壽太皇太后"], "origin": "", "zi": "", "career": [],
       "note": "憲宗皇后王氏，武宗朝為太皇太后（正德五年上徽號慈聖康壽）；原文多只稱「太皇太后」「聖祖母」。孝肅太皇太后周氏卒於弘治十七年，正德間太皇太后非其人"}
ADD_KEYS = ("add_main", "add_other", "add_places", "persons_new", "remove_main", "remove_other", "remove_places", "remove_persons_new")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "scan"
    st = json.loads((ROOT / "work" / "batch_state.json").read_text(encoding="utf-8"))
    vols = [int(a) for a in sys.argv[2:]] or sorted(int(k) for k, v in st["volumes"].items() if v in ("clean", "extracted"))   # 不碰在跑的卷
    rows = {}
    with (ROOT / "data" / "entries.jsonl").open(encoding="utf-8") as fi:
        for line in fi:
            x = json.loads(line)
            rows[x["entry_id"]] = x["text"]
    touched, report = [], []
    for j in vols:
        xf = ROOT / "data" / "extracted" / f"juan_{j:03d}.json"
        if not xf.exists():
            continue
        data = json.loads(xf.read_text(encoding="utf-8"))
        w = json.loads((ROOT / "work" / f"juan_{j:03d}.json").read_text(encoding="utf-8"))
        known = {p["name"] for p in w.get("known_persons", [])} | {p["name"] for r in data["entries"].values() for p in r.get("persons_new", [])}
        found = {}          # eid → [(k, slot, person)]
        for eid, rec in data["entries"].items():
            for k, ev in enumerate(rec["events"], 1):
                t = rows.get(eid, "")
                for slot in ("main", "other"):
                    for p in ev.get(slot, []):
                        # 忌辰是身後之祭，正德間只能是弘治十七年已崩的孝肅（卷一一〇、一二二「太皇太后忌辰…祭裕陵」）；卷二 WZ002-018、卷三十一 WZ031-083 另有裁定
                        if p.get("name") == "孝肅太皇太后" and "孝肅" not in t and "忌辰" not in t and eid not in ("WZ002-018", "WZ031-083"):
                            found.setdefault(eid, []).append((k, slot, p))
        if not found:
            continue
        report.append(f"卷 {j}：{sum(len(v) for v in found.values())} 處／{len(found)} 條")
        if mode != "apply":
            continue
        ff = ROOT / "data" / "review" / "fixes" / f"juan_{j:03d}.json"
        doc = json.loads(ff.read_text(encoding="utf-8")) if ff.exists() else {"juan": j, "fixes": []}
        obj = {f["entry"]: f for f in doc["fixes"] if f.get("entry")}
        for eid, items in found.items():
            ks = {k for k, _, _ in items}
            f = obj.get(eid)
            if f is None:
                f = {"entry": eid}
                doc["fixes"].append(f)
                obj[eid] = f
            if len(ks) > 1 or (f.get("event") not in (None, "all", 0, "全部") and f.get("event") != items[0][0]) \
                    or f.get("skip") or (f.get("skip_candidates") and not any(f.get(q) for q in ADD_KEYS)):
                report.append(f"  !! {eid} 條內多個事件或已有不相容的補標對象，須人工處理")
                continue
            f.setdefault("event", items[0][0])
            for k, slot, p in items:
                f.setdefault("remove_main", [])
                f.setdefault("remove_other", [])
                if "孝肅太皇太后" not in f["remove_" + slot]:
                    f["remove_" + slot].append("孝肅太皇太后")
                as_, title, action = (p.get("as") or "").strip(), (p.get("title") or "").strip(), p.get("action") or ""
                if "太皇太后" in as_ or "太皇太后" in title:
                    nm, pn = NEW["name"], NEW
                    if not title:
                        title = "太皇太后（憲宗皇后王氏）"
                else:
                    nm, pn = (as_ or p["name"]), {"name": (as_ or p["name"]), "type": "女性", "aliases": [], "origin": "", "zi": "", "career": [],
                                                  "note": f"{title or '泛稱婦女'}；泛稱人物，非孝肅太皇太后周氏"}
                lst = f.setdefault("add_" + slot, [])
                if not any(q.get("name") == nm and q.get("as") == as_ for q in lst):
                    lst.append({"name": nm, "as": as_, "title": title, "action": action})
                if nm not in known:
                    f.setdefault("persons_new", [])
                    if not any(q.get("name") == nm for q in f["persons_new"]):
                        f["persons_new"].append(dict(pn))
                    known.add(nm)
            f["note"] = ((f.get("note") or "").rstrip("。") + "；" if f.get("note") else "") + \
                "兩宮太后正名：原文未稱孝肅，正德間太皇太后為憲宗皇后王氏，改掛孝貞太皇太后" if "正名" not in (f.get("note") or "") else f.get("note")
        ff.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        touched.append(j)
    print("\n".join(report) or "沒有發現錯掛")
    if mode == "apply" and touched:
        env = {**__import__("os").environ, "SHILU_UTF8": "1", "PYTHONIOENCODING": "utf-8"}
        with open(ROOT / "work" / "b_s4b.log", "w", encoding="utf-8") as fo:
            r = subprocess.run([sys.executable, "-I", "pipeline/s4b_apply_fixes.py", *[str(j) for j in touched]], cwd=ROOT, stdout=fo, stderr=subprocess.STDOUT, env=env)
        bad = []
        for j in touched:
            subprocess.run([sys.executable, "-I", "pipeline/s4_check_juan.py", f"{j:03d}"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
            sf = ROOT / "data" / "extracted" / f"juan_{j:03d}.status.json"
            if not (sf.exists() and json.loads(sf.read_text(encoding="utf-8")).get("pass")):
                bad.append(j)
        print(f"已套用 {len(touched)} 卷；單卷校驗不過：{bad}")
        if bad:
            sys.exit(1)


if __name__ == "__main__":
    main()
