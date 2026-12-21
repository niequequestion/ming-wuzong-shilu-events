# -*- coding: utf-8 -*-
"""第二輪補標前的程序修補：s5 政區修飾語自動補掛、s6 逐名裁定與掃描降噪、s4b skip_candidates、地名表糾錯。"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent


def patch(rel, pairs):
    fp = ROOT / rel
    s = fp.read_text(encoding="utf-8")
    for old, new in pairs:
        assert s.count(old) == 1, (rel, old[:50], s.count(old))
        s = s.replace(old, new)
    fp.write_text(s, encoding="utf-8")
    print("patched", rel, len(pairs))


# ── s5：政區名緊接已記下級地名 → 自動補掛政區 ──────────────────
patch("pipeline/s5_merge.py", [
    ('RANK = {"exact": 0, "city": 1, "town": 2, "county": 3, "prefecture": 4, "region": 5, "approx": 6}',
     'RANK = {"exact": 0, "city": 1, "town": 2, "county": 3, "prefecture": 4, "region": 5, "approx": 6}\n'
     '# 政區／邊鎮級地名：可作下級地名的上級修飾語（「四川茂州」「遼東撫安堡」）\n'
     'REGION_TYPES = {"布政司", "京師", "鎮", "都司", "鹽運司", "地區", "外國", "外族"}'),
    ('def pick(cands: list, text: str = None):',
     'def region_qualifiers(text: str, named: list, region_names: list):\n'
     '    """政區名緊接本事件已記的下級地名（「四川茂州地震」）→ 回傳應一併記入的政區名。"""\n'
     '    named = [nm for nm in named if nm]\n'
     '    out = []\n'
     '    for rn in region_names:\n'
     '        if rn in named or rn not in text:\n'
     '            continue\n'
     '        if any(text.startswith(nm, m.end()) for m in re.finditer(re.escape(rn), text) for nm in named):\n'
     '            out.append(rn)\n'
     '    return out\n'
     '\n'
     '\n'
     'def pick(cands: list, text: str = None):'),
    ('    gaz = load_gazetteer()\n    C.REVIEW.mkdir(parents=True, exist_ok=True)',
     '    gaz = load_gazetteer()\n'
     '    region_names = sorted({g["name"] for rows in gaz.values() for g in rows if g.get("type") in REGION_TYPES}, key=len, reverse=True)\n'
     '    C.REVIEW.mkdir(parents=True, exist_ok=True)'),
    ('                pls = []\n'
     '                for nm in ev.get("places", []):\n'
     '                    q = lid(nm, juan, x["text"])',
     '                # 上級政區修飾語自動補掛：「四川茂州地震」「遼東撫安堡」——政區名緊接已記的下級地名時，政區一併記入\n'
     '                etext = x["text"][span[0]:span[1]].translate(CHAR_FIX)\n'
     '                extra = region_qualifiers(etext, [nm.translate(CHAR_FIX).strip() for nm in ev.get("places", [])], region_names)\n'
     '                pls = []\n'
     '                for nm in list(ev.get("places", [])) + extra:\n'
     '                    q = lid(nm, juan, x["text"])'),
    ('"place_names": [norm_place(nm) for nm in ev.get("places", [])],',
     '"place_names": [norm_place(nm) for nm in list(ev.get("places", [])) + extra],'),
])

# ── s6：掃描降噪＋逐名裁定 ───────────────────────────────────
fp = ROOT / "pipeline" / "s6_check_coverage.py"
s = fp.read_text(encoding="utf-8")
a = s.index("    # ── 覆核補標：已裁定")
b = s.index('    c5.update({"unresolved_entries"')
new_block = '''    # ── 覆核補標：逐「候選名」裁定 ──────────────────────────────
    # add_* 已套用於抽取結果，掃描本身即反映補標後的狀態；仍被標出的候選若未經書面裁定即為未決。
    # skip＝整條書面說明不補；skip_candidates＝逐名書面說明不補（該條另有真補標時用）。未決者生成逐卷任務清單。
    fixes_dir, tasks_dir = C.REVIEW / "fixes", C.REVIEW / "fix_tasks"
    ADD_KEYS = ("add_main", "add_other", "add_places", "persons_new", "remove_main", "remove_other", "remove_places", "remove_persons_new")
    skip_entries, skip_names = defaultdict(set), defaultdict(set)   # 卷 → {條id}；卷 → {(條id, 候選名)}
    if fixes_dir.exists():
        for fp in sorted(fixes_dir.glob("juan_*.json")):
            try:
                d = json.loads(fp.read_text(encoding="utf-8"))
                jx = int(d.get("juan") or int(fp.stem.split("_")[1]))
                for f in d.get("fixes", []):
                    if not f.get("entry"):
                        continue
                    if f.get("skip") and not any(f.get(k) for k in ADD_KEYS):
                        skip_entries[jx].add(f["entry"])
                    for nm in f.get("skip_candidates") or []:
                        skip_names[jx].add((f["entry"], str(nm).strip()))
            except (ValueError, KeyError, TypeError, IndexError):
                continue
    tasks_dir.mkdir(parents=True, exist_ok=True)
    for old in tasks_dir.glob("juan_*.json"):
        old.unlink()
    pid2name = {q["id"]: q["name"] for q in places}

    def left(names, eid):       # 該條尚未經書面裁定的候選名
        return [nm for nm in names if (eid, nm) not in skip_names[j]]

    open_p, open_l, open_up, open_ul, per_open = set(), set(), set(), set(), {}
    for j in done:
        pre = f"WZ{j:03d}-"
        cp = {f["entry_id"]: left(f["candidate"], f["entry_id"]) for f in sweep_person if f["juan"] == j and f.get("candidate")}
        cl = {f["entry_id"]: left(f["candidate"], f["entry_id"]) for f in sweep_place if f["juan"] == j and f.get("candidate")}
        cup = {eid: left(sorted(set(unk_p.get(eid, []))), eid) for eid in unk_p if eid.startswith(pre)}
        cul = {eid: left(sorted(set(unk_l.get(eid, []))), eid) for eid in unk_l if eid.startswith(pre)}
        cp = {e: v for e, v in cp.items() if v and e not in skip_entries[j]}
        cl = {e: v for e, v in cl.items() if v and e not in skip_entries[j]}
        cup = {e: v for e, v in cup.items() if v and e not in skip_entries[j]}
        cul = {e: v for e, v in cul.items() if v and e not in skip_entries[j]}
        per_open[j] = {"person": len(cp), "place": len(cl), "unknown_person": len(cup), "unknown_place": len(cul)}
        open_p |= {(j, e) for e in cp}
        open_l |= {(j, e) for e in cl}
        open_up |= {(j, e) for e in cup}
        open_ul |= {(j, e) for e in cul}
        todo = set(cp) | set(cl) | set(cup) | set(cul)
        if not todo:
            continue
        rows = []
        for x in by_j[j]:
            eid = x["entry_id"]
            if eid not in todo:
                continue
            evs = [{"k": k, "type": e["type"], "subtype": e.get("subtype", ""), "summary": e["summary"],
                    "main": [prec[r]["name"] for r in e["main"]], "other": [prec[r]["name"] for r in e["other"]],
                    "places": [pid2name.get(q, q) for q in e["places"]]}
                   for k, e in enumerate(ev_by_entry[eid], start=1)]
            rows.append({"entry_id": eid, "must_fix": bool(cp.get(eid) or cl.get(eid)),
                         "review_unknown": eid in cup or eid in cul,
                         "person_candidates": cp.get(eid, []), "place_candidates": cl.get(eid, []),
                         "unknown_person_candidates": cup.get(eid, []), "unknown_place_candidates": cul.get(eid, []),
                         "events": evs, "text": x["text"]})
        (tasks_dir / f"juan_{j:03d}.json").write_text(json.dumps(
            {"juan": j, "n_entries": len(rows), "entries": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
'''
s = s[:a] + new_block + s[b:]
for old, new in [
    ('舉人|進士|民人|籍)")', '舉人|進士|民人|籍|[吏戶禮兵刑工]科)")'),
    ('        core = text[i:mm.end() - len(sfx)]\n        if len(core) > 4:\n            return None',
     '        core = text[i:mm.end() - len(sfx)]\n        if len(core) > 4:\n            return None\n'
     '        if any(ch in "各每乃賜給馳凡該其" for ch in core):\n'
     '            return None       # 「令各衛」「乃賜馳驛」一類：動詞／泛指字黏連，非地名'),
    ('if raw[-1] in "學城門" or raw.startswith(PLACE_STOP):', 'if raw[-1] in "學城門" or raw.startswith(PLACE_STOP) or raw.endswith("侍衛"):'),
]:
    assert s.count(old) == 1, (old[:40], s.count(old))
    s = s.replace(old, new)
fp.write_text(s, encoding="utf-8")
print("patched pipeline/s6_check_coverage.py")

# ── s4b：skip_candidates ──────────────────────────────────────
patch("pipeline/s4b_apply_fixes.py", [
    ('        if fx.get("skip") and not adds:',
     '        if (fx.get("skip") or fx.get("skip_candidates")) and not adds:   # 整條或逐名書面說明不補'),
    ('   {"entry": "WZ001-036", "skip": "吳江為縣名，非人名"}\n ]\n}',
     '   {"entry": "WZ001-036", "skip": "吳江為縣名，非人名"},                  # skip＝整條書面說明不補\n'
     '   {"entry": "WZ002-098", "skip_candidates": ["南京"],\n'
     '    "note": "「南京吏科」係官銜，地名不記"}                              # skip_candidates＝逐名說明不補（該條另有真補標時用）\n ]\n}'),
])

# ── 地名表：糾錯＋補座標 ─────────────────────────────────────
patch("pipeline/gazetteer/rows_c.py", [
    ('("鹽場堡", ["鹽塲堡"], "堡", "陝西", "延安府", "陝西定邊縣", 107.45, 37.50, "town", "medium"),',
     '("鹽場堡", ["鹽塲堡"], "堡", "陝西", "蘭州", "甘肅省蘭州市城關區鹽場堡（黃河北岸）", 103.85, 36.09, "town", "medium"),'),
    ('("上林苑", ["上林苑監", "南苑"], "苑", "北直隸", "順天府", "北京市丰台區南苑（明清上林苑）", 116.42, 39.79, "approx", "medium"),\n]',
     '("上林苑", ["上林苑監", "南苑"], "苑", "北直隸", "順天府", "北京市丰台區南苑（明清上林苑）", 116.42, 39.79, "approx", "medium"),\n'
     '# 京師及蘭州、河州一帶（確址無考者標低置信度）\n'
     '("金水橋", ["內金水橋"], "橋", "北直隸", "順天府", "北京故宮奉天門（今太和門）前內金水橋", 116.3907, 39.9157, "exact", "medium"),\n'
     '("北安門", [], "門", "北直隸", "順天府", "北京地安門（明清皇城北門）", 116.392, 39.9256, "exact", "high"),\n'
     '("彭城衛", [], "衛", "北直隸", "順天府", "北京市區（京衛，衛治確址無考）", 116.40, 39.90, "city", "low"),\n'
     '("富峪衛", [], "衛", "北直隸", "順天府", "北京市區（京衛營房，確址無考）", 116.40, 39.90, "city", "low"),\n'
     '("定火城", [], "城", "陝西", "蘭州", "甘肅蘭州市區北黃河北岸（確址無考）", 103.84, 36.10, "approx", "low"),\n'
     '("沙子溝", [], "溝", "陝西", "臨洮府", "甘肅臨夏市境（確址無考）", 103.21, 35.60, "approx", "low"),\n'
     '("焦山兒墩", ["焦山墩"], "墩", "山西", "大同府", "山西大同市境（長城烽墩，確址無考）", 113.30, 40.08, "region", "low"),\n'
     ']'),
])
patch("pipeline/gazetteer/build_seed.py", [
    ('("鹽場", ["鹽場堡"], "堡", "陝西", "延安府", "陝西定邊縣", 107.45, 37.50, "town", "medium"),\n', ''),
    ('("蔚州", ["蔚州衛"], "州",', '("蔚州", [], "州",'),
])
patch("pipeline/gazetteer/rows_b.py", [
    ('("海寧縣", [], "縣", "浙江", "杭州府", "浙江省海寧市", 120.68, 30.53, "county", "low"),\n', ''),
    ('("朝鮮國", ["王京", "漢城"], "外國", "外國", "", "韓國首爾", 126.98, 37.57, "city", "high"),\n', ''),
])
print("ALL PATCHED")
