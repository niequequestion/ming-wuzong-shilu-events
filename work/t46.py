import json, sys
sys.stdout.reconfigure(encoding="utf-8")
w = json.load(open("work/juan_046.json", encoding="utf-8"))
kp = w["known_persons"]
print("詞表總數", len(kp), "| 工作檔字節", len(json.dumps(w, ensure_ascii=False).encode("utf-8")))
new = [p for p in kp if "juan_range" in p]
print("新增", len(new))
for p in new[:60]:
    print(json.dumps(p, ensure_ascii=False))
