# -*- coding: utf-8 -*-
import collections, json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
load = lambda fp: json.loads(fp.read_text(encoding="utf-8"))
out = []
P = lambda *a: out.append(" ".join(str(x) for x in a))
c = collections.Counter(); n_merge = 0; names_merge = []
for fp in sorted((ROOT / "data/review/namesake_review").glob("out_*.json")):
    for it in load(fp):
        vs = [r.get("verdict") for r in it.get("ruling") or []]
        for v in vs: c[v] += 1
        if any(v in ("same", "merge") for v in vs):
            n_merge += 1; names_merge.append((it["name"], vs))
P("namesake ruling verdicts", dict(c), "合併的姓名數", n_merge, names_merge[:12])
ov = load(ROOT / "data/review/person_overrides.json")
P("merge_class 樣本", json.dumps(ov["merge_class"][:3] if isinstance(ov["merge_class"], list) else list(ov["merge_class"].items())[:3], ensure_ascii=False)[:500])
P("split_at 數", len(ov["split_at"]), "generated", sum(1 for v in ov["split_at"].values() for r in (v if isinstance(v, list) else [v]) if str(r.get("note","")).startswith(("同名覆核","主控補列"))), "hand", sum(1 for v in ov["split_at"].values() for r in (v if isinstance(v, list) else [v]) if not str(r.get("note","")).startswith(("同名覆核","主控補列"))))
rows = unres = npl = 0; conf = collections.Counter(); prec = collections.Counter()
for fp in sorted((ROOT / "data/review/geo_review").glob("out_*.json")):
    d = load(fp)
    rows += len(d.get("rows") or []); unres += len(d.get("unresolved") or []); npl += len(d.get("not_place") or [])
    for r in d.get("rows") or []:
        conf[r.get("confidence")] += 1; prec[r.get("precision")] += 1
P("geo rows", rows, "unresolved", unres, "not_place", npl, "conf", dict(conf), "prec", dict(prec))
pl = load(ROOT / "data/places.json")
plv = list(pl.values()) if isinstance(pl, dict) else pl
for p in plv:
    if p.get("ambiguous"):
        g = p["geo"]
        P("ambiguous", p["id"], p["name"], g.get("lng"), g.get("lat"), g.get("modern"), g.get("confidence"), p.get("n_events"))
unl = [p for p in plv if not ((p.get("geo") or {}).get("lng"))]
P("未定位", len(unl), "其中有事件", sum(1 for p in unl if p.get("n_events")), "事件合計", sum(p.get("n_events") or 0 for p in unl))
P("未定位前 15", [(p["name"], p.get("n_events")) for p in sorted(unl, key=lambda p: -(p.get("n_events") or 0))[:15]])
ps = load(ROOT / "data/persons.json")
pv = list(ps.values()) if isinstance(ps, dict) else ps
P("disambig 樣本", [p["display"] for p in pv if p.get("disambig")][:10])
ng = collections.Counter(p.get("namesake_group") for p in pv if p.get("namesake_group"))
P("namesake_group 類型", type(next((p.get("namesake_group") for p in pv if p.get("namesake_group")), None)).__name__, json.dumps(next((p.get("namesake_group") for p in pv if p.get("namesake_group")), None), ensure_ascii=False)[:200])
sp = collections.Counter()
for n, v in ov["split_at"].items():
    sp[len(v if isinstance(v, list) else [v])] += 1
P("split_at 每名規則數分佈", dict(sp))
(ROOT / "work/final_stats3.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
