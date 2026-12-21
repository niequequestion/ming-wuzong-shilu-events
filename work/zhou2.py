import json, sys
sys.stdout.reconfigure(encoding="utf-8")
rows = {json.loads(l)["entry_id"]: json.loads(l) for l in open("data/entries.jsonl", encoding="utf-8")}
for eid in ("WZ008-030", "WZ009-050", "WZ023-003", "WZ008-084"):
    t = rows[eid]["text"]
    print("==", eid, len(t))
    print(t[:420])
P = json.load(open("data/persons.json", encoding="utf-8"))
ps = P["persons"] if isinstance(P, dict) else P
print("persons.json 类型:", type(P).__name__, len(ps), "| 顶层键:", list(P.keys())[:8] if isinstance(P, dict) else "")
for p in ps:
    if p["name"] in ("孔子", "恭讓章皇后", "睦㰂", "胡善祥", "周王", "朱睦㰂"):
        print(json.dumps(p, ensure_ascii=False)[:600])
# 各卷釋奠條是否掛孔子
evs = [json.loads(l) for l in open("data/events.jsonl", encoding="utf-8")]
print("事件样例键:", list(evs[0].keys()))
