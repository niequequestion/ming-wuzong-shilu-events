# -*- coding: utf-8 -*-
"""s4_check_juan.py —— 單卷抽取結果的程序化校驗（子代理自檢用，也是後續合併的準入條件）。

用法：python -I pipeline/s4_check_juan.py 3        校驗第 3 卷
校驗內容：
  ① 檔案與結構：JSON 合法；卷號相符；鍵名符合約定；
  ② 條目覆蓋：工作檔中每一條都有輸出，且沒有多餘條目；
  ③ 事件存在：每條至少一個事件；
  ④ 句級覆蓋：該條全部分句都被至少一個事件認領（sents 併集 == 全部分句編號）；
  ⑤ 分類與標記：type、flags 取值合法；無主體人物時必須標 no_person；
  ⑥ 人物詞表完備：事件中出現、而詞表中沒有的姓名，必須在本卷 persons_new 中給出登記（含類型）；
  ⑦ 文本真實性：摘要、人名、地名不得含工作檔中不存在的生造內容（以「姓名須出自原文或詞表」把關）。
輸出：PASS / FAIL 及問題清單；並寫 data/extracted/juan_NNN.status.json
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import schema as SC  # noqa: E402

C.setup_console()


def check(juan: int):
    problems = []
    wfp = C.WORK / f"juan_{juan:03d}.json"
    efp = C.EXTRACTED / f"juan_{juan:03d}.json"
    if not wfp.exists():
        return False, [f"工作檔不存在：{wfp}"], {}
    if not efp.exists():
        return False, [f"抽取結果不存在：{efp}"], {}
    work = json.loads(wfp.read_text(encoding="utf-8"))
    try:
        data = json.loads(efp.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return False, [f"JSON 解析失敗：{e}"], {}
    if not isinstance(data, dict) or data.get("juan") != juan:
        problems.append(f"頂層 juan 應為 {juan}，實得 {data.get('juan') if isinstance(data, dict) else type(data)}")
    out = data.get("entries") if isinstance(data, dict) else None
    if not isinstance(out, dict):
        return False, problems + ["頂層缺少 entries 字典"], {}
    known = {p["name"] for p in work.get("known_persons", [])}
    text_all = "".join("".join(e["sents"]) for e in work["entries"])
    ids = {e["id"] for e in work["entries"]}
    for k in out:
        if k not in ids:
            problems.append(f"{k}：工作檔中沒有此條")
    n_ev = n_new = 0
    used_names, new_names = set(), {}
    for e in work["entries"]:
        eid, n = e["id"], len(e["sents"])
        rec = out.get(eid)
        if rec is None:
            problems.append(f"{eid}：缺少輸出")
            continue
        if not isinstance(rec, dict):
            problems.append(f"{eid}：輸出必須是對象")
            continue
        if n == 0:                      # 原卷「○○」連用造成的空條（全書 4 條）：沒有文字，自然沒有事件
            if rec.get("events"):
                problems.append(f"{eid}：空條（原卷連用兩個「○」，無文字）的 events 必須是空列表")
            continue
        extra = set(rec) - SC.ALLOWED_KEYS_ENTRY
        if extra:
            problems.append(f"{eid}：出現未約定的鍵 {sorted(extra)}")
        evs = rec.get("events")
        if not isinstance(evs, list) or not evs:
            problems.append(f"{eid}：events 必須是非空列表")
            continue
        cover = set()
        for i, ev in enumerate(evs):
            tag = f"{eid}#{i + 1}"
            if not isinstance(ev, dict):
                problems.append(f"{tag}：事件必須是對象")
                continue
            extra = set(ev) - SC.ALLOWED_KEYS_EVENT
            if extra:
                problems.append(f"{tag}：未約定的鍵 {sorted(extra)}")
            if ev.get("type") not in SC.EVENT_TYPES:
                problems.append(f"{tag}：type 不合法：{ev.get('type')!r}")
            s = ev.get("sents")
            if not isinstance(s, list) or not s or not all(isinstance(v, int) for v in s) \
                    or any(v < 1 or v > n for v in s):
                problems.append(f"{tag}：sents 必須是 1..{n} 的整數列表")
            else:
                cover.update(s)
            sm = ev.get("summary")
            if not isinstance(sm, str) or not sm.strip():
                problems.append(f"{tag}：summary 不能為空")
            elif len(sm) > 90:
                problems.append(f"{tag}：summary 過長（{len(sm)} 字，上限 90）")
            fl = ev.get("flags", [])
            if not isinstance(fl, list) or any(f not in SC.EVENT_FLAGS for f in fl):
                problems.append(f"{tag}：flags 含未約定值：{fl}")
            if not isinstance(ev.get("emperor", False), bool):
                problems.append(f"{tag}：emperor 必須是 true/false")
            pl = ev.get("places", [])
            if not isinstance(pl, list) or any(not isinstance(p, str) or not p.strip() for p in pl):
                problems.append(f"{tag}：places 必須是非空字符串列表")
            tn = ev.get("time_note")
            if tn is not None and not isinstance(tn, str):
                problems.append(f"{tag}：time_note 必須是字符串")
            for key in ("main", "other"):
                lst = ev.get(key, [])
                if not isinstance(lst, list):
                    problems.append(f"{tag}：{key} 必須是列表")
                    continue
                for p in lst:
                    if not isinstance(p, dict) or set(p) - SC.ALLOWED_KEYS_PERSON:
                        problems.append(f"{tag}：{key} 中的人物對象含未約定鍵：{p}")
                        continue
                    nm = p.get("name")
                    if not isinstance(nm, str) or not nm.strip():
                        problems.append(f"{tag}：{key} 中人物缺 name")
                        continue
                    used_names.add(nm.strip())
                    if len(nm.strip()) < 2 and key == "main":
                        problems.append(f"{tag}：主體人物姓名過短：{nm!r}（須還原全名）")
            if not ev.get("main") and "no_person" not in fl:
                problems.append(f"{tag}：沒有主體人物，卻未標 no_person")
            n_ev += 1
        if cover != set(range(1, n + 1)):
            missing = sorted(set(range(1, n + 1)) - cover)
            problems.append(f"{eid}：分句未被任何事件認領：{missing}")
        news = rec.get("persons_new", [])
        if not isinstance(news, list):
            problems.append(f"{eid}：persons_new 必須是列表")
            news = []
        for p in news:
            if not isinstance(p, dict) or set(p) - SC.ALLOWED_KEYS_NEW or not isinstance(p.get("name"), str) \
                    or not p["name"].strip():
                problems.append(f"{eid}：persons_new 中有不合格記錄：{p}")
                continue
            if p.get("type") not in SC.PERSON_TYPES:
                problems.append(f"{eid}：persons_new {p['name']} 的 type 不合法：{p.get('type')!r}")
            for k in ("aliases", "career"):
                if k in p and (not isinstance(p[k], list) or any(not isinstance(v, str) for v in p[k])):
                    problems.append(f"{eid}：persons_new {p['name']} 的 {k} 必須是字符串列表")
            nm = p["name"].strip()
            if nm in new_names:
                problems.append(f"{eid}：persons_new 中 {nm} 重複登記（全卷每人只登記一次）")
            new_names[nm] = p
            n_new += 1
        iss = rec.get("issues", [])
        if not isinstance(iss, list) or any(not isinstance(v, str) for v in iss):
            problems.append(f"{eid}：issues 必須是字符串列表")
    missing_reg = sorted(used_names - known - set(new_names))
    if missing_reg:
        problems.append(f"以下人物出現在事件中卻未登記 persons_new，也不在詞表：{missing_reg[:40]}"
                        + (" …" if len(missing_reg) > 40 else ""))
    # 姓名真實性：不在詞表、也未登記的人物，其姓名（或姓名末二字）必須能在本卷原文中找到
    bogus = [nm for nm in sorted(used_names - known - set(new_names))
             if nm not in text_all and (len(nm) < 2 or nm[-2:] not in text_all)]
    if bogus:
        problems.append(f"以下姓名在原文中找不到（人名須逐字出自原文或已知詞表）：{bogus[:30]}")
    stats = {"entries": len(work["entries"]), "events": n_ev, "persons_new": n_new,
             "persons_used": len(used_names)}
    return not problems, problems, stats


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    juan = int(sys.argv[1])
    ok, problems, stats = check(juan)
    status = {"juan": juan, "pass": ok, "problems": problems, "stats": stats}
    (C.EXTRACTED / f"juan_{juan:03d}.status.json").write_text(
        json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")
    if ok:
        print(f"PASS  卷 {juan}：{stats['entries']} 條、{stats['events']} 個事件、新登記人物 {stats['persons_new']}")
    else:
        print(f"FAIL  卷 {juan}（{len(problems)} 個問題）")
        for p in problems[:80]:
            print("  -", p)
        if len(problems) > 80:
            print(f"  … 其餘 {len(problems) - 80} 個問題見 status 文件")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
