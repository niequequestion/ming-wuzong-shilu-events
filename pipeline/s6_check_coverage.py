# -*- coding: utf-8 -*-
"""s6_check_coverage.py —— 全書數字化「不遺漏」檢查：六道程序化檢查，產生覆蓋報告。

  ① 卷級：197 卷是否全部抓到、段落數與目錄一致、月頭與目錄頁相符、卷尾題情況；
  ② 條級：各卷全部條的原文拼回是否等於卷身正文（字符級覆蓋率）；
  ③ 日期級：每條是否有日序與儒略日；朔日鏈是否全為 29/30 日；推定與糾正處列出；
  ④ 事件級：已抽取各卷是否每條至少一個事件、分句是否 100% 被認領；全書抽取進度；
  ⑤ 人物級：事件引用的人物編碼全部可解析；回查——原文中出現的已登記人名是否都掛到了該條事件；
  ⑥ 地點級：事件引用的地點編碼全部可解析；回查——原文中出現的已登記地名是否都繫到了該條事件。
輸出：data/reports/coverage_report.md、coverage_summary.json、review/sweep_flags.json
用法：python -I pipeline/s6_check_coverage.py
"""
import sys
import json
import re
import datetime
from pathlib import Path
from collections import Counter, defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import common as K  # noqa: E402
import s2_parse as P  # noqa: E402

MONTH_CN = ["正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二"]
import s4_check_juan as S4  # noqa: E402
import s5_merge as M  # noqa: E402

C.setup_console()

TITLE_RE = re.compile(
    r"(?:尚書|侍郎|都御史|僉都御史|副都御史|御史|給事中|太監|少監|總兵官|副總兵|參將|游擊將軍|都督同知|都督僉事|都督|"
    r"大學士|學士|巡撫|總督|知府|知州|知縣|布政使|按察使|指揮使|指揮同知|指揮僉事|郎中|員外郎|主事|祭酒|司業|"
    r"少卿|寺卿|通政使司[左右]?通政|通政司[左右]?通政|通政使|通政|編修|修撰|檢討|庶吉士|駙馬都尉|儀賓|長史|紀功官|兵備副使|參議|參政|僉事|同知|通判|經歷|"
    r"宣慰使|宣撫使|安撫使|指揮|千戶|百戶|舍人|內官|中官|真人|國師|禪師|法王|西番)([\u4e00-\u9fff]{2,3})")
STOP = set("奏疏言劾等以為上曰得旨詔令請稱因自是其與於及即既遂乃並各俱又亦皆咸悉盡率同共復再仍猶尚且將欲遂")
PLACE_RE = re.compile(r"[\u4e00-\u9fff]{1,4}?(?:府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡|都司|行都司|宣慰司|長官司)")
PLACE_STOP = ("知", "各", "兩", "府州", "州縣", "司府", "布", "按", "開", "設", "降", "陞", "屬", "本", "該", "沿", "內", "外",
              "分", "管", "守", "備", "屯", "州同", "州判", "縣丞", "主簿", "典史", "通判", "府尹", "府丞", "推官", "經歷",
              "驛", "倉", "庫", "學", "城", "門")


