# -*- coding: utf-8 -*-
"""final_stats.py —— 全書版報告用的統計數字：python -I work/final_stats.py → work/final_stats.txt"""
import collections
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
out = []
P = lambda *a: out.append(" ".join(str(x) for x in a))  # noqa: E731


def jl(fp):
    return [json.loads(l) for l in fp.read_text(encoding="utf-8").splitlines() if l.strip()]


def load(fp):
    return json.loads(fp.read_text(encoding="utf-8"))


# ---- 條、卷首 ----
entries = jl(ROOT / "data" / "entries.jsonl")
P("條數", len(entries))
P("條日期精度", collections.Counter(e["date"].get("precision") for e in entries))
cat = load(ROOT / "data" / "raw" / "catalog.json") if (ROOT / "data" / "raw" / "catalog.json").exists() else {}
P("catalog 類型", type(cat).__name__, (list(cat.keys())[:5] if isinstance(cat, dict) else len(cat)))

# ---- 事件 ----
events = jl(ROOT / "data" / "events.jsonl")
P("事件數", len(events))
P("涉及條數", len({e["entry_id"] for e in events}))
P("每條事件數分佈", sorted(collections.Counter(collections.Counter(e["entry_id"] for e in events).values()).items())[:12])
P("事件類型", sorted(collections.Counter(e["type"] for e in events).items(), key=lambda x: -x[1]))
fl = collections.Counter()
for e in events:
    for f in e.get("flags") or []:
        fl[f] += 1
P("事件標記", sorted(fl.items(), key=lambda x: -x[1]))
P("emperor 事件", sum(1 for e in events if e.get("emperor")))
P("無人物事件", sum(1 for e in events if not e.get("persons")))
P("無地點事件", sum(1 for e in events if not e.get("places")))
P("日期精度", collections.Counter(e["date"].get("precision") for e in events))
yr = collections.Counter(e["date"].get("year_ce") for e in events)
P("逐年事件數", sorted(yr.items(), key=lambda x: (x[0] is None, x[0])))
natt = collections.Counter()
for e in events:
    for pid, p in (e.get("persons") or {}).items():
        natt[p.get("role")] += 1
P("人物掛接次數（按 role）", natt)

# ---- 人物 ----
persons = load(ROOT / "data" / "persons.json")
pv = list(persons.values()) if isinstance(persons, dict) else persons
P("人物數", len(pv))
P("人物記錄鍵", sorted(pv[0].keys()))
P("人物類型", sorted(collections.Counter(p.get("type") for p in pv).items(), key=lambda x: -x[1]))
P("泛稱人物", sum(1 for p in pv if p.get("generic")))
P("同名拆分人物（namesake_group）", sum(1 for p in pv if p.get("namesake_group")),
  "組數", len({p.get("namesake_group") for p in pv if p.get("namesake_group")}))
P("帶別名的人物", sum(1 for p in pv if p.get("aliases")), "別名總數", sum(len(p.get("aliases") or []) for p in pv))
P("帶籍貫", sum(1 for p in pv if p.get("origin")), "帶字", sum(1 for p in pv if p.get("zi")), "帶履歷", sum(1 for p in pv if p.get("career")))
P("帶備註", sum(1 for p in pv if p.get("note") or p.get("notes")))
P("disambig 非空", sum(1 for p in pv if p.get("disambig")))
ne = sorted((p.get("n_events") or 0 for p in pv), reverse=True)
P("事件數最多的前 30 人", [(p.get("display") or p.get("name"), p.get("n_events")) for p in sorted(pv, key=lambda p: -(p.get("n_events") or 0))[:30]])
P("只掛 1 次的人物", sum(1 for n in ne if n == 1))

# ---- 地點 ----
places = load(ROOT / "data" / "places.json")
plv = list(places.values()) if isinstance(places, dict) else places
P("地點數", len(plv))
P("地點記錄鍵", sorted(plv[0].keys()))
geo0 = plv[0].get("geo") or {}
P("geo 鍵", sorted(geo0.keys()) if isinstance(geo0, dict) else type(geo0))


def g(p, k):
    g_ = p.get("geo") or {}
    return g_.get(k) if isinstance(g_, dict) else p.get(k)


P("地點類型", sorted(collections.Counter(g(p, "type") or p.get("type") for p in plv).items(), key=lambda x: -x[1]))
P("定位狀態", collections.Counter(("已定位" if g(p, "lng") not in (None, "") else "未定位") for p in plv))
P("精度", collections.Counter(g(p, "precision") for p in plv))
P("把握度", collections.Counter(g(p, "confidence") for p in plv))
P("布政司／區域", sorted(collections.Counter(g(p, "region") or g(p, "ming_region") for p in plv).items(), key=lambda x: -x[1]))
pe = collections.Counter()
for e in events:
    for lid in e.get("places") or []:
        pe[lid] += 1
name_of = {p["id"]: p.get("name") for p in plv}
P("事件數最多的前 30 地", [(name_of.get(i), n) for i, n in pe.most_common(30)])

# ---- 覆蓋報告摘要 ----
cs = ROOT / "data" / "reports" / "coverage_summary.json"
if cs.exists():
    c = load(cs)
    P("coverage_summary 鍵", list(c.keys())[:40])

