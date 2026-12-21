# -*- coding: utf-8 -*-
"""s2b_resplit.py —— 原卷錄文缺「○」分條符號的卷，據句首干支重新分條（並重排已抽取的事件）。

《武宗實錄》卷一百五十四至一百六十二，站點錄文沒有分條符號「○」，每卷只剩一兩條，條內諸事的日期盡失
（全都掛在朔日）。本程序在句首找干支（「乙巳，……」「壬寅陞……」），用與 s2 相同的月錨定日，把長條重切：

  · 分條點：句首兩字是合法干支（其後不是「朔」），日序落在本月或下月，且全卷日序不下降（最長不下降子序列，
    同 s2）；不合者不作分條點，逐個記入 data/reports/resplit_report.json，留待人工核對；
  · 各條 raw 首尾相接仍等於原 raw：條級字符覆蓋不變；
  · 已抽取的卷：舊條的事件按其首句歸入新條，分句編號重排；跨到其他新條的事件，在那些條各留一個副本
    （內容相同、只認領本條分句），記入報告的 cross_events，須人工覆核改寫；
  · 舊條記錄、舊抽取結果、舊工作檔先備份到 work/resplit_backup/juan_NNN/。

用法：python -I pipeline/s2b_resplit.py 154 155          重切（已抽取且單卷校驗通過的卷同時重排事件）
      python -I pipeline/s2b_resplit.py --dry 154 155     只報告，不寫入
      python -I pipeline/s2b_resplit.py                   不帶卷號：自動找出缺「○」的卷
之後：python -I pipeline/s3_worklist.py N 並 python -I work/refresh_known.py N 重新生成工作檔，
      再 python -I pipeline/s4_check_juan.py N 重寫狀態文件。
"""
import sys
import json
import re
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import common as K  # noqa: E402
import s2_parse as P  # noqa: E402
import s4_check_juan as S4  # noqa: E402

C.setup_console()

FLAG = "resplit_no_circ"
NOTE = "原卷錄文無「○」分條符號，本條據句首干支重切"
ISSUE_NOTE = "本卷錄文原無分條符號，由程序據句首干支重切；以下抽取備註寫於重切之前，其中「句N」是重切前整卷的句序"
SEP_RE = re.compile(r"^[。，；、：,;:.．]?")
BACKUP = C.WORK / "resplit_backup"
REPORT = C.REPORTS / "resplit_report.json"
OVERRIDE = C.REVIEW / "resplit_overrides.json"     # 人工裁定（見 candidates 的說明）
MAX_ENTRIES_AUTO = 3     # 自動模式：全卷只有這麼多條（或更少）且最長一條 ≥ MIN_SENTS 句，才算缺「○」的卷
MIN_SENTS = 60


def locate(gidx, S, S_next, S_prev):
    """干支序號 → (月偏移, 日序, 儒略日)。同 s2.resolve_days，但 29 日的小月沒有三十日，那一日歸入下月。"""
    L = (S_next - S) if S_next else 30
    shuo_gi = (S - K.ANCHOR_JDN) % 60
    d = (gidx - shuo_gi) % 60 + 1
    j = S + d - 1
    if d <= L:
        return 0, d, j
    if L in (29, 30) and 1 <= d - L <= 30:
        return 1, d - L, j
    if S_prev is not None and 1 <= j - S_prev + 1 <= 30:
        return -1, j - S_prev + 1, j
    return -1, None, j


def candidates(text, S, S_next, S_prev, first_key, ov=None):
    """句首干支候選。first_key：舊條自身（或前一條）的日序鍵，作為日序不下降的起點。

    人工裁定 data/review/resplit_overrides.json：{"154": {"force": ["丙寅#1"]}, "162": {"reject": ["己巳#1"]}}
    （干支原文＋該卷第幾次出現）。force：日序參差而確屬條首者，照原文干支分條並標 day_order_anomaly；
    reject：日序相合而其實是附傳裡的干支紀年（「己巳，起知寧波」）者，不作分條點。
    """
    ov = ov or {}
    force, reject = set(ov.get("force", [])), set(ov.get("reject", []))
    cands = []
    for a, _ in K.split_sents(text):
        if a == 0 or text.startswith("朔", a + 2):      # 條首本身；「四月壬午朔」類月頭
            continue
        gz, fixed = K.normalize_ganzhi(text[a:a + 2])
        if gz is None:
            continue
        mo, d, j = locate(K.ganzhi_index(gz), S, S_next, S_prev)
        ms = SEP_RE.match(text, a + 2)
        cands.append({"off": a, "gz": gz, "raw": text[a:a + 2], "sep": ms.group(0) if ms else "",
                      "m_off": mo, "day": d, "jdn": j, "fixed": fixed})
    seen = {}
    for c in cands:
        seen[c["raw"]] = seen.get(c["raw"], 0) + 1
        c["key"] = f"{c['raw']}#{seen[c['raw']]}"
    keys = [first_key] + [None if c["day"] is None else c["m_off"] * 100 + c["day"] for c in cands]
    for c, kp in zip(cands, P.lnds_keep(keys)[1:]):
        c["lnds"] = kp
        c["keep"] = (kp or c["key"] in force) and c["key"] not in reject
    return cands