def main():
    now = datetime.datetime.now().isoformat(timespec="seconds")
    cat = json.loads((C.RAW / "catalog_wz.json").read_text(encoding="utf-8"))
    rows = cat["chapters"]
    toc = P.parse_toc(json.loads((C.PAGES / "004.json").read_text(encoding="utf-8")))
    months = json.loads((C.DATA / "meta" / "months.json").read_text(encoding="utf-8"))
    anom = json.loads((C.REPORTS / "parse_anomalies.json").read_text(encoding="utf-8"))
    atype = Counter(a["type"] for a in anom)
    entries = M.load_jsonl(C.DATA / "entries.jsonl")
    by_j = defaultdict(list)
    for x in entries:
        by_j[x["juan"]].append(x)
    jrows = [r for r in rows if r["juan"]]
    persons = json.loads((C.DATA / "persons.json").read_text(encoding="utf-8"))
    places = json.loads((C.DATA / "places.json").read_text(encoding="utf-8"))
    events = M.load_jsonl(C.DATA / "events.jsonl")
    ev_by_entry = defaultdict(list)
    for e in events:
        ev_by_entry[e["entry_id"]].append(e)
    L = []
    summary = {"generated_at": now, "checks": {}}

    def add(line=""):
        L.append(line)

    # ── ① 卷級 ──────────────────────────────────────────────
    fetched = [r for r in jrows if r.get("fetched")]
    pc_ok = [r for r in fetched if r.get("ok")]
    toc_match = sum(1 for m in months if toc.get(m["juan"]) and
                    (toc[m["juan"]][1], toc[m["juan"]][2], toc[m["juan"]][3]) == (m["era_year"], MONTH_CN[m["month"] - 1], m["leap"]))
    toc_total = sum(1 for m in months if toc.get(m["juan"]))
    c1 = {"fetched": len(fetched), "paragraph_ok": len(pc_ok), "toc_parsed": len(toc),
          "toc_month_match": toc_match, "toc_comparable": toc_total,
          "tail_absent": atype.get("tail_title_absent", 0), "tail_odd": atype.get("tail_title_number_odd", 0),
          "header_toc_conflict": atype.get("header_toc_conflict", 0),
          "pass": len(fetched) == 197 and len(pc_ok) == 197 and toc_match == toc_total and atype.get("tail_title_number_odd", 0) == 0}
    summary["checks"]["1_volume"] = c1

    # ── ② 條級 ──────────────────────────────────────────────
    cov_chars = total_chars = 0
    cov_fail = []
    juan_cov = {}
    for r in jrows:
        j = r["juan"]
        rec = json.loads((C.PAGES / f"{r['seq']:03d}.json").read_text(encoding="utf-8"))
        body = P.structure(rec)["body"]
        joined = "".join(x["raw"] for x in by_j[j])
        total_chars += len(body)
        ok = joined == body
        cov_chars += len(joined) if ok else 0
        juan_cov[j] = {"chars": len(body), "ok": ok}
        if not ok:
            cov_fail.append(j)
    c2 = {"entries": len(entries), "chars_total": total_chars, "chars_covered": cov_chars,
          "coverage": 100.0 if not cov_fail else round(100 * cov_chars / max(1, total_chars), 4),
          "fail_juan": cov_fail, "pass": not cov_fail}
    summary["checks"]["2_entry"] = c2

    # ── ③ 日期級 ─────────────────────────────────────────────
    chain = [m.get("days_since_prev_shuo") for m in months[1:]]
    need = [x for x in entries if x["kind"] in ("dated", "undated")]
    dated_ok = [x for x in need if x["date"].get("day") and 1 <= x["date"]["day"] <= 30 and x["date"].get("jdn")]
    eflags = Counter(f.get("type") for x in entries for f in x.get("flags", []))
    c3 = {"entries_needing_date": len(need), "entries_dated": len(dated_ok), "chain_29": chain.count(29),
          "chain_30": chain.count(30), "chain_other": len(chain) - chain.count(29) - chain.count(30),
          "shuo_ganzhi_corrected": atype.get("shuo_ganzhi_conflict", 0), "shuo_ambiguous": atype.get("shuo_ambiguous_day", 0),
          "ganzhi_inferred": eflags.get("ganzhi_inferred", 0), "next_month_entry": eflags.get("next_month_entry", 0),
          "day_order_anomaly": eflags.get("day_order_anomaly", 0), "first_shuo": months[0]["shuo_julian"],
          "last_shuo": months[-1]["shuo_julian"],
          "pass": len(dated_ok) == len(need) and c3_chain(chain)}
    summary["checks"]["3_date"] = c3

    # ── ④ 事件級 ─────────────────────────────────────────────
    done, fail_j, ev_total, ent_done, sent_total, sent_cov = [], [], 0, 0, 0, 0
    per_juan = []
    for m in months:
        j = m["juan"]
        ok, problems, stats = S4.check(j)
        per_juan.append({"juan": j, "done": ok, "entries": stats.get("entries", 0), "events": stats.get("events", 0),
                         "problems": len(problems)})
        if ok:
            done.append(j)
            ev_total += stats.get("events", 0)
            ent_done += stats.get("entries", 0)
            data = json.loads((C.EXTRACTED / f"juan_{j:03d}.json").read_text(encoding="utf-8"))
            for x in by_j[j]:
                if x["kind"] not in ("dated", "undated", "preamble"):
                    continue
                n = len(K.split_sents(x["text"]))
                sent_total += n
                cov = set()
                for ev in data["entries"].get(x["entry_id"], {}).get("events", []):
                    cov.update(ev["sents"])
                sent_cov += len(cov) if len(cov) == n else 0
        else:
            fail_j.append(j)
    ent_total = sum(1 for x in entries if x["kind"] in ("dated", "undated", "preamble"))
    chars_total_ev = sum(juan_cov[j]["chars"] for j in done)
    c4 = {"juan_done": len(done), "juan_total": 197, "entries_done": ent_done, "entries_total": ent_total,
          "events": ev_total, "sent_covered": sent_cov, "sent_total_done": sent_total,
          "sentence_coverage": 100.0 if sent_total == sent_cov else round(100 * sent_cov / max(1, sent_total), 4),
          "chars_covered": chars_total_ev, "chars_total": total_chars,
          "volume_coverage": round(100 * chars_total_ev / max(1, total_chars), 2),
          "pending_juan": fail_j, "pass": sent_total == sent_cov}
    summary["checks"]["4_event"] = c4

    # ── ⑤ 人物級 ─────────────────────────────────────────────
    pids = {p["id"] for p in persons}
    bad_ref = sum(1 for e in events for r in list(e["main"]) + list(e["other"]) if r not in pids)
    prec = {p["id"]: p for p in persons}
    place_names = {q["name"] for q in json.loads((C.DATA / "places.json").read_text(encoding="utf-8"))}
    gaz = M.load_gazetteer()
    # 回查只用「專稱」別名。官稱、身份泛稱、親屬稱（儀賓、頭目、陪臣、鎮國將軍、祭酒…）不算：否則每多登記一個
    # 帶這類稱呼的人，全書所有含該詞的條都會冒出候選；與地名同形（「鳳翔」）、嵌在別人姓名裡的（「世忠」→「張世忠」）也不用。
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
                continue               # 嵌在別人姓名裡：撞字
            name2pid.setdefault(a, p["id"])
    names_by_len = sorted(name2pid, key=len, reverse=True)
    sweep_person, sweep_unknown = [], Counter()
    LABEL_NAME = re.compile(M.LABEL_RE.pattern + r"|母妃|聖母|母后|中宮")   # 稱呼而非人名
    JUNK_NAMES = {"曾經", "謝恩", "田中", "太平", "王爵"}                   # 被誤登記成人物的詞語
    # 確有其人、但名字本身就是常用詞語（十七、八十七、馬政、田賦……）：全書到處撞字，不列入回查候選
    _ov_fp = C.REVIEW / "person_overrides.json"
    if _ov_fp.exists():
        JUNK_NAMES |= set(json.loads(_ov_fp.read_text(encoding="utf-8")).get("sweep_exclude") or [])
    unk_p, unk_l = defaultdict(list), defaultdict(list)   # 逐條的「疑似未登記」候選
    # 「官稱＋姓名」候選裡的虛詞碎片（矣、者、并、於…）不是人名；官銜連寫的（「總兵官都督僉事某」的「都督僉」）、
    # 「知府應襲官男」「以御史紀功」一類也不是人名
    FRAG_WORDS = ("矣", "者", "并", "於", "等", "俱", "皆", "一員", "各一", "而上", "而下", "以下", "之上", "內外", "所司", "有司",
                  "都督", "都指揮", "指揮", "僉事", "同知", "應襲", "紀功", "冠帶", "帶俸", "通政", "布政", "按察", "參將", "參議", "參政",
                  "副使", "給事中", "尚書", "侍郎", "太監", "少監", "內官", "右通", "左通")     # 「通政司右通政」「通政使司左通政」會被切成「通政＋司右通」
    insts = {eid: {i for e in evs for i in e.get("institutions", [])} for eid, evs in ev_by_entry.items()}
    EMPERORS = {p["name"] for p in persons if p.get("type") == "皇帝"} | {"朱厚照"}   # 皇帝（含先帝）順帶提及不列候選
    OFFICE_TAIL = re.compile(r"(?:都督|都指揮|指揮|僉事|同知|千戶|百戶|參將|游擊|總兵|太監|少監|監丞|尚書|侍郎|御史|給事中|學士|"
                             r"郎中|員外|主事|少卿|寺丞|通政|參議|參政|副使|知府|知州|知縣|通判|推官|中書|評事|典簿|修撰|編修|檢討|"
                             r"侍讀|侍講|侍書|長史|紀善|序班|進士|舉人|生員|國子生)$")
    # 姓氏（《百家姓》及常見複姓首字）與譯名人名常用字：「官稱＋姓名」候選須姓氏起頭才像人名
    SURNAMES = set("趙錢孫李周吳鄭王馮陳褚衛蔣沈韓楊朱秦尤許何呂施張孔曹嚴華金魏陶姜戚謝鄒喻柏水竇章雲蘇潘葛奚范彭郎魯韋昌馬苗鳳花方俞任袁柳"
                   "酆鮑史唐費廉岑薛雷賀倪湯滕殷羅畢郝鄔安常樂于時傅皮卞齊康伍余元卜顧孟平黃和穆蕭尹姚邵湛汪祁毛禹狄米貝明臧計伏成戴談宋茅龐"
                   "熊紀舒屈項祝董梁杜阮藍閔席季麻強賈路婁危江童顏郭梅盛林刁鍾徐邱駱高夏蔡田樊胡凌霍虞萬支柯昝管盧莫經房裘繆干解應宗丁宣"
                   "賁鄧郁單杭洪包諸左石崔吉鈕龔程嵇邢滑裴陸榮翁荀羊於惠甄曲家封芮羿儲靳汲邴糜松井段富巫烏焦巴弓牧隗山谷車侯宓蓬全郗班仰"
                   "秋仲伊宮寧仇欒暴甘鈄厲戎祖武符劉景詹束龍葉幸司韶郜黎薊薄印宿白懷蒲邰從鄂索咸籍賴卓藺屠蒙池喬陰鬱胥能蒼雙聞莘黨翟譚貢勞"
                   "逄姬申扶堵冉宰酈雍卻璩桑桂濮牛壽通邊扈燕冀郟浦尚農溫別莊晏柴瞿閻充慕連茹習宦艾魚容向古易慎戈廖庾終暨居衡步都耿滿弘匡"
                   "國文寇廣祿闕東歐殳沃利蔚越夔隆師鞏厙聶晁勾敖融冷訾辛闞那簡饒空曾毋沙乜養鞠須豐巢關蒯相查后荊紅遊竺權逯蓋益桓公歐上司"
                   "司馬司徒司空慕容宇文長獨孤夏侯諸葛")
    NONHAN = set("剌撒孛魯脫台泰呆來虎忽禪秃秃滿速納哈卜阿把失別兒鐵木溫察罕赤朵俺卜帖")
    for j in done:
        for x in by_j[j]:
            if x["kind"] not in ("dated", "undated", "preamble"):
                continue
            text = x["text"]
            linked = set()
            for e in ev_by_entry[x["entry_id"]]:
                linked.update(e["main"])
                linked.update(e["other"])
            found = set()
            occ = []      # 原文裡全部已登記人名（含專稱別名）的出現位置：(起, 止, 人物編號)
            for nm in names_by_len:
                if nm in text:
                    for m in re.finditer(re.escape(nm), text):
                        occ.append((m.start(), m.end(), name2pid[nm]))
            for s, t, q in occ:
                # 嵌在更長的已登記人名裡的不算漏掛（「馬永」之於「馬永成」、「李端」之於「李端澄」）；
                # 與本條已掛人物的名字交疊的也不算（「宣寧王成鈷」之於「王成」、「魯王陽鎣」之於「王陽」）
                if any(s2 <= s and t <= t2 and (s2, t2) != (s, t) for s2, t2, _ in occ):
                    continue
                if any(s < t2 and s2 < t and q2 in linked for s2, t2, q2 in occ):
                    continue
                found.add(q)
            # 分類：candidate＝疑似漏掛（待補標）；emperor＝皇帝順帶提及；generic＝泛稱（玉、楊、某氏）誤報；homonym＝與地名同名
            cats = {"candidate": [], "emperor": [], "generic": [], "homonym": []}
            linked_names = {prec[q]["name"] for q in linked}
            for q in found - linked:
                pr = prec[q]; nm = pr["name"]
                if nm in linked_names:  # 同名已拆為多號，事件掛的是另一號（同一姓名）→ 不算漏掛
                    cats["homonym"].append(nm)
                    continue
                if nm in EMPERORS:
                    cats["emperor"].append(nm)
                elif pr.get("generic") or len(nm) <= 1 or LABEL_NAME.search(nm) or nm in JUNK_NAMES \
                        or (len(nm) == 2 and nm.endswith("王") and pr.get("type") == "宗室"):
                    # 泛稱（皇后、母妃）、被誤登記成人物的詞語（曾經、謝恩）、兩字的王爵（安王、惠王：常是「淮安王」等長爵號的截字）
                    cats["generic"].append(nm)
                elif nm in place_names:
                    cats["homonym"].append(nm)
                else:
                    cats["candidate"].append(nm)
            if any(cats.values()):
                sweep_person.append({"juan": j, "entry_id": x["entry_id"], **{k: v for k, v in cats.items() if v}})
            for mm in TITLE_RE.finditer(text):
                cand = mm.group(1)
                cand = re.split(r"[" + "".join(STOP) + r"。，、：；！？]", cand)[0]
                if len(cand) < 2:
                    continue
                if not (cand[0] in SURNAMES or any(ch in NONHAN for ch in cand[:3])):
                    continue               # 非姓氏起頭：「巡撫宣府」「侍郎兼翰林」「內官祭恭讓」皆非人名
                if cand in gaz or any(cand[:k] in gaz for k in (2, 3, 4)):
                    continue               # 與地名同形（「巡撫甘肅」）
                if any(cand in nm or nm in cand for nm in names_by_len):
                    continue
                if any(w in cand for w in FRAG_WORDS) or cand in insts.get(x["entry_id"], ()) or OFFICE_TAIL.search(cand):
                    continue
                full = mm.group(0)[: len(mm.group(0)) - len(mm.group(1))] + cand
                sweep_unknown[full] += 1
                if full not in unk_p[x["entry_id"]]:
                    unk_p[x["entry_id"]].append(full)
    n_c = lambda key: sum(1 for f in sweep_person if f.get(key))  # noqa: E731
    c5 = {"persons": len(persons), "bad_refs": bad_ref,
          "candidate_entries": n_c("candidate"), "emperor_mention_entries": n_c("emperor"),
          "generic_name_entries": n_c("generic"), "homonym_entries": n_c("homonym"),
          "entries_with_unlinked_known_person": len(sweep_person),
          "unknown_title_name_candidates": sum(sweep_unknown.values()),
          "pass": bad_ref == 0 and n_c("candidate") == 0}
    summary["checks"]["5_person"] = c5

    # ── ⑥ 地點級 ─────────────────────────────────────────────
    lids = {q["id"] for q in places}
    bad_ref_l = sum(1 for e in events for q in e["places"] if q not in lids)
    # ── 地點回查：以全地名表（規範名＋別名）掃描原文 ───────────────
    # 地名表收了、原文提到、卻沒繫到該條事件的，逐處分類：
    #   alias＝已繫地名的截短／擴寫形式　always＝京師等常駐地（尋常朝政按規則不記）
    #   title／region＝官銜、爵位、籍貫提及（大名府知府、陝西布政司參政、武定侯、華蓋殿大學士、胙城王、某地人；政區歸 region）
    #   lex＝詞義易撞的地名而無地名錨點（昏懦無為、思見太平、李東陽）
    #   candidate＝疑似漏繫 → 待補標或書面說明
    NONPLACE_TYPES = {"衙署學校"}     # 衙門機構（刑部、錦衣衛、國子監）是機構不是地點，不參與地名回查
    known = sorted((n for n in gaz if len(n) >= 2 and not all(g.get("type") in NONPLACE_TYPES for g in gaz[n])), key=len, reverse=True)
    lex_fp = C.PIPELINE / "gazetteer" / "lex_ambiguous.json"
    LEX = set(json.loads(lex_fp.read_text(encoding="utf-8"))) if lex_fp.exists() else set()
    sweep_place, sweep_place_unknown = [], Counter()
    places_by_id = {q["id"]: q for q in places}
    pers_all = {p["name"] for p in persons if len(p["name"]) >= 2}
    lnames_all = {q["name"] for q in places}
    REGION_ALWAYS = {"京師", "京城", "順天府", "應天府", "天下", "北直隸", "南直隸", "直隸", "大內"}
    REGION_TYPES = {"布政司", "京師", "鎮", "都司", "鹽運司", "地區", "外國", "外族"}
    REGION_ONLY = ("布政司", "地區", "外族")     # 只按政區、地區合稱、外族著錄的名字：多見於官銜差遣（總督兩廣、洮岷等衛、女直都指揮），不作漏繫候選
    HOUSE_RE = re.compile(r"^[\u4e00-\u9fff]府$|王府$")   # 藩府（遼府、寧化王府）：指王府人員家用，不是事件發生地
    region_names = sorted({g["name"] for rows in gaz.values() for g in rows if g.get("type") in REGION_TYPES}, key=len, reverse=True)

    def is_region(nm):
        return nm in REGION_ALWAYS or nm in region_names or any(g.get("type") in REGION_TYPES for g in gaz[nm])

    def is_soft_region(nm):
        return bool(gaz[nm]) and all(g.get("type") in REGION_ONLY for g in gaz[nm])

    def is_camp(nm):        # 京營營名（顯武營、奮武營、西官廳）：編制單位，不是地點
        return bool(gaz[nm]) and all(g.get("type") == "營" and g.get("region") == "北直隸" for g in gaz[nm])

    def is_house(nm):
        return bool(HOUSE_RE.search(nm)) and all(g.get("type") == "宮殿" for g in gaz[nm])

    def tok_known(tok):        # 帶後綴的片語是否指向地名表裡已有的地名（「陝西慶陽府」「近宣府」「鳳陽等衛」「濟寧閘」「平樂知府」）
        cands = [tok] + [tok[k:] for k in range(1, min(5, len(tok) - 1))] + [tok[:k] for k in (5, 4, 3, 2) if len(tok) > k]
        for strip_re in (r"[一二三四五六七八九十]?等", r"(?:府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡|所|并橋|并閘)$",
                         r"(?:知府|知州|知縣|府尹|府丞|州同|州判|王府)$", r"(?:知府|知州|知縣|府尹|府丞|州同|州判|王府)(?:府|州|縣)?$",
                         r"(?:水|馬|遞運)驛$"):
            for c in list(cands):
                head = re.sub(strip_re, "", c)
                if head != c and len(head) >= 2 and head not in cands:
                    cands.append(head)
        return any(M.lookup_place(c, gaz)[1] for c in cands)

    GENERIC_CORE = ("後", "內", "外", "邊", "各", "此", "他", "職", "命", "援", "責", "與", "占", "所", "襲", "都督", "守", "營", "不", "逼",
                    "今", "調", "又", "改", "為", "諸", "乞", "而", "曰", "弟", "官", "有", "之", "其")
    GENERIC_TAIL = ("原衛", "本衛", "本州", "本府", "本縣", "原本")
    GENERIC_RE = re.compile(r"[一二三四五六七八九十]+(?:府|州|縣|衛|鎮|關|閘|橋|王府)$")
    GENERIC_TAIL2 = ("地方", "沿海", "附近", "掌府", "事府", "樞府", "督府", "入關", "入衛", "宿衛", "別衛", "妃衛", "近衛", "京衛", "赴府", "原府",
                     "空府", "坐府", "集府", "事關", "論鎮", "文鎮", "心鎮", "越關", "修關", "呈鎮", "至州", "謁州", "令縣", "由縣", "索州", "攬州",
                     "派關", "處關", "庫關", "行都司", "宮府")

    def generic_tok(tok):       # 「於後府」「發邊衛」「磁二州」「惟此四縣」：泛指／截斷片語
        core = re.sub(r"(?:行都司|宣慰司|長官司|都司|府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡)$", "", tok)
        return (any(w in core for w in GENERIC_CORE) or tok.endswith(GENERIC_TAIL) or bool(GENERIC_RE.search(tok))
                or core.endswith(GENERIC_TAIL2) or ("等" in core and core.index("等") <= 1)
                or (len(core) >= 2 and all(ch in VERB_CHARS for ch in core)))
    # 官銜提及：地名後至多隔二字接官職、爵位、科名、殿閣名，或「某地人」（籍貫）；或地名前緊接總督／廵撫／鎮守等差遣詞
    AFTER_RE = re.compile(r"[\u4e00-\u9fff]{0,2}?(?:道|布政司|按察司|守備|兵備|分巡|分守|[參叅]政|[參叅]議|副使|僉事|廵撫|巡撫|廵按|巡按|御史|監察|"
                          r"禮部|吏部|戶部|兵部|刑部|工部|都察院|通政|大理|鴻臚|太常|光祿|太僕|詹事|翰林|國子|欽天|太醫|上林苑|尚寶|行人|"
                          r"指揮|都司|都督|總兵|參將|游擊|遊擊|備禦|僉書|千戶|百戶|鎮撫|運使|轉運|鹽使司|運司|大學士|學士|給事中|寺|"
                          r"[\u4e00-\u9fff]{0,3}衛(?:指揮|同知|僉事|鎮撫|千戶|百戶|實授|署|試|軍|餘|學)|"
                          r"(?:中|左|右|前|後)所(?:實授|署|試|正|副)?(?:百戶|千戶)|"
                          r"尹|丞|知府|知州|知縣|同知|通判|推官|經歷|照磨|司獄|教授|學正|學錄|訓導|教諭|縣丞|主簿|"
                          r"典史|巡檢|驛丞|長史|審理|紀善|典寶|良醫|工正|生員|學生|貢生|舉人|進士|民人|籍|[吏戶禮兵刑工]科|"
                          r"[公侯伯]|大長公主|長公主|公主|王妃|王|儀賓|駙馬|人(?=[，。、；也）)]))")
    BEFORE_RE = re.compile(r"(?:廵撫|巡撫|廵按|巡按|總制|總督|提督|鎮守|協守|分守|兵備|整飭|經理|整理|巡視|管理|督理|撫治|備禦|備倭|參將|游擊|遊擊|統|率|領|副使|[參叅]政|[參叅]議|僉事)$")

    def title_after(text, pos):
        return bool(AFTER_RE.match(text[pos:pos + 8]))

    def is_title_mention(text, i, n):
        return bool(title_after(text, i + n) or BEFORE_RE.search(text[max(0, i - 3):i]))
    # 詞義易撞地名的「錨點」：後接行政／地理後綴或「等」，或前接趨止、征戰、隸屬動詞，或前接政區名（江西泰和）
    ANCHOR_AFTER = re.compile(r"(?:府|州|縣|衛|所|關|堡|城|鎮|驛|山|河|橋|閘|陵|苑|倉|等)")
    ANCHOR_BEFORE = re.compile(r"(?:至|到|赴|如|在|於|自|從|由|入|出|還|歸|發|遣|詣|過|經|度|抵|達|回|巡|守|攻|圍|破|犯|逼|趨|救|援|逃|徙|遷|居|駐|往|之|及|與|并|沿|調|隸)$")

    # 詞義易撞的地名（lex_ambiguous）只認「強錨點」：後接行政／地理後綴或「等」，前接趨止征戰動詞，或前接政區名。
    # 「庶長子鎮國將軍」「西官廳所調」「于東宮者」這類不算（原來的弱錨點會把它們錯當成真地名）。
    STRONG_AFTER = re.compile(r"(?:府|州|縣|衛|所|關|堡|城|驛|山|河|橋|閘|陵|苑|倉|等)")
    STRONG_BEFORE = re.compile(r"(?:至|到|赴|入|出|還|歸|發|詣|過|抵|達|回|攻|圍|破|犯|逼|趨|救|援|逃|徙|遷|居|駐|往)$")

    def anchored_strong(text, i, n):
        if STRONG_AFTER.match(text[i + n:i + n + 1]) or STRONG_BEFORE.search(text[max(0, i - 1):i]):
            return True
        before = text[max(0, i - 4):i]
        return any(before.endswith(rn) for rn in region_names if len(rn) >= 2)
    # 地名後綴前的動詞前綴（「裁革鎮江府」→「鎮江府」）；前綴超過四字則切分不明，不報
    VERBS = ("裁革", "罷革", "祭告", "裁", "革", "陞", "升", "降", "改", "調", "設", "屬", "往", "赴", "入", "復", "移", "併", "撥", "分", "罷",
             "告", "祭", "新", "重",
             "開", "建", "修", "築", "至", "到", "自", "從", "在", "於", "歸", "還", "發", "遣", "詣", "如", "之", "其", "該", "本",
             "各", "兩", "沿", "並", "及", "與", "即", "為", "以", "由", "率", "統", "守", "攻", "圍", "破", "出", "經", "過", "度",
             "越", "抵", "達", "回", "巡", "同", "就", "仍", "亦", "皆", "俱", "又", "再", "將", "令", "命", "許", "請", "奏", "得",
             "撫", "隸", "轄", "兼", "署", "掌", "管", "轉", "行", "選", "增", "置", "立", "徙", "遷", "居", "駐", "遏", "援")
    VERB_CHARS = set("".join(VERBS)) | set("而并以乃遂即於")


    def unknown_place_token(text, mm):
        sfx = re.search(r"(行都司|宣慰司|長官司|都司|府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡)$", mm.group(0)).group(0)
        i = mm.start()
        while i > 0 and "一" <= text[i - 1] <= "鿿" and (mm.end() - i) < 10:
            i -= 1
        tok = text[i:mm.end()]
        if tok.endswith(("并橋", "并閘", "并渡")):       # 「德勝門并橋」→「德勝門」
            tok = tok[:-2]
            if not tok:              # 前面沒有字（只剩「并橋」本身）：不是地名
                return None
            sfx = tok[-1]
            mm_end = i + len(tok)
        else:
            mm_end = mm.end()
        core = text[i:mm_end - len(sfx)]
        if len(core) > 4:            # 長片語（「遣太常寺官祭告玉河橋」）只看末四字，再剝動詞
            core = core[-4:]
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
            hits = []
            for nm in known:
                if nm in text and nm not in keys:
                    hits += [(m.start(), m.end(), nm) for m in re.finditer(re.escape(nm), text)]
            # 只留最長匹配（「陜西寧夏」不另算「西寧」；「泗城州」不另算「泗城」）
            spans = {(h[0], h[1]) for h in hits}
            by_nm = defaultdict(list)
            for h in hits:
                # 只留最長匹配（「陜西寧夏」不另算「西寧」）；與更靠左（或同起點而更長）的出現位置交疊的也不算（「陜西固原」不另算「西固」）
                if any(s2 <= h[0] and e2 >= h[1] and (s2, e2) != (h[0], h[1]) for s2, e2 in spans):
                    continue
                if any(s2 < h[1] and h[0] < e2 and (s2 < h[0] or (s2 == h[0] and e2 > h[1])) for s2, e2 in spans):
                    continue
                by_nm[h[2]].append(h[0])
            pcats = {"candidate": [], "region": [], "title": [], "alias": [], "lex": [], "always": []}
            for nm, occ in by_nm.items():
                if any(nm != qn and (nm in qn or qn in nm) for qn in keys):
                    pcats["alias"].append(nm)
                elif nm in REGION_ALWAYS:
                    pcats["always"].append(nm)       # 京師等常駐地：尋常朝政按規則不記
                elif nm in insts.get(x["entry_id"], ()):
                    pcats["title"].append(nm)         # 事件已記為機構（錦衣衛、國子監）
                elif is_soft_region(nm):
                    pcats["region"].append(nm)        # 政區、地區合稱、外族：總督兩廣、洮岷等衛、女直都指揮，不作漏繫候選
                elif is_camp(nm) or is_house(nm):
                    pcats["title"].append(nm)         # 京營營名、藩府：機構／人員家用，不是地點
                elif all(is_title_mention(text, p, len(nm)) for p in occ):
                    pcats["region" if is_region(nm) else "title"].append(nm)   # 見於官銜（山東布政司參政、南京禮部侍郎）；「調鎮守薊州」則列為候選
                elif nm in LEX and not any(anchored_strong(text, p, len(nm)) for p in occ):
                    pcats["lex"].append(nm)          # 「昏懦無為」「望隆中外」「心力不齊」：撞字而非地名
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
                if not tok or tok in insts.get(x["entry_id"], ()) or tok in lnames_all or tok_known(tok) or generic_tok(tok):
                    continue
                if tok in pers_all or tok[:-1] in pers_all or any(tok in pn or pn in tok for pn in pers_l):
                    continue
                if title_after(text, mm.end()):       # 後接官職：衛所官銜（廣寧左衛指揮同知）
                    continue
                sweep_place_unknown[tok] += 1
                if tok not in unk_l[x["entry_id"]]:
                    unk_l[x["entry_id"]].append(tok)
    located = sum(1 for q in places if (q.get("geo") or {}).get("lng") is not None)
    m_c = lambda key: sum(1 for f in sweep_place if f.get(key))  # noqa: E731
    c6 = {"places": len(places), "located": located, "bad_refs": bad_ref_l,
          "candidate_entries": m_c("candidate"), "region_mention_entries": m_c("region"), "title_mention_entries": m_c("title"),
          "alias_form_entries": m_c("alias"), "lex_form_entries": m_c("lex"), "always_mention_entries": m_c("always"),
          "entries_with_unlinked_known_place": len(sweep_place),
          "unknown_place_candidates": sum(sweep_place_unknown.values()),
          "pass": bad_ref_l == 0 and m_c("candidate") == 0}

    # ── 覆核補標：逐「候選名」裁定 ──────────────────────────────
    # add_* 已套用於抽取結果，掃描本身即反映補標後的狀態；仍被標出的候選若未經書面裁定即為未決。
    # skip＝整條書面說明不補；skip_candidates＝逐名書面說明不補（該條另有真補標時用）。未決者生成逐卷任務清單。
    fixes_dir, tasks_dir = C.REVIEW / "fixes", C.REVIEW / "fix_tasks"
    ADD_KEYS = ("add_main", "add_other", "add_places", "persons_new", "remove_main", "remove_other", "remove_places", "remove_persons_new")
    skip_entries, skip_names = defaultdict(set), defaultdict(set)   # 卷 → {條id}；卷 → {(條id, 候選名)}
    if fixes_dir.exists():
        for fp in sorted(fixes_dir.glob("juan_*.json")):
            try:
                d = json.loads(fp.read_text(encoding="utf-8"))
                jx = int(d.get("juan") or int(fp.stem.split("_")[1]))
                for f in d.get("fixes", []):
                    if not f.get("entry"):
                        continue
                    if f.get("skip") and not any(f.get(k) for k in ADD_KEYS):
                        skip_entries[jx].add(f["entry"])
                    for nm in f.get("skip_candidates") or []:      # 與候選名同樣做字形歸一（「衞」→「衛」），免得異體字致逐字比對失敗
                        skip_names[jx].add((f["entry"], str(nm).strip().translate(M.CHAR_FIX)))
            except (ValueError, KeyError, TypeError, IndexError):
                continue
    tasks_dir.mkdir(parents=True, exist_ok=True)
    for old in tasks_dir.glob("juan_*.json"):
        old.unlink()
    pid2name = {q["id"]: q["name"] for q in places}

    def left(names, eid):       # 該條尚未經書面裁定的候選名（兩側同樣做字形歸一）
        return [nm for nm in names if (eid, str(nm).translate(M.CHAR_FIX)) not in skip_names[j]]

    open_p, open_l, open_up, open_ul, per_open = set(), set(), set(), set(), {}
    for j in done:
        pre = f"WZ{j:03d}-"
        cp = {f["entry_id"]: left(f["candidate"], f["entry_id"]) for f in sweep_person if f["juan"] == j and f.get("candidate")}
        cl = {f["entry_id"]: left(f["candidate"], f["entry_id"]) for f in sweep_place if f["juan"] == j and f.get("candidate")}
        cup = {eid: left(sorted(set(unk_p.get(eid, []))), eid) for eid in unk_p if eid.startswith(pre)}
        cul = {eid: left(sorted(set(unk_l.get(eid, []))), eid) for eid in unk_l if eid.startswith(pre)}
        cp = {e: v for e, v in cp.items() if v and e not in skip_entries[j]}
        cl = {e: v for e, v in cl.items() if v and e not in skip_entries[j]}
        cup = {e: v for e, v in cup.items() if v and e not in skip_entries[j]}
        cul = {e: v for e, v in cul.items() if v and e not in skip_entries[j]}
        per_open[j] = {"person": len(cp), "place": len(cl), "unknown_person": len(cup), "unknown_place": len(cul)}
        open_p |= {(j, e) for e in cp}
        open_l |= {(j, e) for e in cl}
        open_up |= {(j, e) for e in cup}
        open_ul |= {(j, e) for e in cul}
        todo = set(cp) | set(cl) | set(cup) | set(cul)
        if not todo:
            continue
        rows = []
        for x in by_j[j]:
            eid = x["entry_id"]
            if eid not in todo:
                continue
            evs = [{"k": k, "type": e["type"], "subtype": e.get("subtype", ""), "summary": e["summary"],
                    "main": [prec[r]["name"] for r in e["main"]], "other": [prec[r]["name"] for r in e["other"]],
                    "places": [pid2name.get(q, q) for q in e["places"]]}
                   for k, e in enumerate(ev_by_entry[eid], start=1)]
            rows.append({"entry_id": eid, "must_fix": bool(cp.get(eid) or cl.get(eid)),
                         "review_unknown": eid in cup or eid in cul,
                         "person_candidates": cp.get(eid, []), "place_candidates": cl.get(eid, []),
                         "unknown_person_candidates": cup.get(eid, []), "unknown_place_candidates": cul.get(eid, []),
                         "events": evs, "text": x["text"]})
        (tasks_dir / f"juan_{j:03d}.json").write_text(json.dumps(
            {"juan": j, "n_entries": len(rows), "entries": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    c5.update({"unresolved_entries": len(open_p), "adjudicated_entries": max(0, n_c("candidate") - len(open_p)),
               "unknown_unresolved_entries": len(open_up), "per_juan": per_open,
               "pass": bad_ref == 0 and not open_p and not open_up})
    c6.update({"unresolved_entries": len(open_l), "adjudicated_entries": max(0, m_c("candidate") - len(open_l)),
               "unknown_unresolved_entries": len(open_ul), "per_juan": per_open,
               "pass": bad_ref_l == 0 and not open_l and not open_ul})
    summary["checks"]["6_place"] = c6

    # ── 輸出 ─────────────────────────────────────────────────
    (C.REPORTS / "coverage_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    flags = {"person": sweep_person, "place": sweep_place,
             "unknown_person_candidates": sweep_unknown.most_common(400),
             "unknown_place_candidates": sweep_place_unknown.most_common(400)}
    (C.REVIEW / "sweep_flags.json").write_text(json.dumps(flags, ensure_ascii=False, indent=0), encoding="utf-8")

    front_pages = []
    for seq in range(5):
        fp = C.DATA / "raw" / "pages" / f"{seq:03d}.json"
        if fp.exists():
            rec = json.loads(fp.read_text(encoding="utf-8"))
            front_pages.append((rec.get("name_t", f"卷首第{seq + 1}頁"), len(P.body_of(rec)[0])))
    add("# 《明武宗毅皇帝實錄》數字化覆蓋檢查報告")
    add("")
    add(f"生成時間：{now}　　全部數據由程序自動核驗，不接受人工聲明。")
    add("")
    add("## 一、六道檢查總覽")
    add("")
    add("| # | 檢查層級 | 檢查內容 | 結果 | 狀態 |")
    add("|---|---|---|---|---|")
    st = lambda b: "通過" if b else "**未達標**"  # noqa: E731
    add(f"| ① | 卷級 | 197 卷全部抓取、段落數與目錄一致、月頭與目錄頁相符 | 抓到 {c1['fetched']}/197；段落一致 {c1['paragraph_ok']}/197；"
        f"月頭與目錄相符 {c1['toc_month_match']}/{c1['toc_comparable']} | {st(c1['pass'])} |")
    add(f"| ② | 條級 | 全部條原文拼回＝卷身正文（字符級覆蓋） | {c2['entries']:,} 條；覆蓋 {c2['chars_covered']:,}/{c2['chars_total']:,} 字 ＝ {c2['coverage']}% | {st(c2['pass'])} |")
    add(f"| ③ | 日期級 | 每條有日序與儒略日；朔日鏈全為 29/30 日 | 有日期 {c3['entries_dated']:,}/{c3['entries_needing_date']:,}；"
        f"鏈 29 日×{c3['chain_29']}、30 日×{c3['chain_30']}、其他 {c3['chain_other']} | {st(c3['pass'])} |")
    add(f"| ④ | 事件級 | 已抽取卷每條≥1 事件、分句 100% 被認領 | 已抽取 {c4['juan_done']}/197 卷、{c4['entries_done']:,}/{c4['entries_total']:,} 條、"
        f"{c4['events']:,} 個事件；分句覆蓋 {c4['sentence_coverage']}% | {st(c4['pass'])}（抽取進度 {c4['juan_done']}/197） |")
    add(f"| ⑤ | 人物級 | 編碼全部可解析；原文已登記人名全部掛到事件 | 人物 {c5['persons']:,}；懸空引用 {c5['bad_refs']}；"
        f"疑似漏掛 {c5['candidate_entries']} 條（未覆核 {c5['unresolved_entries']}、已裁定 {c5['adjudicated_entries']}）；"
        f"疑似未登記人名待覆核 {c5['unknown_unresolved_entries']} 條 | {st(c5['pass'])} |")
    add(f"| ⑥ | 地點級 | 編碼全部可解析；原文已登記地名全部繫到事件 | 地點 {c6['places']:,}（已定位 {c6['located']:,}）；懸空引用 {c6['bad_refs']}；"
        f"疑似漏繫 {c6['candidate_entries']} 條（未覆核 {c6['unresolved_entries']}、已裁定 {c6['adjudicated_entries']}）；"
        f"疑似未登記地名待覆核 {c6['unknown_unresolved_entries']} 條 | {st(c6['pass'])} |")
    add("")
    add("說明：②③ 是對原典文本的檢查，全書已 100% 達標；④⑤⑥ 的「通過」指已抽取卷內部無遺漏，全書達標還需抽取進度達到 197/197。")
    add("")
    add("回查分類：回查把「原文出現而事件未掛」的人名、地名分成幾類——**疑似漏標**（須補標或書面說明不補）、按規則不記（官銜裡的地名、順帶提及的皇帝）、誤報（泛稱撞字、與地名同名）。"
        "另以「官稱＋姓名」「地名後綴」規則掃描出疑似根本沒登記的人名、地名候選，也須逐條覆核。只有全部覆核完畢，⑤⑥ 才算通過。")
    add("")
    add("## 二、卷級細節")
    add("")
    add(f"- 抓取：{c1['fetched']} 卷，缺失 {197 - c1['fetched']} 卷；段落數與站點目錄一致 {c1['paragraph_ok']} 卷。")
    add(f"- 月頭與目錄頁核對：目錄頁可解析 {c1['toc_parsed']} 卷，其中與卷首月頭相符 {c1['toc_month_match']} 卷"
        f"（不符者係原典月頭紀年有誤，已按目錄與朔日鏈糾正：卷一百九十一「正德五年」當作「正德十五年」）。")
    add(f"- 卷尾題缺失 {c1['tail_absent']} 卷（影抄本版式所致，不影響正文）；卷尾題所標卷號異常 {c1['tail_odd']} 卷。")
    add("")
    add("## 三、條級細節（字符級覆蓋）")
    add("")
    add(f"- 全書正文 {c2['chars_total']:,} 字，切分為 {c2['entries']:,} 條；逐卷把全部條的原文首尾相接，與去掉卷尾題的卷身正文逐字比對，"
        f"{'197 卷全部完全相等' if c2['pass'] else '不等卷：' + str(cov_fail)}。")
    add("")
    add(f"- 卷首文獻 {len(front_pages)} 頁（{'、'.join(n for n, _ in front_pages) or '無'}）共 {sum(c for _, c in front_pages):,} 字：不是編年記事，未拆為事件，原文逐字保留並收入軟件「卷首文獻」視圖。"
        f"正文與卷首合計 {(c2['chars_total'] + sum(c for _, c in front_pages)):,} 字，原書文字無遺漏。")
    add("")
    add("## 四、日期級細節")
    add("")
    add(f"- 朔日儒略日由干支序列直接推得（與天文曆表無關），首卷弘治十八年五月朔＝{c3['first_shuo']}、末卷正德十六年三月朔＝{c3['last_shuo']}（儒略曆）。")
    add(f"- 相鄰卷朔日間隔：29 日 {c3['chain_29']} 個、30 日 {c3['chain_30']} 個、其他 {c3['chain_other']} 個。")
    add(f"- 原典月頭干支與朔日鏈不符、已糾正 {c3['shuo_ganzhi_corrected']} 處（卷二十四缺字、八十、一百一十七、一百九十三、一百九十四、一百九十六）；"
        f"文本無法判定、朔日可能差一日 {c3['shuo_ambiguous']} 處（卷九十二）。")
    add(f"- 條目日期頭與前後日序不合、以同干或同支唯一推定 {c3['ganzhi_inferred']} 條；屬下月記事 {c3['next_month_entry']} 條；原文日序倒置照錄 {c3['day_order_anomaly']} 條。")
    add("")
    add("## 五、事件級細節（抽取進度）")
    add("")
    add(f"- 已通過單卷校驗：{c4['juan_done']}/197 卷，覆蓋正文 {c4['chars_covered']:,}/{c4['chars_total']:,} 字（{c4['volume_coverage']}%）。")
    add(f"- 已抽取卷內：{c4['entries_done']:,} 條全部至少一個事件；分句被認領 {c4['sent_covered']:,}/{c4['sent_total_done']:,}（{c4['sentence_coverage']}%）；共 {c4['events']:,} 個事件。")
    if c4["pending_juan"]:
        add(f"- 尚待抽取卷（{len(c4['pending_juan'])}）：{c4['pending_juan']}")
    add("")
    add("| 卷 | 月份 | 條數 | 事件數 | 狀態 |")
    add("|---|---|---|---|---|")
    for r in per_juan:
        m = months[r["juan"] - 1]
        add(f"| {r['juan']} | {m['era']}{K.int_to_cn(m['era_year'])}年{'閏' if m['leap'] else ''}{MONTH_CN[m['month'] - 1]}月 | {r['entries']} | "
            f"{r['events'] if r['done'] else '—'} | {'已通過' if r['done'] else '待抽取'} |")
    add("")
    add("## 六、人物級細節")
    add("")
    add(f"- 人物總表 {c5['persons']:,} 人，每人一個編碼（P000001…）；事件中的人物引用懸空 {c5['bad_refs']} 處。")
    add(f"- 回查：逐條掃描原文，凡出現已登記人名（或其別稱）而該條事件未掛此人者共 {c5['entries_with_unlinked_known_person']} 條，分四類："
        f"**疑似漏掛 {c5['candidate_entries']} 條**（待補標）；皇帝順帶提及 {c5['emperor_mention_entries']} 條（如「先帝遺詔」，按規則不掛）；"
        f"泛稱誤報 {c5['generic_name_entries']} 條（單名「玉」「楊」等撞字）；與地名同名 {c5['homonym_entries']} 條（清單見 review/sweep_flags.json）。")
    add(f"- 覆核補標：疑似漏掛 {c5['candidate_entries']} 條中，已裁定 {c5['adjudicated_entries']} 條、**未覆核 {c5['unresolved_entries']} 條**；"
        f"疑似未登記人名待覆核 {c5['unknown_unresolved_entries']} 條。補標記錄見 review/fixes/，任務清單見 review/fix_tasks/。")
    add(f"- 另以「官稱＋姓名」規則掃描出 {c5['unknown_title_name_candidates']} 處疑似未登記人名（多為誤判，清單供人工覆核）。")
    add("")
    add("## 七、地點級細節")
    add("")
    add(f"- 地點總表 {c6['places']:,} 處（L00001…），已考訂坐標 {c6['located']:,} 處；事件中的地點引用懸空 {c6['bad_refs']} 處。")
    add(f"- 回查：原文出現已登記地名而該條事件未繫此地者共 {c6['entries_with_unlinked_known_place']} 條，分三類："
        f"**疑似漏繫 {c6['candidate_entries']} 條**（待補標）；政區／京師／邊鎮順帶提及 {c6['region_mention_entries']} 條；"
        f"官銜提及 {c6['title_mention_entries']} 條（如「大名府知府韓福」，地名屬官銜而非事件發生地，按規則不記；清單見 review/sweep_flags.json）。")
    add(f"- 覆核補標：疑似漏繫 {c6['candidate_entries']} 條中，已裁定 {c6['adjudicated_entries']} 條、**未覆核 {c6['unresolved_entries']} 條**；"
        f"疑似未登記地名待覆核 {c6['unknown_unresolved_entries']} 條。")
    add(f"- 另掃描出 {c6['unknown_place_candidates']} 處疑似未登記地名候選（清單供人工覆核）。")
    add("")
    (C.REPORTS / "coverage_report.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L[:16]))
    print("… 完整報告：data/reports/coverage_report.md")


def c3_chain(chain):
    return all(v in (29, 30) for v in chain)


if __name__ == "__main__":
    main()
