# -*- coding: utf-8 -*-
"""geo_rows.py —— 把未定位地名的考訂結果變成地名坐標表的一批：python -I work/geo_rows.py

讀 data/review/geo_review/out_*.json 的 rows，寫成 pipeline/gazetteer/rows_d.py（供 build_seed.py 併入）；
已經在核心層裡（名字或別名相同）的不再重複；not_place 的名字寫進 data/review/place_overrides.json，
由 s5_merge.py 從事件的地點裡剔除（它們是衙門機構名或誤記，不是地方）；unresolved 寫進 data/review/geo_unresolved.json。
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "review" / "geo_review"
seed = json.loads((ROOT / "pipeline" / "gazetteer" / "places_seed.json").read_text(encoding="utf-8"))
# 上一版 rows_d.py 裡的名字也來自考訂，不算「核心層已有」（否則重跑時會被自己擋掉）
sys.path.insert(0, str(ROOT / "pipeline" / "gazetteer"))
old_d = set()
if (ROOT / "pipeline" / "gazetteer" / "rows_d.py").exists():
    import importlib
    import rows_d
    importlib.reload(rows_d)
    old_d = {r[0] for r in rows_d.ROWS}
have = set()
for g in seed:
    if g["name"] not in old_d:
        have.add(g["name"])
        have.update(g.get("aliases") or [])
rows, skipped, not_place, unresolved = [], [], {}, []
seen = set()
# 人工補正（data/review/geo_hand.json）：考訂員判為非地名而按體例應著錄的，先收進來、優先於考訂員的裁定
hand_fp = ROOT / "data" / "review" / "geo_hand.json"
hand = json.loads(hand_fp.read_text(encoding="utf-8")) if hand_fp.exists() else {}
for r in hand.get("rows") or []:
    nm = r["name"]
    seen.add(nm)
    rows.append((nm, list(r.get("aliases") or []), r["type"], r["region"], r.get("prefecture") or "", r["modern"],
                 float(r["lng"]), float(r["lat"]), r["precision"], r["confidence"]))
# 泛稱的祭祀用語、不在地圖上打點：宗廟（即太廟）、几筵（靈座）、耤田（籍田之禮）——考訂員雖著錄，這裡不收進地名表
SKIP = {"宗廟", "几筵", "几筵殿", "耤田", "社稷", "天地"}
files = sorted(D.glob("out_*.json"))
for fp in files:
    out = json.loads(fp.read_text(encoding="utf-8"))
    for r in out.get("rows") or []:
        nm = r["name"]
        if nm in SKIP:
            skipped.append((nm, "泛稱，不收"))
            continue
        if nm in seen:
            skipped.append((nm, "重複出現"))
            continue
        if nm in have:
            skipped.append((nm, "核心層已有"))
            continue
        seen.add(nm)
        rows.append((nm, list(r.get("aliases") or []), r["type"], r["region"], r.get("prefecture") or "", r["modern"],
                     float(r["lng"]), float(r["lat"]), r["precision"], r["confidence"]))
    for r in out.get("not_place") or []:
        not_place[r["name"]] = r.get("reason", "")
    for r in out.get("unresolved") or []:
        unresolved.append(r)
for nm in hand.get("not_place_undo") or []:      # 人工裁定為地名的，從非地名清單撤回
    not_place.pop(nm, None)
# 人工撤銷考訂員著錄的坐標（「鄉賢祠」各地文廟皆有，不當定在一處）：從 rows_d 里去掉，該名字保持未定位
drop = set(hand.get("drop") or [])
for nm in sorted(drop & {r[0] for r in rows}):
    skipped.append((nm, "人工撤銷（geo_hand.json drop）"))
rows = [r for r in rows if r[0] not in drop]
not_in_rows = sorted(nm for nm in hand.get("not_place_undo") or [] if nm not in seen)
if not_in_rows:
    print("!! geo_hand.json 的 not_place_undo 裡有名字沒有對應的 rows：", not_in_rows)

# 別名與本表另一條的名字相同（「姚源」與「姚源洞」互為別名）→ 去掉該別名，免得地名匹配時兩條相爭
rows = [(r[0], r[1], "衙署學校" if r[2] == "衙署" else r[2], *r[3:]) for r in rows]     # 與核心層的類型名一致（回查時不作地名掃描）
own_names = {r[0] for r in rows}
rows = [(r[0], [a for a in r[1] if a not in own_names], *r[2:]) for r in rows]

header = '''# -*- coding: utf-8 -*-
"""rows_d.py —— 地點坐標考訂層：原未定位地名經逐個考訂後的今地坐標（由 work/geo_rows.py 自 data/review/geo_review/ 生成，勿手改）。

每行：(規範名, [別名], 類型, 明代布政司／直隸, 所屬府州衛鎮, 今地, 經度, 緯度, precision, confidence)。
坐標為考訂近似值（WGS84），把握程度見 confidence；考訂依據見 data/review/geo_review/out_*.json。
"""

ROWS = [
'''
body = "".join(
    f"({json.dumps(r[0], ensure_ascii=False)}, {json.dumps(r[1], ensure_ascii=False)}, {json.dumps(r[2], ensure_ascii=False)}, "
    f"{json.dumps(r[3], ensure_ascii=False)}, {json.dumps(r[4], ensure_ascii=False)}, {json.dumps(r[5], ensure_ascii=False)}, "
    f"{r[6]:.3f}, {r[7]:.3f}, {json.dumps(r[8])}, {json.dumps(r[9])}),\n" for r in rows)
(ROOT / "pipeline" / "gazetteer" / "rows_d.py").write_text(header + body + "]\n", encoding="utf-8")
(ROOT / "data" / "review" / "place_overrides.json").write_text(
    json.dumps({"說明": "地名人工裁定。not_place：被登記成地名而其實不是地方的名字（衙門機構名、誤記），合併時從事件地點裡剔除；"
                        "裁定依據見 data/review/geo_review/out_*.json。", "not_place": not_place}, ensure_ascii=False, indent=1),
    encoding="utf-8")
(ROOT / "data" / "review" / "geo_unresolved.json").write_text(json.dumps(unresolved, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"考訂結果文件 {len(files)} 份；寫入 rows_d.py {len(rows)} 條；已有而跳過 {len(skipped)} 個；"
      f"非地名 {len(not_place)} 個；未定 {len(unresolved)} 個")
for nm, why in skipped[:20]:
    print("  跳過:", nm, why)
