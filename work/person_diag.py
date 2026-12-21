# -*- coding: utf-8 -*-
"""person_diag.py —— 人物表診斷（全書清洗前用）：python -I work/person_diag.py > work/person_diag.log

輸出三張清單到 work/person_diag.txt：
  A. 回查候選名的來源：候選名 → 所屬人物（本名或別名）、出現條數／已掛條數
  B. 疑似「詞語被登記成人物」：本名首字不是姓氏、含數字或虛詞、高頻誤報
  C. 別名污染：出現條數遠多於已掛條數的別名
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import s5_merge as M  # noqa: E402
import s6_check_coverage as S6  # noqa: E402

persons = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
events = M.load_jsonl(ROOT / "data" / "events.jsonl")
entries = M.load_jsonl(ROOT / "data" / "entries.jsonl")
text_of = {x["entry_id"]: x["text"].translate(M.CHAR_FIX) for x in entries}
prec = {p["id"]: p for p in persons}

# 每個人掛在哪些條
linked = defaultdict(set)
for e in events:
    for r in list(e["main"]) + list(e["other"]):
        linked[r].add(e["entry_id"])

# 每個字串出現在哪些條
appear = defaultdict(set)
strs = set()
for p in persons:
    strs.add(p["name"])
    strs.update(a for a in p.get("aliases", []) if len(a) >= 2)
strs_by_len = sorted(strs, key=len, reverse=True)
for eid, t in text_of.items():
    for s in strs_by_len:
        if s in t:
            appear[s].add(eid)

out = []

# ── A. 回查候選名 ─────────────────────────────────────────────
cand = Counter()
cand_vols = defaultdict(set)
tdir = ROOT / "data" / "review" / "fix_tasks"
for fp in tdir.glob("juan_*.json"):
    t = json.loads(fp.read_text(encoding="utf-8"))
    for e in t["entries"]:
        for nm in e.get("person_candidates", []):
            cand[nm] += 1
            cand_vols[nm].add(t["juan"])
owner = defaultdict(list)
for p in persons:
    owner[p["name"]].append(p)
    for a in p.get("aliases", []):
        owner[a].append(p)
out.append("A. 回查候選名（%d 個）：候選×次數 [出現條數/已掛條數] 所屬人物（編碼 類型 事件數）" % len(cand))
for nm, n in cand.most_common():
    ows = owner.get(nm, [])
    desc = "；".join(f"{q['name']}({q['id']} {q.get('type')} {q.get('n_events')})" for q in ows) or "（無所屬）"
    out.append(f"{nm}×{n} [{len(appear[nm])}/{sum(len(linked[q['id']]) for q in ows)}] {desc}  卷{sorted(cand_vols[nm])[:12]}")

# ── B. 疑似詞語 ──────────────────────────────────────────────
_src = (ROOT / "pipeline" / "s6_check_coverage.py").read_text(encoding="utf-8")
_m = re.search(r'SURNAMES = set\(\s*((?:"[^"]*"\s*)+)\)', _src)
SUR = set("".join(json.loads(t) for t in re.findall(r'"[^"]*"', _m.group(1)))) | set("朱")
_m = re.search(r'NONHAN = set\("([^"]*)"\)', _src)
NONHAN = set(_m.group(1))
DIG = set("一二三四五六七八九十百千萬億兩")
FUNC = set("之者也矣焉哉等俱皆以其而于於乃遂則與及為謂曰有無不未非莫")
out.append("")
out.append("B. 疑似詞語被登記成人物")
b1, b2, b3 = [], [], []
for p in persons:
    nm = p["name"]
    if p.get("generic") or len(nm) < 2:
        continue
    tag = f"{p['id']} {nm} {p.get('type')} 事件{p.get('n_events')} 卷{p.get('first_juan')}-{p.get('last_juan')}"
    if nm[0] not in SUR and not re.search(r"[阿哈失別卜帖脫滿速魯臺孛虎忽禪溫察罕赤朵俺把來虎]", nm[:2]):
        b1.append(tag)
    if any(ch in DIG for ch in nm) or any(ch in FUNC and ch not in "于" for ch in nm):
        b2.append(tag)
    # 出現很多條卻幾乎沒掛上（已掛不到出現的三分之一、出現 ≥ 8 條）
    a, l = len(appear[nm]), len(linked[p["id"]])
    if a >= 8 and l * 3 < a:
        b3.append(f"{tag} 出現{a}/已掛{l}")
out.append("B1 本名首字非姓氏（%d）：" % len(b1))
out.append("；".join(b1))
out.append("B2 含數字或虛詞（%d）：" % len(b2))
out.append("；".join(b2))
out.append("B3 出現條數多而已掛極少（%d）：" % len(b3))
out.append("；".join(b3))

# ── C. 別名污染 ──────────────────────────────────────────────
out.append("")
out.append("C. 別名污染：別名 [出現條數/本人已掛條數] 人物")
bad = []
for p in persons:
    for a in p.get("aliases", []):
        if len(a) < 2:
            continue
        ap, lk = len(appear[a]), len(linked[p["id"]])
        if ap >= 5 and ap > max(3, lk * 2):
            bad.append((ap, lk, a, p["name"], p["id"], p.get("n_events")))
bad.sort(reverse=True)
out.append("共 %d 個" % len(bad))
out.append("；".join(f"{a}[{ap}/{lk}]→{nm}({pid})" for ap, lk, a, nm, pid, n in bad))

(ROOT / "work" / "person_diag.txt").write_text("\n".join(out), encoding="utf-8")
print("ok", len(cand), len(b1), len(b2), len(b3), len(bad))
