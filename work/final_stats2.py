# -*- coding: utf-8 -*-
"""final_stats2.py —— 補充統計：同名覆核、地名考訂、重切、輪次。python -I work/final_stats2.py → work/final_stats2.txt"""
import collections
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
out = []
P = lambda *a: out.append(" ".join(str(x) for x in a))  # noqa: E731
load = lambda fp: json.loads(fp.read_text(encoding="utf-8"))  # noqa: E731


def keys_of(d):
    return collections.Counter(k for it in d for k in (it.keys() if isinstance(it, dict) else []))


# ---- 同名覆核 ----
d = []
for fp in sorted((ROOT / "data/review/namesake_review").glob("out_*.json")):
    d += load(fp) if isinstance(load(fp), list) else []
P("namesake out 鍵", keys_of(d))
P("namesake 樣本", json.dumps(d[:2], ensure_ascii=False)[:800])
for k in ("verdict", "decision", "same", "result"):
    if any(k in it for it in d if isinstance(it, dict)):
        P("namesake", k, collections.Counter(str(it.get(k)) for it in d if isinstance(it, dict)))

# ---- 可疑人物覆核 ----
d = []
for fp in sorted((ROOT / "data/review/junk_review").glob("out_*.json")):
    d += load(fp) if isinstance(load(fp), list) else []
P("junk out 鍵", keys_of(d), "verdict", collections.Counter(it.get("verdict") for it in d))

# ---- 併人覆核 ----
d = []
for fp in sorted((ROOT / "data/review/conflate_review").glob("out_*.json")):
    d += load(fp) if isinstance(load(fp), list) else []
P("conflate out 鍵", keys_of(d), "verdict", collections.Counter(it.get("verdict") for it in d))
P("conflate mixed 分組數", sum(len(it.get("groups") or []) for it in d if it.get("verdict") == "mixed"),
  "事件數", sum(len(g.get("evs") or []) for it in d if it.get("verdict") == "mixed" for g in it.get("groups") or []))
d_in = []
for fp in sorted((ROOT / "data/review/conflate_review").glob("in_*.json")):
    x = load(fp)
    d_in += x if isinstance(x, list) else x.get("items", [])
P("conflate in 項數", len(d_in), "鍵", keys_of(d_in), "樣本", json.dumps(d_in[:1], ensure_ascii=False)[:500])

# ---- 地名考訂 ----
d = []
for fp in sorted((ROOT / "data/review/geo_review").glob("out_*.json")):
    x = load(fp)
    d += x if isinstance(x, list) else [x]
P("geo out 類型", type(d[0]).__name__ if d else None, "項數", len(d), "鍵", keys_of(d))
P("geo 樣本", json.dumps(d[:2], ensure_ascii=False)[:900])
for k in ("verdict", "decision", "status", "located", "kind"):
    if any(k in it for it in d if isinstance(it, dict)):
        P("geo", k, collections.Counter(str(it.get(k))[:40] for it in d if isinstance(it, dict)))
gu = load(ROOT / "data/review/geo_unresolved.json")
P("geo_unresolved 類型", type(gu).__name__, len(gu), json.dumps(gu, ensure_ascii=False)[:400])
po = load(ROOT / "data/review/place_overrides.json")
P("place_overrides not_place", len(po.get("not_place") or []), json.dumps(po.get("not_place"), ensure_ascii=False)[:600])
gh = ROOT / "data/review/geo_hand.json"
if gh.exists():
    g = load(gh)
    P("geo_hand", {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in g.items()})
rd = ROOT / "pipeline/gazetteer/rows_d.py"
if rd.exists():
    import re
    txt = rd.read_text(encoding="utf-8")
    P("rows_d 行數（粗數）", len(re.findall(r"^\s*\{\s*\"name\"|^\s*\(\s*\"", txt, re.M)), "文件大小", len(txt))
pu = load(ROOT / "data/review/places_unlocated.json")
P("places_unlocated 類型", type(pu).__name__, len(pu), json.dumps(pu, ensure_ascii=False)[:300])
pa = load(ROOT / "data/review/places_ambiguous.json")
P("places_ambiguous", json.dumps(pa, ensure_ascii=False)[:600])

# ---- 重切 ----
r = load(ROOT / "data/reports/resplit_report.json")
tot = collections.Counter()
for j, v in r.items():
    for k in ("rejected", "forced", "overridden", "cross_events"):
        tot[k] += len(v.get(k) or [])
    tot["n_entries_before"] += v["n_entries"][0]
    tot["n_entries_after"] += v["n_entries"][1]
P("resplit 合計", dict(tot))
ro = load(ROOT / "data/review/resplit_overrides.json")
P("resplit_overrides", {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in ro.items()})
for j, v in r.items():
    P(" ", j, "rejected", [(x["raw"], x["snippet"][:14]) for x in v.get("rejected") or []], "forced", [x["raw"] for x in v.get("forced") or []],
      "overridden", v.get("overridden"), "cross", [(c["entry"], c["orig_sents"], c["sents"]) for c in v.get("cross_events") or []], v["n_entries"])

# ---- 批次狀態、輪次 ----
b = load(ROOT / "work/batch_state.json")
P("batch_state rounds 類型", type(b["rounds"]).__name__, json.dumps(b["rounds"], ensure_ascii=False)[:300])
v0 = next(iter(b["volumes"].values())) if isinstance(b["volumes"], dict) else b["volumes"][0]
P("volume 記錄樣本", json.dumps(v0, ensure_ascii=False)[:400])
P("重掃後補標派出卷次", sum(b["rounds"].values()), "分佈", sorted(collections.Counter(b["rounds"].values()).items()))
P("agents 登記數", len(b.get("agents") or {}))

# ---- 補標文件按卷統計 ----
fx = ROOT / "data/review/fixes"
per = {}
for fp in sorted(fx.glob("juan_*.json")):
    d = load(fp)
    c = collections.Counter()
    for f in d.get("fixes", []):
        for k in ("add_main", "add_other", "add_places", "persons_new", "skip_candidates"):
            if f.get(k):
                c[k] += len(f[k])
        if f.get("skip"):
            c["skip"] += 1
    per[int(fp.stem[5:])] = c
P("補標對象最多的前 10 卷", sorted(((j, sum(c.values())) for j, c in per.items()), key=lambda x: -x[1])[:10])
P("只含 skip 的卷數", sum(1 for c in per.values() if not (c["add_main"] or c["add_other"] or c["add_places"])))

# ---- 解析異常 ----
pa = load(ROOT / "data/reports/parse_anomalies.json")
if isinstance(pa, list):
    P("parse_anomalies 條數", len(pa), "鍵", keys_of(pa))
    for k in ("kind", "type", "category"):
        if any(k in it for it in pa if isinstance(it, dict)):
            P("parse_anomalies", k, dict(collections.Counter(str(it.get(k)) for it in pa if isinstance(it, dict))))
    P("parse_anomalies 樣本", json.dumps(pa[:2], ensure_ascii=False)[:400])
else:
    P("parse_anomalies", {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in pa.items()})
isj = [json.loads(l) for l in (ROOT / "data/review/issues.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
P("issues 樣本", json.dumps(isj[:2], ensure_ascii=False)[:500], "鍵", keys_of(isj))
for k in ("kind", "type", "level", "juan"):
    if any(k in it for it in isj):
        c = collections.Counter(str(it.get(k)) for it in isj)
        P("issues", k, (c.most_common(12) if len(c) > 12 else dict(c)))

(ROOT / "work/final_stats2.txt").write_text("\n".join(out), encoding="utf-8")
print("ok", len(out))
