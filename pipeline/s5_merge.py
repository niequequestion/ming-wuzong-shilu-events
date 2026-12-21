# -*- coding: utf-8 -*-
"""s5_merge.py —— 合併各卷抽取結果：人物歸併編碼（P000001…）、地點歸併編碼（L00001…）並掛接坐標，生成事件總表。

只採用通過 s4 單卷校驗的卷。可反覆運行：抽取推進多少，就合併多少。
輸入：data/entries.jsonl、data/extracted/juan_*.json、data/meta/months.json、pipeline/gazetteer/places_seed.json
輸出：data/persons.json、data/places.json、data/events.jsonl
      data/review/persons_namesakes.json（同名異人拆分／待核）、data/review/places_unlocated.json、
      data/review/places_ambiguous.json、data/review/issues.jsonl、data/meta/juan_status.json

人物歸併規則（程序判定，全部留痕）：
  1. 全名人物預設按姓名歸併。
  2. 同一姓名的各次提及按「官稱」判定身份類別（宦官／宗室／文官／武官／勳臣）；
     類別互斥（宦官≠非宦官、宗室≠非宗室、文官≠武官、勳臣≠文官且登記類型兩見）→ 自動拆為同名異人，各自編號。
  3. 泛稱人物（「某氏」、單名、「某」）不跨卷按姓名合併：每卷登記各自編號；
     僅「太皇太后／皇太后／皇后」等唯一性身份按「姓名＋身份」跨卷歸併。
用法：python -I pipeline/s5_merge.py
"""
import sys
import json
import re
from pathlib import Path
from collections import Counter, defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import common as K  # noqa: E402
import s4_check_juan as S4  # noqa: E402

C.setup_console()

CHAR_FIX = str.maketrans({"衞": "衛", "眞": "真", "関": "關", "盖": "蓋", "凉": "涼", "觧": "解", "塲": "場",
                     "峯": "峰", "鷄": "雞", "衆": "眾", "𨚊": "鄒", "蘓": "蘇", "雚": "觀", "㤗": "泰",
                     "陜": "陝", "𥙿": "裕", "献": "獻"})   # 原文多作「陜西」（異體），規範為「陝」；「𥙿陵」即裕陵；「献陵」「金献民」之「献」即「獻」
PLACE_ALIAS = {"毫州": "亳州", "汴梁": "開封", "燕京": "京師", "長安": "西安府"}
PLACE_SUFFIX = ("府", "州", "縣", "衛", "所", "關", "堡", "城", "鎮")

# ── 官稱 → 身份類別（只用不含混的線索；含混者回傳 None）──────────────
EUNUCH_RE = re.compile(r"太監|少監|監丞|內官|內侍|內臣|中官|司禮監|御用監|御馬監|內官監|司設監|尚膳監|尚衣監|尚寢監|御藥房|東廠|內府|中使|璫")
ROYAL_RE = re.compile(r"儀賓|駙馬|親王|郡王|[輔鎮奉]國將軍|[輔鎮奉]國中尉|王$|王(?=[見祐厚載翊常由憲])|郡主|縣主|郡君|縣君|鄉君|長公主|公主")
CIV_RE = re.compile(
    r"尚書|侍郎|都御史|御史|給事中|大學士|學士|庶吉士|修撰|編修|檢討|郎中|員外郎|主事|司務|中書|評事|"
    r"寺卿|少卿|寺丞|司業|祭酒|學正|學錄|典簿|通政|參議|參政|布政使|按察使|副使|(?<!指揮)僉事|知府|(?<!指揮)同知|通判|推官|"
    r"知州|知縣|縣丞|主簿|典史|巡檢|驛丞|教諭|訓導|教授|長史|審理|紀善|典寶|良醫|工正|正字|太醫|御醫|院判|院使|"
    r"吏目|巡撫|贊畫|提學|兵備|僉都|都事|照磨|檢校|斷事|理問|提舉|奉祀|協律|司樂|譯字|序班|鳴贊|博士")
NOBLE_RE = re.compile(r"(?:國|郡|縣)[公侯伯]|[公侯伯](?=$|[、，,；；充領掌])|駙馬都尉")
MIL_RE = re.compile(
    r"總兵|參將|游擊|守備|都督|都指揮|指揮|千戶|百戶|鎮撫|備禦|把總|管隊|總旗|小旗|校尉|僉書|都司|行都司|留守|"
    r"錦衣|衛軍|軍餘|夜不收|哨官|備倭|把截|領班|管隊|土官|宣慰|安撫|長官")
CLASSES = ("宦官", "宗室", "文官", "武官", "勳臣")
GENERIC_ALIAS_RE = re.compile(
    r"(?:都尉|尚書|侍郎|御史|太監|少監|監丞|學士|都督|總兵|參將|游擊|指揮|千戶|百戶|郎中|主事|給事中|進士|舉人|生員|"
    r"鎮國將軍|輔國將軍|奉國將軍|儀賓|頭目|陪臣|使臣|世子|司業|祭酒|父母|儒士|"
    r"王子|國師|真人|長公主|公主|郡主|郡君|縣君|妃|皇后|太后|殿下|先生|中官|內臣|中使)$|"
    r"(?:母|妻|媳|婦|氏|府|陵|宮|廟|殿|司|監|衛|倉|庫)$|(?:國|郡|縣)?[公侯伯]$")   # 末行：親屬稱謂、后妃姓氏、藩府陵寢、衙門、爵位
ALIAS_PUNCT = re.compile(r"[、，,（）()〔〕；;：:「」]")     # 帶標點或補字符號的「別名」是錄文片語（「洪、鐘」「曹〔來〕旬」），不是別名
# 批答方式、文書體式，不是對人的稱呼（抽取時偶有記進 as）
AS_NOT_FORM = {"得旨", "有旨", "傳旨", "降旨", "奉旨", "御批", "內批", "批答", "不報", "報聞", "詔曰", "諭", "旨", "勑", "敕"}


