# -*- coding: utf-8 -*-
"""trunc_diag.py —— 查「截字誤掛」：事件掛了某人 X，而原文裡 X 的名字只出現在另一個更長的已登記人名 Y 之中
（掛了「馬永」而原文只有「馬永成」）。python -I work/trunc_diag.py → work/trunc_diag.txt

判定口徑與 s6 回查相同：人名取規範名與「專稱」別名（官稱、親屬稱不算）；X 的每一次出現都落在某個更長的
已登記人名的出現範圍之內，且那個更長的名字屬於別的人物，才算截字誤掛。
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import s5_merge as M  # noqa: E402

persons = json.loads((ROOT / "data" / "persons.json").read_text(encoding="utf-8"))
events = M.load_jsonl(ROOT / "data" / "events.jsonl")
entries = {x["entry_id"]: x for x in M.load_jsonl(ROOT / "data" / "entries.jsonl")}
gaz = M.load_gazetteer()
place_names = {q["name"] for q in json.loads((ROOT / "data" / "places.json").read_text(encoding="utf-8"))}
sys.path.insert(0, str(ROOT / "pipeline"))
GENERIC_ALIAS = re.compile(
    r"(?:將軍|中尉|儀賓|駙馬|世子|祭酒|司業|學官|學正|學錄|教授|訓導|儒士|頭目|陪臣|使臣|使者|通事|國事|"
    r"都督|都指揮|指揮|僉事|同知|千戶|百戶|參將|游擊|總兵|太監|少監|監丞|內官|內臣|中官|中使|尚書|侍郎|御史|給事中|學士|"
    r"郎中|員外|主事|少卿|寺丞|通政|參議|參政|副使|知府|知州|知縣|通判|推官|中書|評事|典簿|修撰|編修|檢討|侍讀|侍講|侍書|長史|紀善|序班|"
    r"進士|舉人|生員|貢生|狀元|妃|皇后|太后|夫人|公主|郡主|縣主|郡君|縣君|鄉君|宮人|才人|選侍|"
    r"妻|母|后|毋|父|女|侄|姪|叔|兄|弟|者|家|君|先生|國師|真人|法王|禪師|長官)$|曰|內批|車駕")
name2pid = {}
for p in persons:
    name2pid.setdefault(p["name"], p["id"])
    for a in p.get("aliases", []):
        if not a or len(a) < 2 or GENERIC_ALIAS.search(a) or a in place_names or a in gaz:
            continue
        if any(a != q["name"] and a in q["name"] for q in persons):
            continue
        name2pid.setdefault(a, p["id"])
prec = {p["id"]: p for p in persons}
names = sorted(name2pid, key=len, reverse=True)

pairs = collections.Counter()
where = collections.defaultdict(list)
occ_cache = {}


def occurrences(eid):
    if eid not in occ_cache:
        text = entries[eid]["text"].translate(M.CHAR_FIX)
        occ = []        # (start, end, pid)
        for nm in names:
            if nm in text:
                for m in re.finditer(re.escape(nm), text):
                    occ.append((m.start(), m.end(), name2pid[nm]))
        occ_cache[eid] = (text, occ)
    return occ_cache[eid]


for e in events:
    who = [(r, "主") for r in e["main"]] + [(r, "次") for r in e["other"]]
    short = [(r, role) for r, role in who if 2 <= len(prec[r]["name"]) <= 3 and not prec[r].get("generic")]
    if not short:
        continue
    text, occ = occurrences(e["entry_id"])
    for r, role in short:
        nm = prec[r]["name"]
        forms = [nm] + [name for name, pid in name2pid.items() if pid == r]
        mine = [(s, t) for s, t, pid in occ if pid == r and (text[s:t] in forms)]
        if not mine:
            continue                      # 原文根本沒有這個名字：另屬「無原文依據」一類，這裡不查
        covered = []
        for s, t in mine:
            longer = [(s2, t2, pid) for s2, t2, pid in occ if pid != r and s2 <= s and t <= t2 and (s2, t2) != (s, t)]
            covered.append(longer)
        if all(covered):
            ys = {pid for lg in covered for _, _, pid in lg}
            for y in ys:
                pairs[(nm, prec[y]["name"], prec[r]["type"], prec[y]["type"])] += 1
                where[(nm, prec[y]["name"])].append(f"{e['entry_id']}.{e['k']}（{role}）{e['summary'][:30]}")

L = [f"截字誤掛嫌疑：{sum(pairs.values())} 處／{len(pairs)} 種"]
for (x, y, tx, ty), n in pairs.most_common():
    L.append(f"{x}〔{tx}〕→ {y}〔{ty}〕×{n}")
    for w in where[(x, y)][:3]:
        L.append("     " + w)
(ROOT / "work" / "trunc_diag.txt").write_text("\n".join(L), encoding="utf-8")
print(f"截字誤掛嫌疑 {sum(pairs.values())} 處／{len(pairs)} 種 → work/trunc_diag.txt")
