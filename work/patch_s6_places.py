# -*- coding: utf-8 -*-
"""s6 地點回查重寫：以全地名表（規範名＋別名）掃描原文，逐處分類；另建詞義易撞地名表。"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent

LEX = ["萬年", "會同", "八百", "名山", "進賢", "高明", "太平", "新添", "上猶", "六合", "天成", "萬載", "遂平", "廣漢", "金堂", "安居", "無為", "安邊",
       "承天", "長樂", "新建", "沿河", "京山", "南安", "中林", "大名", "東陽", "馬龍", "萬安", "金山", "開原", "白水", "西平", "太倉", "上林", "河西",
       "清河", "沙河", "左衛", "平虜", "清平", "淳安", "新安", "永康", "長安", "永寧", "保安", "開平", "大寧", "懷柔", "同安", "廣德", "興國"]
(ROOT / "pipeline" / "gazetteer" / "lex_ambiguous.json").write_text(json.dumps(LEX, ensure_ascii=False, indent=1), encoding="utf-8")

fp = ROOT / "pipeline" / "s6_check_coverage.py"
s = fp.read_text(encoding="utf-8")
a = s.index('    lname2id = {q["name"]: q["id"] for q in places if len(q["name"]) >= 2}')
b = s.index("    located = sum(1 for q in places if (q.get(\"geo\") or {}).get(\"lng\") is not None)")
new = r'''    # ── 地點回查：以全地名表（規範名＋別名）掃描原文 ───────────────
    # 地名表收了、原文提到、卻沒繫到該條事件的，逐處分類：
    #   alias＝已繫地名的截短／擴寫形式　always＝京師等常駐地（尋常朝政按規則不記）
    #   title／region＝官銜、爵位、籍貫提及（大名府知府、陝西布政司參政、武定侯、華蓋殿大學士、胙城王、某地人；政區歸 region）
    #   lex＝詞義易撞的地名而無地名錨點（昏懦無為、思見太平、李東陽）
    #   candidate＝疑似漏繫 → 待補標或書面說明
    gaz = M.load_gazetteer()
    known = sorted((n for n in gaz if len(n) >= 2), key=len, reverse=True)
    lex_fp = C.PIPELINE / "gazetteer" / "lex_ambiguous.json"
    LEX = set(json.loads(lex_fp.read_text(encoding="utf-8"))) if lex_fp.exists() else set()
    sweep_place, sweep_place_unknown = [], Counter()
    places_by_id = {q["id"]: q for q in places}
    pers_all = {p["name"] for p in persons if len(p["name"]) >= 2}
    REGION_ALWAYS = {"京師", "京城", "順天府", "應天府", "天下", "北直隸", "南直隸", "直隸"}
    REGION_TYPES = {"布政司", "京師", "鎮", "都司", "鹽運司", "地區", "外國", "外族"}
    region_names = sorted({g["name"] for rows in gaz.values() for g in rows if g.get("type") in REGION_TYPES}, key=len, reverse=True)

    def is_region(nm):
        return nm in REGION_ALWAYS or nm in region_names or any(g.get("type") in REGION_TYPES for g in gaz[nm])

    def tok_known(tok):        # 帶後綴的片語是否已在地名表（「陝西慶陽府」→「慶陽府」）
        if M.lookup_place(tok, gaz)[1]:
            return True
        return any(tok.startswith(rn) and len(tok) - len(rn) >= 3 and M.lookup_place(tok[len(rn):], gaz)[1]
                   for rn in region_names if len(rn) >= 2)
    # 官銜提及：地名後至多隔二字接官職、爵位、科名、殿閣名，或「某地人」（籍貫）；或地名前緊接總督／廵撫／鎮守等差遣詞
    AFTER_RE = re.compile(r"[\u4e00-\u9fff]{0,2}?(?:道|布政司|按察司|守備|兵備|分巡|分守|參政|參議|副使|僉事|廵撫|巡撫|廵按|巡按|御史|監察|"
                          r"禮部|吏部|戶部|兵部|刑部|工部|都察院|通政|大理|鴻臚|太常|光祿|太僕|詹事|翰林|國子|欽天|太醫|上林苑|尚寶|行人|"
                          r"指揮|都司|都督|總兵|參將|游擊|遊擊|備禦|僉書|千戶|百戶|鎮撫|運使|轉運|鹽使司|運司|大學士|學士|給事中|"
                          r"尹|丞|知府|知州|知縣|同知|通判|推官|經歷|照磨|司獄|教授|學正|學錄|訓導|教諭|縣丞|主簿|"
                          r"典史|巡檢|驛丞|長史|審理|紀善|典寶|良醫|工正|生員|學生|貢生|舉人|進士|民人|籍|[吏戶禮兵刑工]科|"
                          r"[公侯伯]|大長公主|長公主|公主|王妃|王|儀賓|駙馬|人(?=[，。、；也）)]))")
    BEFORE_RE = re.compile(r"(?:廵撫|巡撫|廵按|巡按|總制|總督|提督|鎮守|協守|分守|兵備|整飭|經理|整理|巡視|管理|督理|撫治|備禦|備倭|參將|游擊|遊擊|統|率|領)$")

    def title_after(text, pos):
        return bool(AFTER_RE.match(text[pos:pos + 7]))

    def is_title_mention(text, i, n):
        return bool(title_after(text, i + n) or BEFORE_RE.search(text[max(0, i - 3):i]))
    # 詞義易撞地名的「錨點」：後接行政／地理後綴或「等」，或前接趨止、征戰、隸屬動詞，或前接政區名（江西泰和）
    ANCHOR_AFTER = re.compile(r"(?:府|州|縣|衛|所|關|堡|城|鎮|驛|山|河|橋|閘|陵|苑|倉|等)")
    ANCHOR_BEFORE = re.compile(r"(?:至|到|赴|如|在|於|自|從|由|入|出|還|歸|發|遣|詣|過|經|度|抵|達|回|巡|守|攻|圍|破|犯|逼|趨|救|援|逃|徙|遷|居|駐|往|之|及|與|并|沿|調|隸)$")

    def anchored(text, i, n):
        if ANCHOR_AFTER.match(text[i + n:i + n + 1]) or ANCHOR_BEFORE.search(text[max(0, i - 1):i]):
            return True
        before = text[max(0, i - 4):i]
        return any(before.endswith(rn) for rn in region_names if len(rn) >= 2)
    # 地名後綴前的動詞前綴（「裁革鎮江府」→「鎮江府」）；前綴超過四字則切分不明，不報
    VERBS = ("裁革", "罷革", "裁", "革", "陞", "升", "降", "改", "調", "設", "屬", "往", "赴", "入", "復", "移", "併", "撥", "分", "罷",
             "開", "建", "修", "築", "至", "到", "自", "從", "在", "於", "歸", "還", "發", "遣", "詣", "如", "之", "其", "該", "本",
             "各", "兩", "沿", "並", "及", "與", "即", "為", "以", "由", "率", "統", "守", "攻", "圍", "破", "出", "經", "過", "度",
             "越", "抵", "達", "回", "巡", "同", "就", "仍", "亦", "皆", "俱", "又", "再", "將", "令", "命", "許", "請", "奏", "得",
             "撫", "隸", "轄", "兼", "署", "掌", "管", "轉", "行", "選", "增", "置", "立", "徙", "遷", "居", "駐", "遏", "援")

    def unknown_place_token(text, mm):
        sfx = re.search(r"(行都司|宣慰司|長官司|都司|府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡)$", mm.group(0)).group(0)
        i = mm.start()
        while i > 0 and "一" <= text[i - 1] <= "鿿" and (mm.end() - i) < 10:
            i -= 1
        core = text[i:mm.end() - len(sfx)]
        if len(core) > 4:
            return None
        if any(ch in "各每乃賜給馳凡該其" for ch in core):
            return None       # 「令各衛」「乃賜馳驛」一類：動詞／泛指字黏連，非地名
        changed = True
        while changed and len(core) > 2:
            changed = False
            for v in VERBS:
                if core.startswith(v):
                    core = core[len(v):]
                    changed = True
                    break
        return core + sfx if len(core) >= 2 else None

    for j in done:
        for x in by_j[j]:
            if x["kind"] not in ("dated", "undated", "preamble"):
                continue
            text = x["text"].translate(M.CHAR_FIX)
            linked = set()
            for e in ev_by_entry[x["entry_id"]]:
                linked.update(e["places"])
            # 已繫地名的全部寫法：事件所寫之名、地名表規範名與別名、加行政後綴的擴寫
            keys = set()
            for q in linked:
                nm0 = places_by_id[q]["name"]
                g = places_by_id[q].get("geo") or {}
                keys |= {M.norm_place(nm0)} | {M.norm_place(nm0) + s for s in ("府", "州", "縣", "衛")}
                keys |= {M.norm_place(k) for k in [g.get("name")] + list(g.get("aliases") or []) if k}
            pcats = {"candidate": [], "region": [], "title": [], "alias": [], "lex": [], "always": []}
            for nm in known:
                if nm not in text or nm in keys:
                    continue
                occ = list(re.finditer(re.escape(nm), text))
                if any(nm != qn and (nm in qn or qn in nm) for qn in keys):
                    pcats["alias"].append(nm)
                elif nm in REGION_ALWAYS:
                    pcats["always"].append(nm)       # 京師等常駐地：尋常朝政按規則不記
                elif all(is_title_mention(text, m.start(), len(nm)) for m in occ):
                    pcats["region" if is_region(nm) else "title"].append(nm)   # 見於官銜（山東布政司參政、南京禮部侍郎）；「調鎮守薊州」則列為候選
                elif nm in LEX and not any(anchored(text, m.start(), len(nm)) for m in occ):
                    pcats["lex"].append(nm)          # 「昏懦無為」「思見太平」：撞字而非地名
                else:
                    pcats["candidate"].append(nm)
            if any(pcats.values()):
                sweep_place.append({"juan": j, "entry_id": x["entry_id"], **{k: v for k, v in pcats.items() if v}})
            pers_l = {prec[r]["name"] for e in ev_by_entry[x["entry_id"]] for r in list(e["main"]) + list(e["other"])}
            for mm in PLACE_RE.finditer(text):       # 地名表未收、而帶行政後綴的片語
                raw = mm.group(0)
                if raw[-1] in "學城門" or raw.startswith(PLACE_STOP) or raw.endswith("侍衛"):
                    continue
                tok = unknown_place_token(text, mm)
                if not tok or tok in insts[x["entry_id"]] or tok_known(tok):
                    continue
                if tok in pers_all or tok[:-1] in pers_all or any(tok in pn or pn in tok for pn in pers_l):
                    continue
                if title_after(text, mm.end()):       # 後接官職：衛所官銜（廣寧左衛指揮同知）
                    continue
                sweep_place_unknown[tok] += 1
                if tok not in unk_l[x["entry_id"]]:
                    unk_l[x["entry_id"]].append(tok)
'''
s = s[:a] + new + s[b:]
old = '''          "alias_form_entries": m_c("alias"),
'''
new2 = '''          "alias_form_entries": m_c("alias"), "lex_form_entries": m_c("lex"), "always_mention_entries": m_c("always"),
'''
assert s.count(old) == 1
s = s.replace(old, new2)
fp.write_text(s, encoding="utf-8")
print("s6 place sweep rewritten")