def title_class(text: str):
    if not text:
        return None
    if EUNUCH_RE.search(text):
        return "宦官"
    if ROYAL_RE.search(text):
        return "宗室"
    if NOBLE_RE.search(text):
        return "勳臣"
    if MIL_RE.search(text):
        return "武官"
    if CIV_RE.search(text):
        return "文官"
    return None


def strict_conflict(a: str, b: str, reg_types: set) -> bool:
    if a == b:
        return False
    if "宦官" in (a, b):
        return True
    if "宗室" in (a, b):
        return True
    if {a, b} == {"文官", "武官"}:
        return True
    if {a, b} == {"文官", "勳臣"} and {"文官", "勳臣"} <= reg_types:
        return True
    return False


# ── 泛稱人物 ─────────────────────────────────────────────────
LABEL_RE = re.compile(
    r"太皇太后|皇太后|太后|皇后|皇貴妃|貴妃|淑妃|德妃|賢妃|莊妃|昭妃|宸妃|麗妃|順妃|寧妃|安妃|恭妃|容妃|端妃|和妃|僖妃|康妃|靖妃|榮妃|"
    r"夫人|長公主|公主|郡主|縣主|郡君|縣君|鄉君|宮人|才人|選侍|淑人|孺人|安人|宜人|恭人")
HIGH_LABEL = {"太皇太后", "皇太后", "皇后"}
LABEL_ALIAS = {"太后": "皇太后"}


def is_generic(name: str) -> bool:
    return len(name) <= 1 or name.endswith("氏") or name.endswith("某") or name in ("某", "妻子", "母")


def _txt(x) -> str:
    if isinstance(x, (list, tuple)):
        return " ".join(str(i) for i in x)
    return str(x or "")


def label_of(*texts) -> str:
    for t in texts:
        if not t:
            continue
        m = LABEL_RE.search(t)
        if m:
            return LABEL_ALIAS.get(m.group(0), m.group(0))
    return ""


def norm_place(s: str) -> str:
    s = re.sub(r"[\s（(].*$", "", s).translate(CHAR_FIX)
    return PLACE_ALIAS.get(s, s)


def load_jsonl(fp: Path):
    with fp.open(encoding="utf-8") as fi:
        return [json.loads(line) for line in fi]


def load_gazetteer():
    """返回 {規範名: [條目…]}；同一名字有多條（古今重名）時全部保留，匹配時擇優並標 ambiguous。"""
    fp = C.PIPELINE / "gazetteer" / "places_seed.json"
    idx = defaultdict(list)
    if fp.exists():
        for g in json.loads(fp.read_text(encoding="utf-8")):
            for key in [g["name"]] + list(g.get("aliases", [])):
                k = norm_place(key)
                if g not in idx[k]:
                    idx[k].append(g)
    return idx


RANK = {"exact": 0, "city": 1, "town": 2, "county": 3, "prefecture": 4, "region": 5, "approx": 6}
# 政區／邊鎮級地名：可作下級地名的上級修飾語（「四川茂州」「遼東撫安堡」）
REGION_TYPES = {"布政司", "京師", "鎮", "都司", "鹽運司", "地區", "外國", "外族"}


def region_qualifiers(text: str, named: list, region_names: list):
    """政區名緊接本事件已記的下級地名（「四川茂州地震」）→ 回傳應一併記入的政區名。"""
    named = [nm for nm in named if nm]
    out = []
    for rn in region_names:
        if rn in named or rn not in text:
            continue
        if any(text.startswith(nm, m.end()) for m in re.finditer(re.escape(rn), text) for nm in named):
            out.append(rn)
    return out


def pick(cands: list, text: str = None):
    """重名候選：先看條文裡是否原樣出現某候選的規範名（「安南」在「安南衛」句中取安南衛，不取安南國），
    再按高置信度優先、精度較細者取其一。"""
    if text and len(cands) > 1:
        hit = [g for g in cands if g.get("name") and g["name"] in text]
        if len(hit) == 1:
            return hit[0]
        if hit:
            cands = hit
    return sorted(cands, key=lambda g: (-(g.get("confidence") == "high"), RANK.get(g.get("precision"), 9)))[0]


def lookup_place(raw: str, idx):
    n = norm_place(raw)
    tried = [n]
    if n in idx:
        return n, idx[n]
    # 去掉末尾行政後綴再試（「保定府」→「保定」、「宣府鎮」→「宣府」）
    for suf in PLACE_SUFFIX:
        if n.endswith(suf) and len(n) > 2:
            tried.append(n[:-1])
            if n[:-1] in idx:
                return n, idx[n[:-1]]
            # 「蘇州」→「蘇州府」
            tried.append(n + "府")
            if n + "府" in idx:
                return n, idx[n + "府"]
            break
    for suf in ("府", "州", "縣"):
        if n + suf in idx:
            return n, idx[n + suf]
    return n, None