def resplit_entry(x, cands):
    """把舊條 x 按採用的候選切成若干新條記錄（未重新編號）。"""
    kept = [c for c in cands if c["keep"]]
    if not kept:
        return [x]
    prefix = x["raw"][: len(x["raw"]) - len(x["text"])]
    offs = [0] + [c["off"] for c in kept] + [len(x["text"])]
    news = []
    for i in range(len(kept) + 1):
        t = x["text"][offs[i]:offs[i + 1]]
        n = dict(x)
        n["text"], n["off"], n["n_sents"] = t, x["off"] + offs[i], len(K.split_sents(t))
        if i == 0:
            n["raw"] = prefix + t
            n["flags"] = list(x.get("flags", [])) + [{"type": FLAG, "note": NOTE}]
        else:
            c = kept[i - 1]
            n.update({"raw": t, "head": c["raw"] + c["sep"], "head_word": None, "kind": "dated"})
            fl = [{"type": FLAG, "note": NOTE}]
            if c["fixed"]:
                fl.append({"type": "ganzhi_ocr_fix", "raw": c["raw"], "fixed": c["gz"]})
            if c["m_off"] == 1:
                fl.append({"type": "next_month_entry", "raw": c["raw"]})
            if not c["lnds"]:
                fl.append({"type": "day_order_anomaly", "raw": c["raw"],
                           "note": "日期頭與前後條日序不合，照錄原文干支"})
            n["flags"] = fl
            d = dict(x["date"])
            d.update({"ganzhi": K.ganzhi_of_jdn(c["jdn"]), "day": c["day"], "jdn": c["jdn"], "precision": "day",
                      "julian": K.fmt_ymd(K.jdn_to_julian(c["jdn"])),
                      "gregorian": K.fmt_ymd(K.jdn_to_gregorian(c["jdn"]))})
            n["date"] = d
        news.append(n)
    assert "".join(n["raw"] for n in news) == x["raw"], f"{x['entry_id']}：重切後 raw 首尾相接不等於原 raw"
    return news


def remap(x, news, rec):
    """舊條的抽取結果 → 各新條的 (events, persons_new, issues)。返回 (各條結果, 跨條副本清單)。"""
    sents = K.split_sents(x["text"])
    base = [0]
    for n in news:
        base.append(base[-1] + n["n_sents"])

    def owner(s):
        a = sents[s - 1][0]
        for i, n in enumerate(news):
            if n["off"] - x["off"] <= a < n["off"] - x["off"] + len(n["text"]):
                return i

    out = [{"events": [], "persons_new": [], "issues": []} for _ in news]
    cross = []
    for ev in sorted(rec.get("events", []), key=lambda e: min(e.get("sents") or [10 ** 9])):
        ss = sorted(ev.get("sents", []))
        owners = []
        for s in ss:
            if owner(s) not in owners:
                owners.append(owner(s))
        for o in owners:
            e2 = json.loads(json.dumps(ev))
            e2["sents"] = [s - base[o] for s in ss if owner(s) == o]
            out[o]["events"].append(e2)
            if o != owners[0]:
                cross.append({"entry": news[o]["entry_id"], "orig_sents": ss, "sents": e2["sents"],
                              "type": ev.get("type"), "subtype": ev.get("subtype"), "summary": ev.get("summary")})
    for p in rec.get("persons_new", []):
        tgt = 0
        for o, r in enumerate(out):
            if any(q.get("name") == p.get("name") for e in r["events"] for q in e.get("main", []) + e.get("other", [])):
                tgt = o
                break
        out[tgt]["persons_new"].append(p)
    out[0]["issues"] = [ISSUE_NOTE] + list(rec.get("issues", []))
    for o, r in enumerate(out):
        if any(c["entry"] == news[o]["entry_id"] for c in cross):
            r["issues"] = r["issues"] + ["本條有自跨條事件拆出的副本（原卷無○，程序據句首干支重切），待覆核改寫"]
    return out, cross