# ---- 補標統計 ----
fix_dir = ROOT / "data" / "review" / "fixes"
cnt = collections.Counter()
nfiles = 0
for fp in sorted(fix_dir.glob("juan_*.json")):
    d = load(fp)
    if not d.get("fixes"):
        continue
    nfiles += 1
    for f in d["fixes"]:
        for k in ("add_main", "add_other", "add_places", "persons_new", "skip_candidates", "remove_main", "remove_other", "remove_places", "add_flags"):
            v = f.get(k)
            if v:
                cnt[k] += len(v)
        if f.get("skip"):
            cnt["skip"] += 1
P("補標文件數", nfiles, "補標對象數", sum(1 for fp in fix_dir.glob("juan_*.json") for _ in load(fp).get("fixes", [])), dict(cnt))
ft = ROOT / "data" / "review" / "fix_tasks"
tasks = {fp.name: len(load(fp).get("tasks", load(fp) if isinstance(load(fp), list) else [])) for fp in sorted(ft.glob("juan_*.json"))}
P("fix_tasks 非空", {k: v for k, v in tasks.items() if v})
P("fix_tasks 文件數", len(tasks))
P("issues.jsonl 條數", len(jl(ROOT / "data" / "review" / "issues.jsonl")))

# ---- 批次狀態 ----
bs = ROOT / "work" / "batch_state.json"
if bs.exists():
    b = load(bs)
    vols = b.get("volumes") or {}
    P("batch_state 鍵", [k for k in b.keys() if k != "volumes"])
    P("batch_state 狀態計數", collections.Counter((x.get("status") if isinstance(x, dict) else x) for x in vols.values()))
    rounds = 0
    if isinstance(vols, dict):
        for x in vols.values():
            if isinstance(x, dict):
                rounds += x.get("rounds") or x.get("fix_rounds") or 0
    P("rounds 合計", rounds)
    for k in b:
        if k != "volumes" and not isinstance(b[k], (dict, list)):
            P("  ", k, "=", b[k])

# ---- 重切 ----
rs = ROOT / "data" / "reports" / "resplit_report.json"
if rs.exists():
    r = load(rs)
    P("resplit_report 類型", type(r).__name__)
    if isinstance(r, dict):
        P("resplit_report 鍵", list(r.keys())[:20])
        for k, v in r.items():
            if not isinstance(v, (dict, list)):
                P("  ", k, "=", v)
    P(json.dumps(r, ensure_ascii=False)[:3000])

# ---- 解析異常 ----
pa = ROOT / "data" / "reports" / "parse_anomalies.json"
if pa.exists():
    r = load(pa)
    if isinstance(r, dict):
        for k, v in r.items():
            P("parse_anomalies", k, "=", (len(v) if isinstance(v, (list, dict)) else v))

# ---- 人物表清洗統計 ----
ov = load(ROOT / "data" / "review" / "person_overrides.json")
P("person_overrides 各鍵條數", {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in ov.items() if k != "說明"})
for nm in ("namesake_review", "junk_review", "conflate_review", "geo_review"):
    n_in = n_out = n_items = 0
    verdicts = collections.Counter()
    for fp in sorted((ROOT / "data" / "review" / nm).glob("in_*.json")):
        n_in += 1
    for fp in sorted((ROOT / "data" / "review" / nm).glob("out_*.json")):
        n_out += 1
        d = load(fp)
        if isinstance(d, list):
            n_items += len(d)
            for it in d:
                if isinstance(it, dict):
                    verdicts[it.get("verdict")] += 1
    P(nm, "in", n_in, "out", n_out, "items", n_items, dict(verdicts))
pm = ROOT / "data" / "review" / "person_merges.json"
if pm.exists():
    d = load(pm)
    P("person_merges", type(d).__name__, (len(d) if isinstance(d, (list, dict)) else d))
    if isinstance(d, dict):
        P("person_merges 鍵", {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in d.items()})
for nm in ("persons_namesakes.json", "persons_type_conflict.json", "places_ambiguous.json", "places_unlocated.json", "geo_unresolved.json", "place_overrides.json", "sweep_flags.json", "resplit_overrides.json"):
    fp = ROOT / "data" / "review" / nm
    if fp.exists():
        d = load(fp)
        P(nm, (len(d) if isinstance(d, (list, dict)) else d), (list(d.keys())[:8] if isinstance(d, dict) else ""))

# ---- 抽取結果裏的標記、備註 ----
ex_dir = ROOT / "data" / "extracted"
n_ex = 0
efl = collections.Counter()
sub = collections.Counter()
notes = 0
for fp in sorted(ex_dir.glob("juan_*.json")):
    if fp.name.endswith(".status.json"):
        continue
    n_ex += 1
    d = load(fp)
    for ev in d.get("entries", []):
        if not isinstance(ev, dict):
            continue
        for e in ev.get("events", []):
            for f in e.get("flags") or []:
                efl[f] += 1
            sub[(e.get("type"), e.get("subtype"))] += 1
            if e.get("note") or e.get("notes"):
                notes += 1
P("抽取文件數", n_ex, "標記", dict(efl), "帶備註事件", notes)
P("子類數", len(sub), "前 40 子類", sub.most_common(40))

(ROOT / "work" / "final_stats.txt").write_text("\n".join(out), encoding="utf-8")
print("ok", len(out))