def main():
    entries = {x["entry_id"]: x for x in load_jsonl(C.DATA / "entries.jsonl")}
    months = {m["juan"]: m for m in json.loads((C.DATA / "meta" / "months.json").read_text(encoding="utf-8"))}
    gaz = load_gazetteer()
    ov_fp = C.REVIEW / "person_overrides.json"      # 人工裁定：同名錯拆、截字改名、刪誤登記、類型、別名（格式見文件內 "說明"）
    ov = json.loads(ov_fp.read_text(encoding="utf-8")) if ov_fp.exists() else {}
    pl_fp = C.REVIEW / "place_overrides.json"       # 地名人工裁定：not_place（衙門機構名、誤記）不計入事件地點
    not_place = {norm_place(x) for x in (json.loads(pl_fp.read_text(encoding="utf-8")).get("not_place") or {})} if pl_fp.exists() else set()
    region_names = sorted({g["name"] for rows in gaz.values() for g in rows if g.get("type") in REGION_TYPES}, key=len, reverse=True)
    C.REVIEW.mkdir(parents=True, exist_ok=True)

    # ── 第一遍：載入全部通過校驗的卷 ─────────────────────────
    juan_status, n_juan_done, vols = {}, 0, []
    for juan in sorted(months):
        ok, _, _ = S4.check(juan)
        juan_status[juan] = ok
        if ok:
            n_juan_done += 1
            vols.append((juan, json.loads((C.EXTRACTED / f"juan_{juan:03d}.json").read_text(encoding="utf-8"))))
    url_of = {j: f"{C.SITE}/book/{C.BOOK_ID}/chapter/{months[j]['chapter_id']}" for j, _ in vols}

    # ── 人物：收集登記與提及 ─────────────────────────────────
    regs = defaultdict(list)      # name → [(juan, reg, reg_key)]
    mentions = defaultdict(list)  # name → [(juan, entry_id, role, as, title, action)]
    for juan, data in vols:
        for eid in sorted(data["entries"]):
            rec = data["entries"][eid]
            for k, pn in enumerate(rec.get("persons_new", [])):
                regs[pn["name"].strip()].append((juan, pn, (juan, eid, k)))
            for ev in rec["events"]:
                for role in ("main", "other"):
                    for p in ev.get(role, []):
                        mentions[p["name"].strip()].append((juan, eid, role, (p.get("as") or "").strip(),
                                                            p.get("title") or "", p.get("action") or ""))

    persons = {}      # pid → 記錄
    name_ids = defaultdict(list)   # name → [pid]
    pid_of_reg = {}   # reg_key → pid（泛稱人物：每卷登記各自一號；高位身份跨卷歸併）

    seq = [0]

    def new_pid(name, juan):
        seq[0] += 1
        pid = f"P{seq[0]:06d}"
        persons[pid] = {"id": pid, "name": name, "disambig": "", "tag": "", "label": "", "types": Counter(), "aliases": [],
                        "origin": "", "zi": "", "career": [], "note": "", "notes": [], "first_juan": juan,
                        "last_juan": 0 if juan == 999 else juan, "n_events": 0, "n_main": 0, "n_other": 0, "juans": set(),
                        "generic": is_generic(name), "ambiguous": False, "basis": ""}
        name_ids[name].append(pid)
        return pid

    def apply_reg(pid, juan, pn):
        p = persons[pid]
        p["first_juan"] = min(p["first_juan"], juan)
        p["last_juan"] = max(p["last_juan"], juan)
        p["juans"].add(juan)
        if pn.get("type"):
            p["types"][pn["type"]] += 1
        for a in pn.get("aliases", []) or []:
            a = a.strip()
            if a and a not in p["aliases"]:
                p["aliases"].append(a)
        p["origin"] = p["origin"] or pn.get("origin") or ""
        p["zi"] = p["zi"] or pn.get("zi") or ""
        for c in pn.get("career", []) or []:
            if c and c not in p["career"]:
                p["career"].append(c)
        note = pn.get("note") or ""
        if note and note not in p["notes"]:
            p["notes"].append(note)

    # 泛稱人物：先為每條登記建號（高位身份跨卷歸併）
    high_ids = {}
    for name, rl in regs.items():
        if not is_generic(name):
            continue
        for juan, pn, key in rl:
            lbl = label_of(pn.get("note"), _txt(pn.get("career")), pn.get("origin"))
            if lbl in HIGH_LABEL:
                pid = high_ids.get((name, lbl)) or new_pid(name, juan)
                high_ids[(name, lbl)] = pid
                persons[pid]["label"] = lbl
            else:
                pid = new_pid(name, juan)
                persons[pid]["label"] = lbl
            pid_of_reg[key] = pid
            apply_reg(pid, juan, pn)

    # 全名人物：預設一個名字一號
    full_pid = {}
    for name, rl in regs.items():
        if is_generic(name):
            continue
        pid = full_pid.get(name) or new_pid(name, rl[0][0])
        full_pid[name] = pid
        for juan, pn, key in rl:
            pid_of_reg[key] = pid
            apply_reg(pid, juan, pn)

    # 同名異人：按官稱類別拆分（把原記錄拆散，各類重建一號）
    split_log, conflict_flag = {}, {}
    for name, ms in mentions.items():
        if is_generic(name) or name not in full_pid:
            continue
        reg_types = {pn.get("type") for _, pn, _ in regs.get(name, []) if pn.get("type")}
        cls = [(m, title_class(m[4]) or title_class(m[3])) for m in ms]
        remap = (ov.get("merge_class") or {}).get(name)      # 人工裁定：某類別的提及其實屬於另一類別的那個人（錯拆）
        if remap:
            cls = [(m, (remap.get(c, c) if c else c)) for m, c in cls]
        cnt = Counter(c for _, c in cls if c)
        pairs = [(a, b) for a in cnt for b in cnt if a < b and strict_conflict(a, b, reg_types)]
        if not pairs:
            if len(cnt) > 1:
                conflict_flag[name] = dict(cnt)
            continue
        majority = cnt.most_common(1)[0][0]
        base = full_pid[name]
        base_regs = list(regs.get(name, []))
        del persons[base]
        name_ids[name].remove(base)
        groups = {}
        for c, _ in cnt.most_common():
            pid = new_pid(name, 999)
            persons[pid]["disambig"] = c
            persons[pid]["basis"] = "據官稱類別拆分"
            groups[c] = pid
        for juan, pn, key in base_regs:
            t = pn.get("type")
            c = t if t in groups else None
            if c is None:
                inj = Counter(cc for (m, cc) in cls if cc and m[0] == juan)
                c = inj.most_common(1)[0][0] if inj else majority
            pid_of_reg[key] = groups[c]
            apply_reg(groups[c], juan, pn)
        for m, c in cls:
            if c not in groups:      # 官稱無法歸類的提及：歸入同卷多數類別，再退回全書多數類別
                inj = Counter(cc for (mm, cc) in cls if cc and mm[0] == m[0])
                c = inj.most_common(1)[0][0] if inj else majority
            pp = persons[groups[c]]
            pp["first_juan"] = min(pp["first_juan"], m[0])
            pp["last_juan"] = max(pp["last_juan"], m[0])
            pp["juans"].add(m[0])
        split_log[name] = {"pairs": [list(p) for p in pairs],
                           "titles": {c: sorted({(m[4] or m[3]) for m, cc in cls if cc == c})[:6] for c in cnt}}

    # ── 第二遍：生成事件，掛接人物／地點 ─────────────────────
    places, events, issues, amb_places = {}, [], [], {}
    type_conflict = []
    vol_generic = {}     # (泛稱, 卷) → pid：本卷沒有登記的泛稱人物按卷各立一號，不併入別卷同姓的婦女
    # 正德朝兩宮：太皇太后＝憲宗皇后王氏（孝貞，正德五年上徽號慈聖康壽），皇太后＝孝宗皇后張氏。
    # 孝肅太皇太后周氏卒於弘治十七年，只有原文明稱「孝肅」「周太后」時才是她（早期詞表曾誤導抽取）。
    if "孝貞太皇太后" not in full_pid:
        pid = new_pid("孝貞太皇太后", 999)
        persons[pid]["types"]["女性"] += 1
        persons[pid]["notes"].append("憲宗皇后王氏，武宗朝為太皇太后（正德五年上徽號慈聖康壽）；原文多只稱「太皇太后」「聖祖母」")
        full_pid["孝貞太皇太后"] = pid
    n_empress_fixed = 0
    n_as_fixed = 0

    def same_spot(cands: list):
        """候選條目的坐標都在半度（約五十公里）之內：是同一地的重複著錄（核心層與考訂層各有一條），不算重名異地。"""
        pts = [(x.get("lng"), x.get("lat")) for x in cands]
        if len(pts) < 2 or any(p[0] is None or p[1] is None for p in pts):
            return False
        return (max(p[0] for p in pts) - min(p[0] for p in pts) <= 0.5
                and max(p[1] for p in pts) - min(p[1] for p in pts) <= 0.5)

    def lid(raw, juan, text=None):
        n, cands = lookup_place(raw, gaz)
        q = places.get(n)
        if q is None:
            g = pick(cands, text) if cands else None
            resolved = bool(text and cands and sum(1 for x in cands if x.get("name") and x["name"] in text) == 1)
            q = places[n] = {"id": f"L{len(places) + 1:05d}", "name": n, "n_events": 0, "first_juan": juan,
                             "last_juan": juan, "geo": g,
                             "ambiguous": bool(cands and len(cands) > 1 and not resolved and not same_spot(cands))}
            if q["ambiguous"]:
                amb_places[n] = [{"modern": x.get("modern"), "region": x.get("region"), "prefecture": x.get("prefecture")}
                                 for x in cands]
        q["first_juan"] = min(q["first_juan"], juan)
        q["last_juan"] = max(q["last_juan"], juan)
        return q

    def mention_pid(name, juan, as_, title):
        ids = name_ids.get(name) or []
        if not ids:
            return None
        if is_generic(name):
            lbl = label_of(title, as_)
            if lbl in HIGH_LABEL and (name, lbl) in high_ids:
                return high_ids[(name, lbl)]
            own = [pid_of_reg[k] for j, _, k in regs.get(name, []) if j == juan]
            if own:
                return own[0]
            key = (name, juan)
            if key not in vol_generic:
                pid = new_pid(name, juan)
                persons[pid]["label"] = lbl
                vol_generic[key] = pid
            return vol_generic[key]
        if len(ids) == 1:
            return ids[0]
        c = title_class(title) or title_class(as_)
        if c:
            for pid in ids:
                if persons[pid]["disambig"] == c:
                    return pid
        return ids[0]

    for juan, data in vols:
        for eid in sorted(data["entries"]):
            x, rec = entries[eid], data["entries"][eid]
            offs = K.split_sents(x["text"])
            xtext = x["text"].translate(CHAR_FIX)
            for iss in rec.get("issues", []):
                issues.append({"juan": juan, "entry_id": eid, "issue": iss})
            for k, ev in enumerate(rec["events"], start=1):
                ss = sorted(ev["sents"])
                span = [offs[ss[0] - 1][0], offs[ss[-1] - 1][1]]
                roles = {}
                for role in ("main", "other"):
                    for p in ev.get(role, []):
                        nm = p["name"].strip()
                        # 卷二 WZ002-018 勸進箋「聖祖母之奉…宮中行三年之喪」說的是孝宗尊奉其祖母周太后（孝肅），掛孝肅無誤，不改；
                        # 卷三十一 WZ031-083「在周太后宮」追敘弘治末事，亦是孝肅；忌辰是身後之祭，正德間只能是弘治十七年已崩的孝肅（原文或作「〔孝〕肅」，錄文亦有訛字）
                        if nm == "孝肅太皇太后" and eid not in ("WZ002-018", "WZ031-083") and "忌辰" not in x["text"] and "孝肅" not in x["text"] and ("太皇太后" in (p.get("as") or "") + (p.get("title") or "") or "聖祖母" in (p.get("as") or "")):
                            nm = "孝貞太皇太后"      # 詞表誤導：原文本條未稱孝肅，正德間太皇太后為孝貞王氏
                            n_empress_fixed += 1
                        pid = mention_pid(nm, juan, (p.get("as") or "").strip(), p.get("title") or "")
                        if pid is None:
                            pid = new_pid(nm, juan)
                        pp = persons[pid]
                        pp["n_events"] += 1
                        pp["first_juan"] = min(pp["first_juan"], juan)
                        pp["last_juan"] = max(pp["last_juan"], juan)
                        pp["juans"].add(juan)
                        if role == "main":
                            pp["n_main"] += 1
                        else:
                            pp["n_other"] += 1
                        # 稱呼規範：as 須是該條原文裡的寫法。合寫官銜姓名（「太監李興」）而本名見於原文的改記本名；
                        # 「得旨」「傳旨」是批答方式不是稱呼；其餘原文裡找不到的（原文作「有旨」而記作「上」、錄文把姓名切斷）清空
                        as_ = (p.get("as") or "").strip()
                        a0 = as_.translate(CHAR_FIX)
                        if a0 and a0 not in xtext:
                            as_ = next((f for f in [pp["name"]] + pp["aliases"]
                                        if len(f) >= 2 and f.translate(CHAR_FIX) in a0 and f.translate(CHAR_FIX) in xtext), "")
                        if as_.translate(CHAR_FIX) in AS_NOT_FORM:
                            as_ = ""
                        if as_ != (p.get("as") or "").strip():
                            n_as_fixed += 1
                        if as_ and as_ != nm and len(as_) <= 8 and as_ not in pp["aliases"]:
                            pp["aliases"].append(as_)
                        roles[pid] = {"role": role, "as": as_, "title": p.get("title") or "", "action": p.get("action") or ""}
                # 上級政區修飾語自動補掛：「四川茂州地震」「遼東撫安堡」——政區名緊接已記的下級地名時，政區一併記入
                etext = x["text"][span[0]:span[1]].translate(CHAR_FIX)
                extra = region_qualifiers(etext, [nm.translate(CHAR_FIX).strip() for nm in ev.get("places", [])], region_names)
                pls, pl_names = [], []
                for nm in list(ev.get("places", [])) + extra:
                    if norm_place(nm) in not_place:
                        continue
                    q = lid(nm, juan, x["text"])
                    q["n_events"] += 1
                    if q["id"] not in pls:
                        pls.append(q["id"])
                        pl_names.append(q["name"])
                events.append({
                    "event_id": f"E{len(events) + 1:06d}", "entry_id": eid, "k": k, "juan": juan,
                    "date": x["date"], "date_flags": [f.get("type") for f in x.get("flags", [])],
                    "type": ev["type"], "subtype": ev.get("subtype", ""), "summary": ev["summary"],
                    "places": pls, "place_names": pl_names,
                    "persons": roles, "main": [r for r, v in roles.items() if v["role"] == "main"],
                    "other": [r for r, v in roles.items() if v["role"] == "other"],
                    "institutions": ev.get("institutions", []),
                    # 皇帝列為人物即視為皇帝相關事件（規範：emperor=true）
                    "emperor": bool(ev.get("emperor", False)) or any(persons[r]["name"] == "朱厚照" for r in roles),
                    "flags": ev.get("flags", []), "time_note": ev.get("time_note", "") or "",
                    "sents": ss, "span": span, "source_url": url_of[juan],
                })

    # ── 宗室姓名歸併：「朱X」與「X」並存且 X 屬宗室 → 併入「朱X」─────────
    merge_log = []
    for n in list(name_ids):
        if n.startswith("朱") and len(n) >= 3 and n[1:] in name_ids:
            for b in name_ids[n[1:]]:
                pb = persons[b]
                if pb["types"] and set(pb["types"]) <= {"宗室"}:
                    a = persons[name_ids[n][0]]
                    for e in events:
                        if b in e["persons"]:
                            e["persons"][a["id"]] = e["persons"].pop(b)
                    a["aliases"] = sorted(set(a["aliases"]) | {n[1:]} | set(pb["aliases"]) - {n})
                    for key in ("n_events", "n_main", "n_other"):
                        a[key] += pb[key]
                    a["career"] = a["career"] + [c for c in pb["career"] if c not in a["career"]]
                    a["notes"] = a["notes"] + [c for c in pb["notes"] if c not in a["notes"]]
                    a["first_juan"] = min(a["first_juan"], pb["first_juan"])
                    a["last_juan"] = max(a["last_juan"], pb["last_juan"])
                    del persons[b]
                    name_ids[n[1:]].remove(b)
                    merge_log.append({"merged": n[1:], "into": n})
    for e in events:
        e["main"] = [r for r, v in e["persons"].items() if v["role"] == "main"]
        e["other"] = [r for r, v in e["persons"].items() if v["role"] == "other"]

    # ── 稱號型人名歸併：以「皇太后」「太皇太后」「張皇后」等稱號為名登記的人物，併入其人 ──
    def merge_pid(src, dst, why):
        if src == dst or src not in persons or dst not in persons:
            return
        a, b = persons[dst], persons[src]
        for e in events:
            if src in e["persons"]:
                role = e["persons"].pop(src)
                e["persons"][dst] = role
            for key in ("main", "other"):
                if src in e[key]:
                    lst = [dst if x == src else x for x in e[key]]
                    seen = set()
                    e[key] = [x for x in lst if not (x in seen or seen.add(x))]
        a["aliases"] = sorted((set(a["aliases"]) | set(b["aliases"]) | {b["name"]} - {a["name"]}))
        for key in ("n_events", "n_main", "n_other"):
            a[key] += b[key]
        a["types"] = a["types"] + b["types"]
        a["career"] = a["career"] + [c for c in b["career"] if c not in a["career"]]
        a["notes"] = a["notes"] + [c for c in b["notes"] if c not in a["notes"]]
        a["first_juan"] = min(a["first_juan"], b["first_juan"])
        a["last_juan"] = max(a["last_juan"], b["last_juan"])
        a["juans"] |= b["juans"]
        del persons[src]
        if src in name_ids.get(b["name"], []):
            name_ids[b["name"]].remove(src)
        if not name_ids.get(b["name"]):
            name_ids.pop(b["name"], None)
        merge_log.append({"merged": b["name"], "into": a["name"], "why": why})

    TITLE_MERGES = [("皇太后", "張氏", "皇太后"), ("張皇后", "張氏", "皇太后"), ("聖母皇太后", "張氏", "皇太后"),
                    ("太皇太后", "孝貞太皇太后", None), ("聖祖母", "孝貞太皇太后", None), ("聖祖母皇太后", "孝貞太皇太后", None),
                    ("慈聖康壽太皇太后", "孝貞太皇太后", None), ("英宗", "朱祁鎮", None)]
    for src_name, tgt_name, tgt_label in TITLE_MERGES:
        if tgt_label:
            dst = high_ids.get((tgt_name, tgt_label))
        else:
            dst = full_pid.get(tgt_name)
        if dst is None:
            continue
        for sp in list(name_ids.get(src_name, [])):
            if tgt_label and is_generic(src_name) and persons[sp]["label"] != tgt_label:
                continue      # 泛稱只併同身份者
            merge_pid(sp, dst, "稱號型人名歸併")
    # 「周氏」只有稱呼帶「太后」（周太后、太皇太后周氏）時才是孝肅太皇太后；其餘周氏是別的婦女
    if full_pid.get("孝肅太皇太后"):
        for sp in list(name_ids.get("周氏", [])):
            hits = [e["persons"][sp] for e in events if sp in e["persons"]]
            if hits and all("太后" in (v.get("title") or "") + (v.get("as") or "") for v in hits):
                merge_pid(sp, full_pid["孝肅太皇太后"], "稱號型人名歸併（周氏之稱太后者）")

    # ── 人工裁定：截字／訛字改名併入正名；刪去誤登記成人物的詞語 ──────────
    n_renamed = n_deleted = 0
    for src_name, dst_name in (ov.get("rename") or {}).items():
        for sp in list(name_ids.get(src_name, [])):
            dsts = name_ids.get(dst_name)
            if not dsts:
                dsts = [new_pid(dst_name, 999)]
                full_pid[dst_name] = dsts[0]
            merge_pid(sp, dsts[0], f"人工裁定：{src_name} 併入 {dst_name}（截字／訛字／稱號型人名）")
            n_renamed += 1
    for name in ov.get("delete") or []:
        for sp in list(name_ids.get(name, [])):
            for e in events:
                e["persons"].pop(sp, None)
            del persons[sp]
            name_ids[name].remove(sp)
            if not name_ids.get(name):
                name_ids.pop(name, None)
            merge_log.append({"deleted": name, "why": "人工裁定：非人名"})
            n_deleted += 1
    for e in events:
        e["main"] = [r for r, v in e["persons"].items() if v["role"] == "main"]
        e["other"] = [r for r, v in e["persons"].items() if v["role"] == "other"]
        if any(persons[r]["name"] == "朱厚照" for r in e["persons"]):      # 改名併入皇帝後，事件改標為皇帝相關
            e["emperor"] = True

    # ── 神祇補掛：條文裡明書某位神祇（「后土之神」「旗纛之神」「京都太倉之神」…），而本條各事件都沒掛 → 掛在含該字樣的事件上 ──
    #   全書祭告條多數已把受祭之神掛作 other，少數卷的補標員判為「非人物，不掛」；既設神祇一類，統一補齊
    _set_type = ov.get("set_type") or {}
    deities = {pid: p for pid, p in persons.items()
               if (p["disambig"] or _set_type.get(p["name"]) or (p["types"].most_common(1)[0][0] if p["types"] else "")) == "神祇"}
    evs_of = defaultdict(list)
    for e in events:
        evs_of[e["entry_id"]].append(e)
    n_deity = 0
    for eid, evs in evs_of.items():
        xtext = entries[eid]["text"].translate(CHAR_FIX)
        linked = {r for e in evs for r in e["persons"]}
        for pid, p in deities.items():
            if pid in linked:
                continue
            form = next((f for f in [p["name"]] + p["aliases"] if len(f) >= 3 and f.translate(CHAR_FIX) in xtext), None)
            if form is None:
                continue
            target = next((e for e in evs if form.translate(CHAR_FIX) in xtext[e["span"][0]:e["span"][1]]), evs[0])
            target["persons"][pid] = {"role": "other", "as": form, "title": "神祇", "action": "受"}
            target["other"].append(pid)
            q = persons[pid]
            q["first_juan"], q["last_juan"] = min(q["first_juan"], target["juan"]), max(q["last_juan"], target["juan"])
            q["juans"].add(target["juan"])
            n_deity += 1

    # ── 人工裁定：同名而確為另一人（同一身分類別，程序拆不開）→ 指定各卷的事件另立一號或改掛到指定的人 ──
    #   {"姓名": {"juans": [卷…] 或 "since": 起卷, "class": 另立一號的類別, "to": 既有姓名, "to_class": 其類別, "note": "依據"}}
    #   to_tag：目標同姓名有幾號時，按標籤指定併入哪一號；main：留在原號那個人的身份說明（class／orig_class／tag／note）
    n_split = n_alias_resplit = 0

    def pids_of(name):
        return [pid for pid in name_ids.get(name, []) if pid in persons]

    todo = [(name, rule) for name, rules in (ov.get("split_at") or {}).items() for rule in (rules if isinstance(rules, list) else [rules])]
    for name, rule in [x for x in todo if not x[1].get("to")] + [x for x in todo if x[1].get("to")]:
        # 併入既有人物的規則排在最後（連別的姓名的也排在後面）：等各處的組都立好號，再按標籤認目標
            ids = pids_of(name)
            if not ids:
                continue
            juans = set(rule.get("juans") or [])
            evids = set(rule.get("events") or [])            # 按事件指定（條號．事件序）：同卷裡兩個同名者並見時用
            since = rule.get("since")
            hit = lambda e, j: (f"{e['entry_id']}.{e['k']}" in evids) if evids else ((j in juans) if juans else (j >= int(since)))  # noqa: E731
            dst = None
            if rule.get("to"):
                cands = pids_of(rule["to"])
                dst = next((pid for pid in cands if (not rule.get("to_class") or persons[pid]["disambig"] == rule["to_class"])
                            and (not rule.get("to_tag") or persons[pid].get("tag") == rule["to_tag"])), None)
                if dst is None and rule.get("to_tag"):      # 指定了目標的標籤卻找不到（同名有好幾號時）→ 寧可不改掛，記下來
                    issues.append({"name": name, "note": f"改掛目標 {rule['to']}〔{rule['to_tag']}〕找不到，未改掛"})
                    continue
                if dst is None and cands:
                    dst = cands[0]
            if dst is None:
                dst = new_pid(name, 999)
                persons[dst]["disambig"] = rule.get("class") or "另一人"
                persons[dst]["tag"] = (rule.get("tag") or rule.get("class") or "另一人")[:12]
                persons[dst]["basis"] = "人工裁定：與前面同名者為另一人"
                if rule.get("note"):
                    persons[dst]["notes"].append(rule["note"])
            hit_any = False
            for e in events:
                if not hit(e, e["juan"]):
                    continue
                hit_any = True
                for src in ids:
                    if src != dst and src in e["persons"]:
                        e["persons"][dst] = e["persons"].pop(src)
            if not hit_any:
                if dst not in name_ids.get(rule.get("to") or "", []):   # 這一組一個事件也沒對上 → 剛立的空號撤掉
                    del persons[dst]
                    name_ids[name].remove(dst)
                continue
            n_split += 1
            if rule.get("to") and rule.get("note") and rule["note"] not in persons[dst]["notes"]:
                persons[dst]["notes"].append(rule["note"])          # 併入既有的人物時，把裁定依據記在目標人物名下
            main = rule.get("main") or {}          # 留在原號的那一個人的身份說明
            cmp_cls = main.get("orig_class") or main.get("class")
            for pid in ids:
                if (pid == dst and not rule.get("to")) or persons[pid].get("basis") == "人工裁定：與前面同名者為另一人":
                    continue      # 另立的新號不記；併回原號（to 指向本姓名）時，原號正是要記的對象
                if cmp_cls and persons[pid].get("disambig") and persons[pid]["disambig"] != cmp_cls:
                    continue                   # 同名而按類別拆成幾號時，身份說明只記在被覆核的那一類
                if main.get("class") and main.get("orig_class") and main["class"] != main["orig_class"]:
                    persons[pid]["disambig"] = main["class"]       # 覆核員改正了原號的身份類別
                if main.get("tag"):
                    persons[pid]["tag"] = main["tag"][:12]
                if main.get("note") and main["note"] not in persons[pid]["notes"]:
                    persons[pid]["notes"].append(main["note"])
            merge_log.append({"split": name, "juans": sorted(juans) or (f"{len(evids)} 個事件" if evids else f"卷{since}起"), "to": persons[dst]["name"],
                              "to_id": persons[dst]["id"], "note": rule.get("note", "")})
    if ov.get("split_at"):                       # 改掛之後重新點算每人的事件數與卷次範圍（先歸零，免得沿用改掛前的範圍）
        for p in persons.values():
            p["n_events"] = p["n_main"] = p["n_other"] = 0
            p["juans"], p["first_juan"], p["last_juan"] = set(), 999, 0
        for e in events:
            for r, v in e["persons"].items():
                p = persons[r]
                p["n_events"] += 1
                p["juans"].add(e["juan"])
                p["first_juan"] = min(p["first_juan"], e["juan"])
                p["last_juan"] = max(p["last_juan"], e["juan"])
                if v["role"] == "main":
                    p["n_main"] += 1
                else:
                    p["n_other"] += 1
        for e in events:
            e["main"] = [r for r, v in e["persons"].items() if v["role"] == "main"]
            e["other"] = [r for r, v in e["persons"].items() if v["role"] == "other"]
        for pid in [q for q, p in persons.items()          # 另立了號卻一個事件也沒掛上的空號，撤掉（不算同名之列）
                    if p["n_events"] == 0 and p.get("basis") == "人工裁定：與前面同名者為另一人"]:
            name_ids[persons[pid]["name"]].remove(pid)
            if not name_ids[persons[pid]["name"]]:
                name_ids.pop(persons[pid]["name"], None)
            del persons[pid]
        for sn in (ov.get("set_note") or []):       # 主控：原號的抽取備註混有同名別人的履歷 → 換成指定的說明
            for pid in pids_of(sn["name"]):
                if (not sn.get("tag") or persons[pid].get("tag") == sn["tag"]) \
                        and (not sn.get("orig_class") or persons[pid].get("disambig") in (sn["orig_class"], "")):
                    persons[pid]["notes"] = list(sn.get("notes") or [])
        # 同名拆分後：各號的別名只留自己事件裏用過的稱呼；只出現在同名另一號事件裏的稱呼（拆分前共用）不再算它的別名
        as_owner = defaultdict(set)
        for e in events:
            for r, v in e["persons"].items():
                if v.get("as"):
                    as_owner[(persons[r]["name"], v["as"])].add(r)
        for p in persons.values():
            if len(name_ids.get(p["name"], [])) < 2:
                continue
            owners = [as_owner.get((p["name"], a)) for a in p["aliases"]]
            p["aliases"] = [a for a, o in zip(p["aliases"], owners) if not o or p["id"] in o]
            n_alias_resplit += sum(1 for o in owners if o and p["id"] not in o)

    for e in events:      # 改掛之後：凡掛了皇帝的事件一律標為皇帝相關
        if not e["emperor"] and any(persons[r]["name"] == "朱厚照" for r in e["persons"]):
            e["emperor"] = True

    # ── 別名清洗：泛稱官銜（駙馬都尉、王子…）、多人共用的稱呼、單字 → 不作別名 ──
    owners = defaultdict(set)
    for p in persons.values():
        for a in p["aliases"]:
            owners[a].add(p["name"])
    n_alias_dropped = 0
    for p in persons.values():
        keep = []
        for a in p["aliases"]:
            # 泛稱人物（某氏、單名）的「母妃張氏」「簡王夫人張氏」倒是辨認其人的線索，保留
            if len(a) <= 1 or ALIAS_PUNCT.search(a) or len(owners[a]) > 1 or (GENERIC_ALIAS_RE.search(a) and p["name"] not in a) \
                    or (not p["generic"] and len(p["name"]) >= 2 and p["name"] in a):      # 含有本名的合寫（「大學士楊廷和」「楊廷和等」）不是別名
                n_alias_dropped += 1
                continue
            keep.append(a)
        p["aliases"] = keep

    # ── 人工裁定：別名、類型、備註 ─────────────────────────────
    for name, al in (ov.get("drop_alias") or {}).items():
        for pid in pids_of(name):
            persons[pid]["aliases"] = [a for a in persons[pid]["aliases"] if a not in set(al)]
    for name, al in (ov.get("add_alias") or {}).items():
        for pid in pids_of(name):
            for a in al:
                if a and a not in persons[pid]["aliases"]:
                    persons[pid]["aliases"].append(a)
    for name, tp in (ov.get("set_type") or {}).items():
        for pid in pids_of(name):
            persons[pid]["force_type"] = tp
    for name, nt in (ov.get("add_note") or {}).items():
        for pid in pids_of(name):
            if nt not in persons[pid]["notes"]:
                persons[pid]["notes"].append(nt)
    n_class_merged = sum(len(v) for v in (ov.get("merge_class") or {}).values())

    # ── 輸出人物表 ───────────────────────────────────────────
    # 一次事件也沒掛的人物（抽取時登記而從未掛上、或同名另立後原號已空）不列入人物表
    used = {r for e in events for r in list(e["main"]) + list(e["other"])}
    plist, namesakes = [], {}
    n_empty = 0
    for p in persons.values():
        if p["id"] not in used:
            n_empty += 1
            continue
        types = [t for t, _ in p["types"].most_common() if t != "其他"] or [t for t, _ in p["types"].most_common()]
        p["note"] = "；".join(p["notes"])
        rec = {
            "id": p["id"], "name": p["name"], "disambig": p["disambig"], "tag": p["tag"], "label": p["label"],
            "display": p["name"] + (f"〔{p['tag']}〕" if p["tag"] else (f"〔{p['disambig']}〕" if p["disambig"] else ""))
                         + (f"（{p['label']}）" if p["label"] and not p["disambig"] else ""),
            "type": p["disambig"] or p.get("force_type") or (types[0] if types else "其他"), "type_votes": dict(p["types"]),
            "aliases": p["aliases"][:12], "origin": p["origin"], "zi": p["zi"], "career": p["career"][:40],
            "note": p["note"], "first_juan": p["first_juan"], "last_juan": p["last_juan"],
            "n_juans": len(p["juans"]), "n_events": p["n_events"], "n_main": p["n_main"], "n_other": p["n_other"],
            "generic": p["generic"], "namesake_group": len(name_ids[p["name"]]) if not p["generic"] else 0,
        }
        if not p["disambig"] and len(types) > 1 and not set(types) <= {"文官", "武官", "勳臣"}:
            type_conflict.append({"name": p["name"], "id": p["id"], "types": dict(p["types"]), "note": "同名而身份類型不一，疑為同名異人，待核"})
            rec["type_conflict"] = True
        plist.append(rec)
        if not p["generic"] and len(name_ids[p["name"]]) > 1:
            namesakes.setdefault(p["name"], []).append({
                "id": p["id"], "type": rec["type"], "n_events": p["n_events"], "first_juan": p["first_juan"],
                "last_juan": p["last_juan"], "career": p["career"][:3], "note": p["note"][:80]})
    plist.sort(key=lambda p: p["id"])
    (C.REVIEW / "person_merges.json").write_text(json.dumps(merge_log, ensure_ascii=False, indent=1), encoding="utf-8")
    (C.DATA / "persons.json").write_text(json.dumps(plist, ensure_ascii=False, indent=0), encoding="utf-8")
    for name, info in split_log.items():
        namesakes.setdefault(name, []).append({"basis": info})
    (C.REVIEW / "persons_namesakes.json").write_text(json.dumps(namesakes, ensure_ascii=False, indent=1), encoding="utf-8")
    (C.REVIEW / "persons_type_conflict.json").write_text(json.dumps(type_conflict, ensure_ascii=False, indent=0), encoding="utf-8")

    # ── 輸出地點表 ───────────────────────────────────────────
    unlocated = []
    for q in places.values():
        if not q["geo"] or q["geo"].get("lng") is None:
            unlocated.append({"name": q["name"], "n_events": q["n_events"], "first_juan": q["first_juan"]})
    (C.DATA / "places.json").write_text(json.dumps(sorted(places.values(), key=lambda q: q["id"]),
                                                    ensure_ascii=False, indent=0), encoding="utf-8")
    unlocated.sort(key=lambda z: -z["n_events"])
    (C.REVIEW / "places_unlocated.json").write_text(json.dumps(unlocated, ensure_ascii=False, indent=0), encoding="utf-8")
    (C.REVIEW / "places_ambiguous.json").write_text(json.dumps(amb_places, ensure_ascii=False, indent=0), encoding="utf-8")
    with (C.REVIEW / "issues.jsonl").open("w", encoding="utf-8") as fo:
        for z in issues:
            fo.write(json.dumps(z, ensure_ascii=False) + "\n")
    (C.DATA / "meta" / "juan_status.json").write_text(
        json.dumps({str(k): v for k, v in juan_status.items()}, ensure_ascii=False), encoding="utf-8")
    with (C.DATA / "events.jsonl").open("w", encoding="utf-8") as fo:
        for e in events:
            fo.write(json.dumps(e, ensure_ascii=False) + "\n")

    n_main_only = sum(1 for e in events if not e["main"])
    print(f"已合併卷數 {n_juan_done}/197；事件 {len(events):,}；人物 {len(plist):,}（泛稱 {sum(1 for p in plist if p['generic'])}，"
          f"同名拆分 {sum(len(v) for k, v in split_log.items())} 類／{len(split_log)} 名）；地點 {len(places):,}"
          f"（已定位 {len(places) - len(unlocated):,}，未定位 {len(unlocated):,}，重名待核 {len(amb_places)}）")
    print(f"別名清洗捨棄 {n_alias_dropped} 個泛稱／共用別名；宗室姓名歸併 {len(merge_log)} 例；同名身份衝突待核 {len(type_conflict)} 人；抽取備註 {len(issues)} 條；"
          f"無主體人物事件 {n_main_only}；太皇太后正名（孝肅→孝貞）{n_empress_fixed} 處；稱呼規範 {n_as_fixed} 處；神祇補掛 {n_deity} 處；"
          f"同名拆分後別名歸位 {n_alias_resplit} 個")
    if ov:
        print(f"人工裁定（person_overrides.json）：同類合併 {n_class_merged} 類、改名併入 {n_renamed} 號、刪誤登記 {n_deleted} 號、"
              f"別名 {len(ov.get('drop_alias') or {}) + len(ov.get('add_alias') or {})} 人、類型 {len(ov.get('set_type') or {})} 人、"
              f"同名另立或改掛 {n_split} 號")
    print(f"無事件的人物不列入：{n_empty} 號")


if __name__ == "__main__":
    main()