def main():
    args = sys.argv[1:]
    dry = "--dry" in args
    want = [int(a) for a in args if a.isdigit()]
    lines = (C.DATA / "entries.jsonl").read_text(encoding="utf-8").splitlines()
    recs = [json.loads(l) for l in lines]
    months = json.loads((C.DATA / "meta" / "months.json").read_text(encoding="utf-8"))
    mby = {m["juan"]: m for m in months}
    cat = json.loads((C.RAW / "catalog_wz.json").read_text(encoding="utf-8"))["chapters"]
    by_j = {}
    for i, x in enumerate(recs):
        by_j.setdefault(x["juan"], []).append(i)
    if not want:
        want = [j for j, idx in sorted(by_j.items())
                if len([i for i in idx if recs[i]["kind"] in ("dated", "undated")]) <= MAX_ENTRIES_AUTO
                and max(recs[i]["n_sents"] for i in idx) >= MIN_SENTS]
    if not want:
        print("沒有要重切的卷")
        return
    report = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {}
    overrides = json.loads(OVERRIDE.read_text(encoding="utf-8")) if OVERRIDE.exists() else {}
    bsp = C.WORK / "batch_state.json"                   # 批次調度狀態：仍在抽取／補標中的卷不動
    busy = set()
    if bsp.exists() and "--force" not in args:
        busy = {int(k) for k, v in json.loads(bsp.read_text(encoding="utf-8")).get("volumes", {}).items()
                if v in ("extracting", "fixing")}
    new_lines, plan = list(lines), []
    for j in want:
        if j in busy:
            print(f"卷 {j}：仍在抽取或補標中，整卷不動（確要處理加 --force）")
            continue
        idx = by_j[j]
        m = mby[j]
        S, S_prev = m["shuo_jdn"], (mby[j - 1]["shuo_jdn"] if j - 1 in mby else None)
        S_next = mby[j + 1]["shuo_jdn"] if j + 1 in mby else None
        row = next(r for r in cat if r["juan"] == j)
        marks = P.body_of(json.loads((C.PAGES / f"{row['seq']:03d}.json").read_text(encoding="utf-8")))[1]
        groups, rep = [], {"rejected": [], "forced": [], "overridden": [], "cross_events": []}
        ov = overrides.get(str(j)) or {}
        prev_key = None
        for i in idx:
            x = recs[i]
            d0 = x["date"]
            own_key = d0["day"] or 1
            if d0.get("jdn") and d0["jdn"] - S + 1 != d0["day"]:
                own_key += 100                      # 屬下月的條
            if x["kind"] not in ("dated", "undated") or x["n_sents"] < 3 \
                    or any(f.get("type") == FLAG for f in x.get("flags", [])):
                groups.append((x, [x], []))          # 非記事條、短條、已重切過的條
                prev_key = own_key
                continue
            start = prev_key if (x["kind"] == "undated" and prev_key is not None) else own_key
            cands = candidates(x["text"], S, S_next, S_prev, start, ov)
            for c in cands:
                item = {"raw": c["key"], "day": c["day"], "snippet": x["text"][c["off"]:c["off"] + 14]}
                if not c["keep"] and not c["lnds"]:
                    rep["rejected"].append(item)
                elif not c["lnds"]:
                    rep["forced"].append(item)
                elif not c["keep"]:
                    rep["overridden"].append(item)
            news = resplit_entry(x, cands)
            for n in news:
                n["pages"] = P.pages_of(marks, n["off"], n["off"] + len(n["raw"]))
            groups.append((x, news, cands))
            dl = news[-1]["date"]
            prev_key = ((dl["day"] or 1) + (0 if not dl.get("jdn") or dl["jdn"] - S + 1 == dl["day"] else 100))
        flat = []
        for x, news, cands in groups:
            for k, n in enumerate(news):
                if n["kind"] == "undated" and flat and n["date"] != flat[-1]["date"] and any(c["keep"] for c in cands):
                    n = dict(n)                      # 無日期頭的條：原沿用重切前的前一條，改沿用重切後的前一條
                    n["date"] = dict(flat[-1]["date"])
                    n["flags"] = list(n.get("flags", [])) + [{"type": FLAG, "note": "無日期頭，日期沿用重切後的前一條"}]
                    news[k] = n
                flat.append(n)
        for seq, n in enumerate(flat, start=1):
            n["seq"], n["entry_id"] = seq, f"WZ{j:03d}-{seq:03d}"
        changed = len(flat) != len(idx)
        rep.update({"juan": j, "n_entries": [len(idx), len(flat)],
                    "days": [f"{n['entry_id']}:{n['date']['ganzhi']}({n['date']['day']})" for n in flat],
                    "n_chars": sum(len(n["raw"]) for n in flat)})
        print(f"卷 {j}：{len(idx)} 條 → {len(flat)} 條；日期：{' '.join(rep['days'])}")
        for tag, key in (("!! 未作分條點", "rejected"), ("++ 人工裁定照錄原文分條", "forced"), ("-- 人工裁定不作分條點", "overridden")):
            for r in rep[key]:
                print(f"  {tag}：{r['raw']}（日序 {r['day']}）：{r['snippet']}")
        if changed:
            xf = C.EXTRACTED / f"juan_{j:03d}.json"
            if xf.exists():
                ok, probs, _ = S4.check(j)
                if not ok:
                    print(f"  !! 卷 {j} 的抽取結果此刻未通過單卷校驗（多半仍在抽取），整卷不動。")
                    continue
                data = json.loads(xf.read_text(encoding="utf-8"))
                old_recs = {x["entry_id"]: data["entries"].get(x["entry_id"]) for x, _, _ in groups}   # 先取出舊條的結果
                for x, _, _ in groups:                 # 再刪舊鍵：新條編號會與舊鍵重合（卷一五八的兩條）
                    data["entries"].pop(x["entry_id"], None)
                for x, news, _ in groups:
                    rec = old_recs[x["entry_id"]]
                    if rec is None:
                        continue
                    out, cross = remap(x, news, rec)
                    rep["cross_events"] += cross
                    for n, r in zip(news, out):
                        data["entries"][n["entry_id"]] = r
                data["entries"] = {k: data["entries"][k] for k in sorted(data["entries"])}
                for c in rep["cross_events"]:
                    print(f"  ?? 跨條副本：{c['entry']} 分句 {c['sents']}〔{c['type']}／{c['subtype']}〕{c['summary']}")
                plan.append((j, idx, flat, groups, data))
            else:
                plan.append((j, idx, flat, groups, None))
        report[str(j)] = rep
    if dry:
        return
    plan.sort(key=lambda t: -t[1][0])                    # 自後向前替換，行號才不錯位
    for j, idx, flat, groups, data in plan:
        new_lines[idx[0]:idx[-1] + 1] = [json.dumps(n, ensure_ascii=False) for n in flat]
    js = [json.loads(l)["juan"] for l in new_lines]
    ids = [json.loads(l)["entry_id"] for l in new_lines]
    pos = {j: [k for k, u in enumerate(js) if u == j] for j, *_ in plan}
    if js != sorted(js) or len(set(ids)) != len(ids) \
            or any(len(pos[j]) != len(flat) or pos[j][-1] - pos[j][0] + 1 != len(flat) for j, _, flat, _, _ in plan):
        raise SystemExit("!! 重切後的條序列有誤（卷序錯亂、條號重複或條數不符），未寫入任何文件")
    (C.DATA / "entries.jsonl").write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    for j, idx, flat, groups, data in plan:
        bk = BACKUP / f"juan_{j:03d}"
        bk.mkdir(parents=True, exist_ok=True)
        (bk / "entries.json").write_text(json.dumps([recs[i] for i in idx], ensure_ascii=False, indent=1), encoding="utf-8")
        for src, name in ((C.EXTRACTED / f"juan_{j:03d}.json", "extracted.json"), (C.WORK / f"juan_{j:03d}.json", "work.json")):
            if src.exists():
                shutil.copy2(src, bk / name)
        if data is not None:
            (C.EXTRACTED / f"juan_{j:03d}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"卷 {j}：已重切寫入（備份在 {bk.relative_to(C.ROOT)}）")
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
