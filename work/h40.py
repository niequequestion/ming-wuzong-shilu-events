import json, sys
sys.stdout.reconfigure(encoding="utf-8")
# 卷39：補上「崇文」（崇文門，撞卷三十八王珣子之名）
fp = "data/review/fixes/juan_039.json"
d = json.load(open(fp, encoding="utf-8"))
for f in d["fixes"]:
    if f["entry"] == "WZ039-039":
        if "崇文" not in f["skip_candidates"]:
            f["skip_candidates"].append("崇文")
        f["note"] = f["note"].rstrip("。") + "；「崇文」係「崇文門外」截字（卷三十八王珣子崇文另是一人），不補。"
json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# 卷40：原文「蜀府華陽王賓泟」，應還原全名賓泟（與卷三十五補標一致），不另立「華陽王」
fp = "data/review/fixes/juan_040.json"
d = json.load(open(fp, encoding="utf-8"))
for f in d["fixes"]:
    if f["entry"] == "WZ040-003":
        print("原對象:", json.dumps(f, ensure_ascii=False))
        for k in ("add_main", "add_other", "remove_main", "remove_other", "remove_persons_new", "persons_new"):
            f.pop(k, None)
        f["add_main"] = [{"name": "賓泟", "as": "華陽王賓泟", "title": "華陽王", "action": "奏"}]
        f["remove_main"] = ["華陽王"]
        f["remove_other"] = ["華陽王"]
        f["persons_new"] = [{"name": "賓泟", "type": "宗室", "aliases": ["華陽王"], "origin": "", "zi": "", "career": [], "note": "蜀府華陽王；全書通行以全名賓泟掛接（卷三十五）"}]
        f["note"] = "原文明作「蜀府華陽王賓泟」，還原全名賓泟（與卷三十五補標一致），刪去按詞表另立的「華陽王」號"
json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
w = json.load(open("work/juan_040.json", encoding="utf-8"))
print("卷40 詞表有賓泟/華陽王:", [p["name"] for p in w["known_persons"] if p["name"] in ("賓泟", "華陽王")])
