# -*- coding: utf-8 -*-
"""s7_build_app.py —— 把合併後的數據整理成前端可直接加載的文件（app/data/*.json）。

用法：python -I pipeline/s7_build_app.py
"""
import sys
import json
import datetime
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import common as K  # noqa: E402
import schema as SC  # noqa: E402
import s3_worklist as W  # noqa: E402
import s5_merge as M  # noqa: E402

C.setup_console()

OUT = C.APP / "data"


def load_jsonl(fp: Path):
    with fp.open(encoding="utf-8") as fi:
        return [json.loads(line) for line in fi]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    events = load_jsonl(C.DATA / "events.jsonl")
    persons = json.loads((C.DATA / "persons.json").read_text(encoding="utf-8"))
    places = json.loads((C.DATA / "places.json").read_text(encoding="utf-8"))
    months = json.loads((C.DATA / "meta" / "months.json").read_text(encoding="utf-8"))
    status = json.loads((C.DATA / "meta" / "juan_status.json").read_text(encoding="utf-8"))
    entries = {x["entry_id"]: x for x in load_jsonl(C.DATA / "entries.jsonl")}

    # 事件：去掉冗餘欄位，人名／地名由前端按 id 查表
    ev_out = []
    for e in events:
        ev_out.append({
            "id": e["event_id"], "e": e["entry_id"], "j": e["juan"], "k": e["k"],
            "d": e["date"]["jdn"], "dl": [e["date"]["era"], e["date"]["era_year"], e["date"]["month"],
                                           e["date"]["leap"], e["date"]["ganzhi"], e["date"]["day"],
                                           e["date"]["julian"]],
            "t": e["type"], "st": e["subtype"], "s": e["summary"],
            "p": e["places"], "pn": e["place_names"], "m": e["main"], "o": e["other"],
            "r": {k: [v["role"], v["as"], v["title"], v["action"]] for k, v in e["persons"].items()},
            "ins": e["institutions"], "em": e["emperor"], "f": e["flags"], "tn": e["time_note"],
            "sn": e["sents"], "sp": e["span"], "df": e["date_flags"],
        })
    (OUT / "events.json").write_text(json.dumps(ev_out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # 人物
    p_out = [{k: p.get(k, "") for k in ("id", "name", "display", "disambig", "tag", "label", "generic", "namesake_group",
                                        "type", "aliases", "origin", "zi", "career", "note", "first_juan",
                                        "last_juan", "n_juans", "n_events", "n_main", "n_other")} for p in persons]
    (OUT / "persons.json").write_text(json.dumps(p_out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # 地點
    l_out = []
    for q in places:
        g = q.get("geo") or {}
        l_out.append({"id": q["id"], "name": q["name"], "n": q["n_events"], "fj": q["first_juan"], "lj": q["last_juan"],
                      "type": g.get("type", ""), "region": g.get("region", ""), "pref": g.get("prefecture", ""),
                      "modern": g.get("modern", ""), "lng": g.get("lng"), "lat": g.get("lat"),
                      "prec": g.get("precision", "unlocated"), "conf": g.get("confidence", "")})
    (OUT / "places.json").write_text(json.dumps(l_out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # 條目原文：id → [卷, 序, 日期標籤, 日期(儒略曆), 正文, 各句結束偏移, 原文連結]
    ent = {}
    for eid, x in entries.items():
        text = x["text"]
        ent[eid] = [x["juan"], x["seq"], W.date_label(x["date"]), x["date"].get("julian") or "", text,
                    [b for _, b in K.split_sents(text)], x["juan"]]
    (OUT / "entries.json").write_text(json.dumps(ent, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # 卷概況與分類
    anom = json.loads((C.REPORTS / "parse_anomalies.json").read_text(encoding="utf-8"))
    jflags = {}
    for a in anom:
        if "entry_id" not in a and a["type"] != "tail_title_absent":
            jflags.setdefault(a["juan"], []).append(a["type"])
    juan_out = []
    for m in months:
        j = m["juan"]
        es = [x for x in entries.values() if x["juan"] == j and x["kind"] in ("dated", "undated", "preamble")]
        juan_out.append({"j": j, "era": m["era"], "y": m["era_year"], "m": m["month"], "leap": m["leap"],
                         "gz": m["shuo_ganzhi"], "sj": m["shuo_jdn"], "jl": m["shuo_julian"],
                         "cid": m["chapter_id"],
                         "n": len(es), "chars": m["n_chars"], "done": status.get(str(j), False),
                         "flags": jflags.get(j, [])})
    (OUT / "months.json").write_text(json.dumps(juan_out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # 卷首文獻（序、進實錄表、修纂凡例、修纂官、目錄）：非編年記事，原文逐字保留
    front = []
    for seq in range(5):
        fp = C.DATA / "raw" / "pages" / f"{seq:03d}.json"
        if not fp.exists():
            continue
        rec = json.loads(fp.read_text(encoding="utf-8"))
        paras = []
        for q in sorted(rec["paragraphs"], key=lambda z: z.get("inChapterOrder", 0)):
            lines = json.loads(q["content"])["lines"]
            t = "".join(ln["content"] for ln in lines if ln.get("lineType") == 1)
            if t:
                paras.append(t)
        front.append({"id": f"F{seq + 1}", "name": rec.get("name_t", ""), "paras": paras,
                      "url": f"{C.SITE}/book/{C.BOOK_ID}/chapter/{rec.get('chapter_id', '')}"})
    (OUT / "front.json").write_text(json.dumps(front, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    meta = {
        "built_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "n_events": len(ev_out), "n_persons": len(p_out), "n_places": len(l_out),
        "n_juan_done": sum(1 for m in juan_out if m["done"]), "n_entries": len(entries),
        "types": SC.EVENT_TYPES, "flags": SC.EVENT_FLAGS,
        "n_chars": sum(m["chars"] for m in juan_out),
        "n_front_chars": sum(len(t) for f in front for t in f["paras"]),
    }
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    tot = sum(p.stat().st_size for p in OUT.glob("*.json"))
    print(f"前端數據生成完畢：事件 {len(ev_out):,}、人物 {len(p_out):,}、地點 {len(l_out):,}、"
          f"已數字化卷數 {meta['n_juan_done']}/197；合計 {tot / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
