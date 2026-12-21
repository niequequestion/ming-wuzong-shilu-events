# -*- coding: utf-8 -*-
"""s4b_apply_fixes.py —— 把覆核補標結果套用到抽取結果，並重跑單卷校驗。

補標文件：data/review/fixes/juan_NNN.json（由覆核員撰寫，程序套用；抽取結果首次被改動前自動備份到 fixes/backup/）
{
 "juan": N,
 "fixes": [
   {"entry": "WZ001-026", "event": 1,                      # event：該條第幾個事件（從 1 起）；省略或 "all"＝該條全部事件
    "add_main":  [{"name": "…", "as": "…", "title": "…", "action": "…"}],
    "add_other": [ … ],
    "add_places": ["奉先殿", "奉慈殿"],
    "remove_main": ["應那卜堅參"], "remove_other": ["…"],          # 刪去掛錯的人物（按 name）
    "remove_places": ["…"], "remove_persons_new": ["應那卜堅參"],   # 刪去掛錯的地點、刪去登記錯的人
    "add_flags": ["no_person"],                                     # 給事件加標記（主體人物刪盡後須標 no_person）
    "persons_new": [{"name": "…", "type": "文官", "aliases": [], "origin": "", "zi": "", "career": [], "note": ""}],
    "note": "（可選）說明"},
   {"entry": "WZ001-036", "skip": "吳江為縣名，非人名"},                  # skip＝整條書面說明不補
   {"entry": "WZ002-098", "skip_candidates": ["南京"],
    "note": "「南京吏科」係官銜，地名不記"}                              # skip_candidates＝逐名說明不補（該條另有真補標時用）
 ]
}
用法：python -I pipeline/s4b_apply_fixes.py 1 2 3
"""
import sys
import json
import shutil
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import s4_check_juan as S4  # noqa: E402

C.setup_console()

PERSON_KEYS = ("name", "as", "title", "action")
NEW_KEYS = ("name", "type", "aliases", "origin", "zi", "career", "note")
NEW_DEFAULT = {"aliases": [], "origin": "", "zi": "", "career": [], "note": ""}


def apply(juan: int) -> bool:
    fp = C.REVIEW / "fixes" / f"juan_{juan:03d}.json"
    src = C.EXTRACTED / f"juan_{juan:03d}.json"
    if not fp.exists():
        print(f"卷 {juan}：沒有補標文件 {fp.name}")
        return False
    patch = json.loads(fp.read_text(encoding="utf-8"))
    data = json.loads(src.read_text(encoding="utf-8"))
    backup = C.REVIEW / "fixes" / "backup" / f"juan_{juan:03d}.json"
    if not backup.exists():
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, backup)
    st, problems, seen = Counter(), [], set()
    for fx in patch.get("fixes", []):
        eid = fx.get("entry")
        if not eid or eid not in data["entries"]:
            problems.append(f"補標文件指向不存在的條：{eid}")
            continue
        adds = any(fx.get(k) for k in ("add_main", "add_other", "add_places", "persons_new", "add_flags",
                                       "remove_main", "remove_other", "remove_places", "remove_persons_new"))
        evs = data["entries"][eid]["events"]
        k = fx.get("event", "all")
        if k in (None, "", "all", 0, "全部"):
            targets, key = evs, (eid, "all")
        else:
            try:
                ki = int(k)
            except (TypeError, ValueError):
                problems.append(f"{eid}：event 不是整數：{k!r}")
                continue
            if not 1 <= ki <= len(evs):
                problems.append(f"{eid}：event={ki} 超出範圍（該條共 {len(evs)} 個事件）")
                continue
            targets, key = [evs[ki - 1]], (eid, ki)
        if key in seen:                      # 同一條的同一個事件只能有一個對象；補到別的事件另寫對象
            problems.append(f"{eid}：event={k} 在補標文件中重複出現")
            continue
        seen.add(key)
        if (fx.get("skip") or fx.get("skip_candidates")) and not adds:   # 整條或逐名書面說明不補
            st["skip"] += 1
            continue
        rec = data["entries"][eid]
        for ev in targets:       # 先刪後補
            for key, slot in (("remove_main", "main"), ("remove_other", "other")):
                rm = {str(n).strip() for n in fx.get(key, []) or []}
                if rm:
                    before = len(ev.get(slot, []))
                    ev[slot] = [q for q in ev.get(slot, []) if q.get("name", "").strip() not in rm]
                    st["removed"] += before - len(ev[slot])
            rmk = {str(n).strip() for n in fx.get("remove_places", []) or []}
            if rmk:
                ev["places"] = [q for q in ev.get("places", []) if q not in rmk]
            present = {q.get("name", "").strip() for q in ev.get("main", []) + ev.get("other", [])}
            for key, slot in (("add_main", "main"), ("add_other", "other")):
                for p in fx.get(key, []) or []:
                    p = {kk: (p.get(kk) or "") for kk in PERSON_KEYS}
                    nm = p["name"].strip()
                    if not nm:
                        continue
                    if nm in present:
                        st["already"] += 1
                        continue
                    present.add(nm)
                    ev.setdefault(slot, []).append(p)
                    st["person"] += 1
                    if nm == "朱厚照":       # 皇帝列為人物時，同時標 emperor
                        ev["emperor"] = True
                    if slot == "main":
                        ev["flags"] = [f for f in ev.get("flags", []) if f != "no_person"]
            for nm in fx.get("add_places", []) or []:
                nm = str(nm).strip()
                if nm and nm not in ev.get("places", []):
                    ev.setdefault("places", []).append(nm)
                    st["place"] += 1
            for fl in fx.get("add_flags", []) or []:      # 刪去主體人物後事件已無具名主體 → 標 no_person
                if fl not in ev.get("flags", []):
                    ev.setdefault("flags", []).append(fl)
        rmn = {str(n).strip() for n in fx.get("remove_persons_new", []) or []}
        if rmn:
            rec["persons_new"] = [q for q in rec.get("persons_new", []) if q.get("name", "").strip() not in rmn]
        have = {q.get("name") for q in rec.get("persons_new", [])}
        for pn in fx.get("persons_new", []) or []:
            nm = (pn.get("name") or "").strip()
            if not nm or nm in have:
                continue
            have.add(nm)
            rec.setdefault("persons_new", []).append({kk: (pn.get(kk) if pn.get(kk) is not None else NEW_DEFAULT[kk]) for kk in NEW_KEYS})
            st["new"] += 1
    src.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for pr in problems:
        print("補標文件問題：" + pr)
    ok, probs, _ = S4.check(juan)
    print(f"卷 {juan} 補標：補人物 {st['person']}、補地名 {st['place']}、新登記 {st['new']}、"
          f"刪錯掛 {st['removed']}、已有 {st['already']}、書面說明不補 {st['skip']}、涉及條 {len({e for e, _ in seen})} → 單卷校驗 {'PASS' if ok else 'FAIL'}")
    return ok and not problems


def main():
    want = [int(a) for a in sys.argv[1:]]
    if not want:
        print(__doc__)
        return
    r = [apply(j) for j in want]
    sys.exit(0 if all(r) else 1)


if __name__ == "__main__":
    main()
