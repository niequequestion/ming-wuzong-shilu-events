# -*- coding: utf-8 -*-
"""補標文件自檢（補標員交件前必跑）：python -I pipeline/s6_fixcheck.py NNN

複現 s6_check_coverage.py 的「逐名裁定」口徑：任務清單裡的每個候選名，必須滿足下列之一
  ① 該條補標對象的 skip_candidates 裡有這個名字（逐字一致；異體字形按合併程序的字形表歸一）；
  ② 該條補標對象標了 skip（整條說明不補），且沒有任何補標鍵；
  ③ 這個名字本身已被補掛（add_places／add_main／add_other 裡的同名），套用後回查即不再標出。
只給該條補了別的人、別的地，**不算**覆蓋其餘候選名——那樣這一卷會再派一輪。
同一條可以寫多個對象，各繫不同的事件（event 不同即可）；skip_candidates 寫在該條任一對象裡都算。
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import s5_merge as M  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ADD_KEYS = ("add_main", "add_other", "add_places", "persons_new", "remove_main", "remove_other", "remove_places", "remove_persons_new")
KIND = {"person_candidates": "人名", "place_candidates": "地名",
        "unknown_person_candidates": "未登記人名", "unknown_place_candidates": "未定位地名"}
PLACE_KINDS = ("地名", "未定位地名")


def main():
    nnn = sys.argv[1] if len(sys.argv) > 1 else ""
    if not nnn.isdigit():
        print(__doc__)
        sys.exit(2)
    n = int(nnn)
    tpath = ROOT / "data" / "review" / "fix_tasks" / f"juan_{nnn}.json"
    fpath = ROOT / "data" / "review" / "fixes" / f"juan_{nnn}.json"
    if not tpath.exists():
        print(f"卷 {n}：沒有任務清單（這一卷回查已乾淨），不必補標。")
        sys.exit(0)
    if not fpath.exists():
        print(f"卷 {n}：!! 補標文件 data/review/fixes/juan_{nnn}.json 還不存在。")
        sys.exit(1)
    task = json.loads(tpath.read_text(encoding="utf-8"))
    fixes = json.loads(fpath.read_text(encoding="utf-8")).get("fixes", [])

    def norm(s):
        return str(s).strip().translate(M.CHAR_FIX)

    def evkey(f):
        k = f.get("event", "all")
        if k in (None, "", "all", 0, "全部"):
            return "all"
        try:
            return int(k)
        except (TypeError, ValueError):
            return str(k)

    dup = [key for key, c in Counter((f.get("entry"), evkey(f)) for f in fixes if f.get("entry")).items() if c > 1]
    obj = {}
    for f in fixes:
        if f.get("entry"):
            obj.setdefault(f["entry"], []).append(f)      # 同一條可有多個對象（各繫不同事件），覆蓋按條合併計算

    no_obj, missing = [], []
    for e in task["entries"]:
        eid = e["entry_id"]
        fs = obj.get(eid)
        if not fs:
            no_obj.append(eid)
            continue
        skips = {norm(s) for f in fs for s in f.get("skip_candidates") or []}
        whole = any(bool(f.get("skip")) and not any(f.get(k) for k in ADD_KEYS) for f in fs)
        added_p = {norm(p.get("name")) for f in fs for k in ("add_main", "add_other") for p in f.get(k) or [] if isinstance(p, dict)}
        added_p |= {norm(p.get("name")) for f in fs for p in f.get("persons_new") or [] if isinstance(p, dict)}
        added_l = {M.norm_place(str(p)) for f in fs for p in f.get("add_places") or []}
        for key, label in KIND.items():
            for nm in e.get(key) or []:
                if whole or norm(nm) in skips:
                    continue
                covered = M.norm_place(str(nm)) in added_l if label in PLACE_KINDS else norm(nm) in added_p
                if covered:
                    continue
                near = [s for f in fs for s in (str(s).strip() for s in f.get("skip_candidates") or []) if s != nm and norm(s) == norm(nm)]
                missing.append((eid, label, nm, near[0] if near else ""))

    known = set()
    xfp, wfp = ROOT / "data" / "extracted" / f"juan_{nnn}.json", ROOT / "work" / f"juan_{nnn}.json"
    if xfp.exists() and wfp.exists():
        x = json.loads(xfp.read_text(encoding="utf-8"))
        known = {p["name"] for p in json.loads(wfp.read_text(encoding="utf-8")).get("known_persons", [])}
        known |= {p["name"] for r in x["entries"].values() for p in r.get("persons_new", [])}
    reg_all = {q.get("name") for f in fixes for q in f.get("persons_new") or [] if isinstance(q, dict)}   # 全卷任一對象登記即可
    bad = set()
    for f in fixes:
        for k in ("add_main", "add_other"):
            for p in f.get(k) or []:
                if isinstance(p, dict) and p.get("name") not in known and p.get("name") not in reg_all:
                    bad.add((f.get("entry"), p.get("name")))

    print(f"卷 {n} 補標自檢：任務 {task['n_entries']} 條，補標對象 {len(fixes)} 個")
    print("任務清單裡還沒有補標對象的條:", sorted(no_obj))
    print("未覆蓋的候選:", [(a, b, c) for a, b, c, _ in missing])
    for eid, label, nm, near in missing:
        if near:
            print(f"    {eid} {label}「{nm}」：skip_candidates 寫成了「{near}」，請改成任務清單裡的原字串")
    print("未登記的補掛人物:", sorted(bad))
    print("同一條同一事件出現多個對象:", sorted(dup))
    if no_obj or missing:
        print("  → 每個候選名都要處理：確屬漏掛／漏繫的用 add_* 補上；不補的把這個名字原樣寫進該條的 skip_candidates。")
        print("     有 add_* 的條，其餘不補的候選名同樣要逐個寫進同一個對象的 skip_candidates。")
    if bad:
        print("  → 補掛的人不在本卷詞表、也不在該卷已有的 persons_new 裡：在同一個補標對象裡補上 persons_new。")
    if dup:
        print("  → 同一條的同一個事件只保留一個對象，把增補合併進去；要補到該條別的事件，另寫一個對象並標明 event。")
    ok = not no_obj and not missing and not bad and not dup
    print("自檢通過" if ok else "自檢未通過")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
