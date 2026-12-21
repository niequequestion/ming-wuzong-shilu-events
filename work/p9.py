import json, sys
sys.stdout.reconfigure(encoding="utf-8")
fp = "data/review/fixes/juan_009.json"
d = json.load(open(fp, encoding="utf-8"))
for f in d["fixes"]:
    if f["entry"] == "WZ009-050":
        print(json.dumps(f, ensure_ascii=False))
        f.pop("remove_other", None)
        f["add_other"] = [{"name": "孔子", "as": "先師", "title": "先師", "action": "受"}]
        f["skip_candidates"] = [s for s in f.get("skip_candidates", []) if s != "孔子"]
        f["persons_new"] = [{"name": "孔子", "type": "其他", "aliases": ["先師", "先師孔子"], "origin": "", "zi": "", "career": [], "note": "視學釋奠所祭之先師；本條原文只作「先師」"}]
        f["note"] = "儀注中上拜于先師神位前，受祭者即孔子（與卷八、十、十一、十六、二十三釋奠條掛法一致），補掛為受祭對象並登記"
json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("已寫入")
