import json, sys
sys.stdout.reconfigure(encoding="utf-8")
fp = "data/review/fixes/juan_008.json"
x = json.load(open("data/extracted/juan_008.json", encoding="utf-8"))
for eid, r in x["entries"].items():
    used = {p["name"] for ev in r["events"] for p in ev["main"] + ev["other"]}
    reg = {p["name"] for p in r.get("persons_new", [])}
    if used & {"周王", "胡善祥"} or reg & {"周王", "胡善祥"}:
        print(eid, "用到:", sorted(used & {"周王", "胡善祥"}), "登記:", sorted(reg & {"周王", "胡善祥"}))
w = json.load(open("work/juan_008.json", encoding="utf-8"))
print("卷8 詞表裡有周王/胡善祥/睦㰂/孔子/恭讓章皇后:", [p["name"] for p in w["known_persons"] if p["name"] in {"周王", "胡善祥", "睦㰂", "孔子", "恭讓章皇后"}])
d = json.load(open(fp, encoding="utf-8"))
fx = {f["entry"]: f for f in d["fixes"]}
fx["WZ008-030"]["persons_new"] = [{"name": "孔子", "type": "其他", "aliases": ["先師", "先師孔子"], "origin": "", "zi": "", "career": [],
                                  "note": "釋奠所祭之先師；本條原文只作「先師」"}]
fx["WZ008-061"]["persons_new"] = [{"name": "睦㰂", "type": "宗室", "aliases": ["周王"], "origin": "", "zi": "", "career": ["周悼王安㶇之子，襲封周王"],
                                  "note": "本條原文只作「周王」；據本書「周王睦㰂」諸條（卷四、卷十）定為其人"}]
fx["WZ008-084"]["persons_new"] = [{"name": "恭讓章皇后", "type": "女性", "aliases": ["胡善祥"], "origin": "", "zi": "", "career": [],
                                  "note": "宣宗恭讓章皇后胡氏，以諡號行；本條原文作「恭讓章皇后」"}]
json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("已寫入")
