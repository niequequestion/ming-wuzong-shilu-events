# -*- coding: utf-8 -*-
"""重切後的一次性修補：卷154 跨條副本改寫；四卷首條備註加重切說明。"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
NOTE = "本卷錄文原無分條符號，由程序據句首干支重切；以下抽取備註寫於重切之前，其中「句N」是重切前整卷的句序"
for j in (154, 155, 156, 161):
    p = f"data/extracted/juan_{j:03d}.json"
    d = json.load(open(p, encoding="utf-8"))
    first = d["entries"][f"WZ{j:03d}-001"]
    if not first["issues"] or first["issues"][0] != NOTE:
        first["issues"] = [NOTE] + first["issues"]
    if j == 154:
        r = d["entries"]["WZ154-013"]
        ev = r["events"][0]
        ev.update({"type": "官員卒附傳", "subtype": "王鼎被論乞休卒", "flags": ["uncertain_text"], "time_note": "",
                   "summary": "四川雅州，言者再論王鼎姦貪大著，鼎不自安，遂乞休，至是卒，賜祭葬如例。",
                   "places": ["雅州"]})
        r["issues"] = [i for i in r["issues"] if "跨條事件" not in i]
        print("154-013:", [(p["name"], p["as"], p["title"], p["action"]) for p in ev["main"]], ev["other"])
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("done")
