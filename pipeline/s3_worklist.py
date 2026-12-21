# -*- coding: utf-8 -*-
"""s3_worklist.py —— 為每卷生成 AI 抽取工作檔：條目（帶分句編號）、已知人物詞表、分類體系。

用法：python -I pipeline/s3_worklist.py              全部 197 卷
      python -I pipeline/s3_worklist.py 1 2 3 4 5    指定卷
輸出：work/juan_NNN.json
"""
import sys
import json
import re
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import common as K  # noqa: E402
import schema as SC  # noqa: E402

C.setup_console()

DIG = "一二三四五六七八九十"


def day_cn(n) -> str:
    if n is None:
        return ""
    if n <= 10:
        return "初" + DIG[n - 1]
    if n < 20:
        return "十" + DIG[n - 11]
    if n == 20:
        return "二十"
    if n == 30:
        return "三十"
    return "廿" + DIG[n - 21]


MONTH_CN = ["正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二"]


GENERIC_ALIAS_RE = re.compile(
    r"(?:都尉|尚書|侍郎|御史|太監|少監|監丞|學士|都督|總兵|參將|游擊|指揮|千戶|百戶|郎中|主事|給事中|進士|舉人|生員|"
    r"王子|國師|真人|長公主|公主|郡主|郡君|縣君|妃|皇后|太后|殿下|先生|中官|內臣|中使)$")


def is_generic(name: str) -> bool:
    """泛稱人物（「某氏」、單名、「某」）不進詞表：每卷須重新登記並說明身份，合併時按身份歸併。"""
    return len(name) <= 1 or name.endswith("氏") or name.endswith("某") or name in ("某", "妻子", "母")


def date_label(d: dict) -> str:
    if d.get("precision") == "none":
        return "（卷首月頭）"
    leap = "閏" if d.get("leap") else ""
    gz = d.get("ganzhi") or ""
    mon = MONTH_CN[d["month"] - 1] if d.get("month") else ""
    if d.get("julian"):
        return (f"{d['era']}{K.int_to_cn(d['era_year'])}年{leap}{mon}月{gz}（{day_cn(d['day'])}）"
                f"＝{d['julian']}")
    return f"{d.get('era') or ''}年{leap}{mon}月{gz}"


def load_entries() -> dict:
    out = {}
    with (C.DATA / "entries.jsonl").open(encoding="utf-8") as fi:
        for line in fi:
            x = json.loads(line)
            if x["kind"] in ("dated", "undated", "preamble"):
                out.setdefault(x["juan"], []).append(x)
    return out


def build_glossary() -> list:
    """從已抽取各卷彙總已知人物：姓名、常用稱呼、類型、出現次數。"""
    cnt, als, typ = Counter(), {}, {}
    for fp in sorted(C.EXTRACTED.glob("juan_*.json")):
        if fp.name.endswith(".status.json"):
            continue
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        for rec in data.get("entries", {}).values():
            for p in rec.get("persons_new", []):
                if p.get("name") and not is_generic(p["name"]):
                    typ.setdefault(p["name"], p.get("type") or "")
            for ev in rec.get("events", []):
                for p in ev.get("main", []) + ev.get("other", []):
                    n = p.get("name")
                    if not n or is_generic(n):
                        continue
                    cnt[n] += 1
                    a = (p.get("as") or "").strip()
                    if a and a != n and 1 < len(a) <= 5 and not GENERIC_ALIAS_RE.search(a):
                        als.setdefault(n, Counter())[a] += 1
    out = []
    for n, c in cnt.most_common():
        if c < 4 and len(out) >= 300:
            break
        out.append({"name": n, "aliases": [a for a, _ in als.get(n, Counter()).most_common(3)],
                    "type": typ.get(n, ""), "n": c})
    if not any(p["name"] == "朱厚照" for p in out):  # 皇帝常以「上」出現，固定列入詞表
        out.insert(0, {"name": "朱厚照", "aliases": ["上", "帝", "皇上", "皇太子"], "type": "皇帝", "n": 0})
    return out


def main():
    want = [int(a) for a in sys.argv[1:]]
    entries = load_entries()
    glossary = build_glossary()
    for juan in sorted(entries):
        if want and juan not in want:
            continue
        rows = []
        for x in entries[juan]:
            text = x["text"]
            sents = [text[a:b] for a, b in K.split_sents(text)]
            rows.append({
                "id": x["entry_id"], "kind": x["kind"], "head": x["head"],
                "date": date_label(x["date"]), "sents": sents,
                "parser_flags": [f.get("type") for f in x.get("flags", [])],
            })
        work = {
            "juan": juan, "n_entries": len(rows), "n_chars": sum(len(x["text"]) for x in entries[juan]),
            "entries": rows,
            "taxonomy": SC.EVENT_TYPES, "event_flags": SC.EVENT_FLAGS,
            "person_types": SC.PERSON_TYPES, "role_actions": SC.ROLE_ACTIONS,
            "known_persons": glossary,
        }
        (C.WORK / f"juan_{juan:03d}.json").write_text(json.dumps(work, ensure_ascii=False, indent=0),
                                                      encoding="utf-8")
    print(f"工作檔生成完畢；詞表人物 {len(glossary)} 人")


if __name__ == "__main__":
    main()
