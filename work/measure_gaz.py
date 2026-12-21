# -*- coding: utf-8 -*-
"""量測：若地點回查改用全地名表（而非僅已掛地名）掃描試點五卷，會多出多少候選；另量宮殿門 heuristic。"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import s5_merge as M  # noqa: E402

gaz = M.load_gazetteer()
known = {}
for k, rows in gaz.items():
    for g in rows:
        known.setdefault(k, g)
names = sorted((n for n in known if len(n) >= 2), key=len, reverse=True)

entries = [json.loads(l) for l in open(ROOT / "data" / "entries.jsonl", encoding="utf-8")]
places = {p["id"]: p for p in json.load(open(ROOT / "data" / "places.json", encoding="utf-8"))}
evs = [json.loads(l) for l in open(ROOT / "data" / "events.jsonl", encoding="utf-8")]
by_entry = defaultdict(list)
for e in evs:
    by_entry[e["entry_id"]].append(e)

REGION_ALWAYS = {"京師", "京城", "順天府", "應天府", "天下", "北直隸", "南直隸", "直隸"}
REGION_TYPES = {"布政司", "京師", "鎮", "都司", "鹽運司", "地區", "外國", "外族"}
AFTER_RE = re.compile(r"(?:府|州|縣|衛|所)?(?:道|布政司|按察司|守備|兵備|分巡|分守|參政|參議|副使|僉事|廵撫|巡撫|廵按|巡按|御史|監察|"
                      r"禮部|吏部|戶部|兵部|刑部|工部|都察院|通政|大理|鴻臚|太常|光祿|太僕|詹事|翰林|國子|欽天|太醫|上林苑|尚寶|行人|"
                      r"指揮|都司|尹|丞|知府|知州|知縣|同知|通判|推官|經歷|照磨|司獄|教授|學正|學錄|訓導|教諭|縣丞|主簿|"
                      r"典史|巡檢|驛丞|長史|審理|紀善|典寶|良醫|工正|生員|學生|貢生|舉人|進士|民人|籍|[吏戶禮兵刑工]科)")
BEFORE_RE = re.compile(r"(?:廵撫|巡撫|廵按|巡按|總制|總督|提督|鎮守|協守|分守|兵備|整飭|經理|整理|巡視|管理|督理|撫治|備禦|備倭|參將|游擊|統|率|領)$")


def is_title(text, i, n):
    return bool(AFTER_RE.match(text[i + n:i + n + 4]) or BEFORE_RE.search(text[max(0, i - 3):i]))


cand = Counter()          # 候選名 → 出現條數
cand_entries = defaultdict(set)
cat = Counter()
samples = defaultdict(list)
n_entries = 0
for x in entries:
    if not (1 <= x["juan"] <= 5) or x["kind"] not in ("dated", "undated", "preamble"):
        continue
    n_entries += 1
    text = x["text"].translate(M.CHAR_FIX)
    linked = set()
    for e in by_entry[x["entry_id"]]:
        linked.update(e["places"])
    keys = set()
    for q in linked:
        p = places[q]
        keys.add(M.norm_place(p["name"]))
        for suf in ("府", "州", "縣", "衛"):
            keys.add(M.norm_place(p["name"]) + suf)
        g = p.get("geo") or {}
        for k in [g.get("name")] + list(g.get("aliases") or []):
            if k:
                keys.add(M.norm_place(k))
    if not linked:
        keys = set()
    for nm in names:
        if nm not in text or nm in keys:
            continue
        occ = list(re.finditer(re.escape(nm), text))
        if any(nm != q and (nm in q or q in nm) for q in keys):
            cat["alias"] += 1
            continue
        if nm in REGION_ALWAYS:
            cat["always"] += 1
            continue
        g = known[nm]
        if (nm in {"京師", "南京", "京城", "順天府", "應天府", "北直隸", "南直隸", "山東", "山西", "河南", "陝西", "浙江", "江西", "湖廣", "四川",
                   "福建", "廣東", "廣西", "雲南", "貴州", "遼東", "宣府", "大同", "延綏", "寧夏", "甘肅", "固原", "薊州", "薊鎮", "萬全都司", "遼東都司"}
                or g.get("type") in REGION_TYPES) and all(is_title(text, m.start(), len(nm)) for m in occ):
            cat["region"] += 1
            continue
        if all(is_title(text, m.start(), len(nm)) for m in occ):
            cat["title"] += 1
            continue
        cat["candidate"] += 1
        cand[nm] += 1
        cand_entries[nm].add(x["entry_id"])
        if len(samples[nm]) < 2:
            i = occ[0].start()
            samples[nm].append(x["entry_id"] + " …" + text[max(0, i - 22):i] + "【" + nm + "】" + text[i + len(nm):i + len(nm) + 16] + "…")

out = [f"試點條數 {n_entries}；分類統計 {dict(cat)}", f"候選：{len(cand)} 個名字、{sum(cand.values())} 條次、{len(set().union(*cand_entries.values())) if cand_entries else 0} 條"]
for nm, c in cand.most_common():
    out.append(f"{c:2d} {nm} [{known[nm].get('type')}／{known[nm].get('region')}]")
    for s in samples[nm]:
        out.append("      " + s)

# 宮殿門 heuristic
GATE_STOP = {"衙", "宮", "殿", "城", "各", "閉", "開", "入", "出", "本", "該", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "正", "東", "西", "南", "北",
             "中", "左", "右", "後", "前", "內", "外", "別", "隨", "問", "登", "叩", "臨", "閣", "邊", "闕", "國", "家", "佛", "天", "神", "鬼", "月", "年", "部", "學",
             "監", "獄", "營", "路", "庭", "堂", "房", "戶", "陣", "軍", "班", "將", "同", "兩", "每", "諸", "其", "此", "彼", "彼", "由", "自", "從", "至", "到", "還",
             "回", "進", "退", "守", "攻", "叩", "望", "對", "近", "遠", "傍", "依", "沿", "臨", "即", "遂", "乃", "俱", "皆", "并", "與", "及", "連", "或", "仍", "復", "又"}
pal = Counter()
pals = defaultdict(list)
allkeys = set(names)
for x in entries:
    if not (1 <= x["juan"] <= 5):
        continue
    text = x["text"].translate(M.CHAR_FIX)
    for mm in re.finditer(r"[\u4e00-\u9fff]{1,3}?(?:殿|宮|門)", text):
        raw = mm.group(0)
        core = raw[:-1]
        if raw in allkeys or core in GATE_STOP or raw[-1] == "門" and (len(core) > 3 or core[-1] in GATE_STOP):
            continue
        if any(raw in k or k in raw for k in allkeys if len(k) >= 3):
            continue
        linked_here = any(raw in {places[q]["name"] for e in by_entry[x["entry_id"]] for q in e["places"]} for _ in [0])
        if linked_here:
            continue
        pal[raw] += 1
        if len(pals[raw]) < 1:
            i = mm.start()
            pals[raw].append(x["entry_id"] + " …" + text[max(0, i - 16):i] + "【" + raw + "】" + text[mm.end():mm.end() + 14] + "…")
out.append("")
out.append(f"宮殿門 heuristic：{len(pal)} 個名字、{sum(pal.values())} 次")
for nm, c in pal.most_common():
    out.append(f"{c:2d} {nm}   " + pals[nm][0])
(ROOT / "work" / "measure_gaz.txt").write_text("\n".join(out), encoding="utf-8")
print("done", dict(cat), len(cand), len(pal))
