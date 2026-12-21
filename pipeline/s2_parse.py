# -*- coding: utf-8 -*-
"""s2_parse.py —— 把 197 卷繁體原文切成「條」（以○分隔的記事單元），並由干支程序化定日期。

輸入：data/raw/pages/NNN.json（s1 抓取結果）、data/raw/catalog_wz.json
輸出：data/entries.jsonl                 每條一行的結構化記錄（原文逐字保留）
      data/meta/months.json             每卷月錨（年、月、朔干支、朔日儒略日）與校驗結果
      data/reports/parse_anomalies.json 解析標記清單

程序化保證：
  ① 條級字符覆蓋：全部條的 raw 拼回去 == 卷身正文（扣除卷尾題），覆蓋率 100%；
  ② 月錨：各卷朔日先按「冬至在十一月」規則粗估絕對位置（誤差 < ±18 日），在 60 日周期內取最近干支日；
          再以「相鄰卷朔日間隔 ∈ {29, 30}」作全書動態規劃約束，自動糾正月頭干支的訛誤（並留標記）；
          無「朔」字月頭而以完整年月紀日開頭的卷（如卷九十二「九月癸酉」），以該日須落在本月為約束；
  ③ 日序 = 該條干支日 − 朔日 + 1；超出 30 者自然歸入下月（如卷末所記下月初一之事）；
          以最長不下降子序列識別離群日期頭，離群者若能以「同干或同支」唯一復原則給出推定值，否則照錄並標記；
  ④ 跨卷重複：站點按影抄本頁邊界分卷，若卷首/卷尾帶有鄰卷文字，逐字比對後標記 dup_of_prev / dup_of_next。
用法：python -I pipeline/s2_parse.py
"""
import sys
import json
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import common as K  # noqa: E402

C.setup_console()

CIRC = "○"  # U+25CB，實錄分條符號
ERA_BASE = {"弘治": 1488, "正德": 1506}  # 年號元年對應公元年
SOLSTICE_2000 = 2451900  # 2000-12-21 冬至的儒略日

STEM_C = "甲乙丙丁戊己庚辛壬癸戍已戌巳"
BRANCH_C = "子丑寅卯辰巳午未申酉戌亥已己戍戊"
HEADER_RE = re.compile(
    r"(?P<era>弘治|正德)(?P<y>元|[一二三四五六七八九十]+)年(?P<pre>[春夏秋冬閏]*)"
    r"(?P<m>[正一二三四五六七八九十]+)月"
    r"(?:"
    r"(?:(?P<gz>[" + STEM_C + "][" + BRANCH_C + "])|(?P<gz1>[子丑寅卯辰巳午未申酉戌亥]))朔(?P<sep>[，。；,;.]?)"
    r"|(?P<gz2>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])[，。；,;.]"
    r")", re.S)
INLINE_RE = re.compile(r"(?P<leap>閏)?(?P<m>[正一二三四五六七八九十]{1,2})月"
                       r"(?P<gz>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])朔")
HEAD_WORD_RE = re.compile(
    r"^(?P<w>是月|本月|是歲|是年|是日|是時|上旬|中旬|下旬|朔日|朔|望|晦)(?P<sep>[，。；：,;:.]?)(?P<rest>.*)$", re.S)
TAIL_RE = re.compile(r"(?:大明|太明)?[^。○]{0,36}實錄(?:卷)?之([一二三四五六七八九十百〇]{1,6})(?:終)?\s*$")
TOC_RE = re.compile(r"卷之([一二三四五六七八九十百]+)(?:[，,]\s*)?(?P<era>弘治|正德)(?P<y>元|[一二三四五六七八九十]+)年"
                    r"(?P<leap>閏)?(?P<m>[正一二三四五六七八九十]+)月")


def month_num(m: str) -> int:
    return 1 if m == "正" else K.cn_to_int(m)


def year_num(s: str) -> int:
    return 1 if s == "元" else K.cn_to_int(s)


def norm_gz(s: str):
    return K.normalize_ganzhi(s)[0] if len(s) == 2 else None


def approx_shuo_jdn(year_ce: int, month: int, leap_before: bool = False) -> int:
    """粗估某年某月朔日（誤差 < ±18 日），僅用於在 60 日周期中選取干支日。"""
    sol = lambda y: SOLSTICE_2000 + round(365.2422 * (y - 2000))  # noqa: E731
    if month == 11:
        base = sol(year_ce) - 14.5
    elif month == 12:
        base = sol(year_ce) + 15
    else:
        base = sol(year_ce - 1) + 44 + 29.5 * (month - 1)
    if leap_before:
        base += 29.5
    return int(round(base))


def head_ganzhi(text: str):
    """把條開頭兩字識別為干支日期頭。返回 (規範干支, 頭字串, 正文, 是否訛字修正) 或 None。"""
    if len(text) < 2:
        return None
    gz, fixed = K.normalize_ganzhi(text[:2])
    if gz is None:
        return None
    sep = re.match(r"^[。，；、：,;:.．]?", text[2:]).group(0)
    return gz, text[:2] + sep, text[2 + len(sep):], fixed


def hdr_parts(m):
    """月頭匹配 → (干支原文, 是否「朔」字月頭)。"""
    if m.group("gz"):
        return m.group("gz"), True
    if m.group("gz1"):
        return m.group("gz1"), True
    return m.group("gz2"), False


def is_header_candidate(m) -> bool:
    """「年月X朔」為月頭；無「朔」字者須位於卷首且為合法干支（如「正德七年九月癸酉，……」）。"""
    gz, shuo = hdr_parts(m)
    return shuo or (m.start() == 0 and norm_gz(gz) is not None)


def parse_toc(rec: dict) -> dict:
    """解析目錄頁：卷號 → (年號, 年, 月, 閏)。作為卷級獨立核對清單。"""
    text = "".join(ln["content"] for q in rec["paragraphs"] for ln in json.loads(q["content"])["lines"]
                   if ln.get("lineType") == 1)
    out = {}
    for m in TOC_RE.finditer(text):
        try:
            out[K.cn_to_int(m.group(1))] = (m.group("era"), year_num(m.group("y")), m.group("m"), bool(m.group("leap")))
        except ValueError:
            pass
    return out


def body_of(rec: dict):
    """合併卷內全部正文字行，記錄影抄本頁切換點。"""
    paras = sorted(rec["paragraphs"], key=lambda q: q["inChapterOrder"])
    parts, marks, titles, notes = [], [], [], []
    off = 0
    for q in paras:
        if q.get("contentEncryptType"):
            notes.append({"type": "content_encrypted", "paragraph": q.get("inChapterOrder")})
        if q.get("paragraphType") not in (1, None):
            notes.append({"type": "unusual_paragraph_type", "paragraph": q.get("inChapterOrder"),
                          "paragraphType": q.get("paragraphType")})
        lines = json.loads(q["content"])["lines"]
        titles += [ln["content"] for ln in lines if ln.get("lineType") == 4]
        ptxt = "".join(ln["content"] for ln in lines if ln.get("lineType") == 1)
        if not ptxt:
            continue
        marks.append((off, q.get("startPageId")))
        pos = 0
        for ln in lines:
            if ln.get("lineType") == 3:
                pid = (ln.get("pagePass") or {}).get("PageId")
                if pid:
                    marks.append((off + pos, pid))
            elif ln.get("lineType") == 1:
                pos += len(ln["content"])
        parts.append(ptxt)
        off += len(ptxt)
    dedup = []
    for o, pid in sorted(marks, key=lambda t: t[0]):
        if dedup and dedup[-1][1] == pid:
            continue
        dedup.append((o, pid))
    return "".join(parts), dedup, titles, notes


def pages_of(marks, start, end):
    """返回 [start, end) 區間觸及的影抄本頁 ID（有序去重）。"""
    out, cur = [], None
    for o, pid in marks:
        if o <= start:
            cur = pid
        elif o < end:
            if cur and (not out or out[-1] != cur):
                out.append(cur)
            cur = pid
        else:
            break
    if cur and (not out or out[-1] != cur):
        out.append(cur)
    return [p for p in out if p]


def structure(rec: dict) -> dict:
    """第一階段：卷尾題、月頭、逐條切分（不定日期）。"""
    juan = rec["juan"]
    body, marks, titles, notes = body_of(rec)
    flags = list(notes)
    info = {"juan": juan, "chapter_id": rec["chapter_id"], "name_t": rec["name_t"],
            "title_in_text": titles[0] if titles else None}

    # 卷尾題：可能是本卷題、下一卷題（影抄本版式所致），或缺失
    mt = TAIL_RE.search(body)
    if mt and "武宗" in mt.group(0):
        try:
            tn = K.cn_to_int(mt.group(1))
        except ValueError:
            tn = None
        info["tail_title"] = body[mt.start():]
        info["tail_title_juan"] = tn
        if tn not in (juan, juan + 1):
            flags.append({"type": "tail_title_number_odd", "tail": mt.group(0), "parsed": tn})
        body = body[:mt.start()]
    else:
        info["tail_title"] = None
        flags.append({"type": "tail_title_absent"})

    first = body.find(CIRC)
    cands = [h for h in HEADER_RE.finditer(body) if is_header_candidate(h)]
    hm = next((h for h in cands if first < 0 or h.start() <= first), None)
    lead_end = len(body) if first < 0 else first
    lead = body[:lead_end]
    extra = [h for h in cands if hm is None or h.start() > hm.end()]

    header = None
    if hm:
        gz_raw, has_shuo = hdr_parts(hm)
        gz = norm_gz(gz_raw) if len(gz_raw) == 2 else None
        header = {"era": hm.group("era"), "y": year_num(hm.group("y")), "m": hm.group("m"),
                  "leap": "閏" in hm.group("pre"), "gz_raw": gz_raw, "gz": gz if has_shuo else None,
                  "lead_gz": gz if not has_shuo else None, "shuo": has_shuo,
                  "text": hm.group(0), "start": hm.start(), "end": hm.end()}
        if has_shuo and gz is None:
            flags.append({"type": "shuo_ganzhi_lacuna", "raw": gz_raw})
    else:
        flags.append({"type": "month_header_missing", "lead_tail": lead[-40:]})

    items = []

    def add(kind, off, raw, head, text, gz_raw=None, gz=None, fixed=False, head_word=None, day_from_gz=False):
        items.append({"kind": kind, "off": off, "raw": raw, "head": head, "text": text,
                      "gz_raw": gz_raw, "gz": gz, "fixed": fixed, "head_word": head_word,
                      "day_from_gz": day_from_gz})

    preamble = lead[: hm.start()] if hm else lead
    if preamble:
        add("preamble", 0, preamble, "", preamble)
    if hm:
        rest = lead[hm.end():]
        if header["shuo"]:
            if rest:
                add("first", hm.start(), lead[hm.start():], hm.group(0), rest, gz_raw=header["gz_raw"], gz=header["gz"])
            else:
                add("head", hm.start(), hm.group(0), hm.group(0), hm.group(0),
                    gz_raw=header["gz_raw"], gz=header["gz"])
        else:
            add("first", hm.start(), lead, hm.group(0), rest, gz_raw=header["gz_raw"], gz=header["lead_gz"],
                day_from_gz=True)

    bounds = sorted({m.start() for m in re.finditer(CIRC, body) if m.start() >= lead_end}
                    | {h.start() for h in extra})
    for k, s in enumerate(bounds):
        e = bounds[k + 1] if k + 1 < len(bounds) else len(body)
        raw = body[s:e]
        if raw.startswith(CIRC):
            inner = raw[1:]
            h = head_ganzhi(inner)
            if h:
                gz, head, text, fixed = h
                add("circ", s, raw, head, text, gz_raw=inner[:2], gz=gz, fixed=fixed)
            else:
                wm = HEAD_WORD_RE.match(inner)
                if wm:
                    w = wm.group("w")
                    add("circ", s, raw, inner[: len(w) + len(wm.group("sep"))], wm.group("rest"), head_word=w)
                else:
                    add("circ", s, raw, "", inner)
        else:
            mh = HEADER_RE.match(body, s)
            gz_raw, _ = hdr_parts(mh)
            gz = norm_gz(gz_raw) if len(gz_raw) == 2 else None
            add("extra", s, raw, mh.group(0), body[mh.end():e], gz_raw=gz_raw, gz=gz)

    joined = "".join(x["raw"] for x in items)
    info["n_items"] = len(items)
    info["n_chars"] = len(body)
    if joined != body:
        flags.append({"type": "char_coverage_fail", "body": len(body), "covered": len(joined)})
    if extra:
        flags.append({"type": "extra_month_header_inside_body", "texts": [h.group(0) for h in extra]})
    return {"info": info, "flags": flags, "items": items, "body": body, "marks": marks, "header": header}


def dated_items(r: dict):
    """卷內帶干支日期頭的條（含「九月癸酉」式卷首）。"""
    return [x for x in r["items"] if x.get("gz") and (x["kind"] == "circ" or x.get("day_from_gz"))]


def resolve_month_anchors(st: list, toc: dict, anomalies: list):
    """第二階段：為每卷確定朔日儒略日。絕對粗估取最近干支日 → 全書 29/30 鏈動態規劃。"""
    n = len(st)
    alts, gcands, leap_seen = [], [], set()
    for r in st:
        h, juan = r["header"], r["info"]["juan"]
        cand = []
        if h:
            cand.append((h["era"], h["y"], h["m"], h["leap"], "header"))
        if toc.get(juan):
            cand.append((*toc[juan], "toc"))
        seen, uniq = set(), []
        for c in cand:
            if c[:4] not in seen:
                seen.add(c[:4])
                uniq.append(c)
        alts.append(uniq)
        gc = []
        for (era, y, m, leap, src) in uniq:
            gi = K.ganzhi_index(h["gz"]) if (h and h["gz"]) else None
            if gi is not None:
                near = approx_shuo_jdn(ERA_BASE[era] + y - 1, month_num(m), leap or (era, y) in leap_seen)
                gc.append(K.jdn_of_ganzhi_near(gi, near))
        gcands.append(gc)
        if not uniq:
            raise RuntimeError(f"卷 {juan} 既無月頭亦無目錄記錄，無法定月")
        if uniq[0][3]:
            leap_seen.add(uniq[0][:2])

    fit_cache = {}

    def local_cost(k, s):
        """卷 k 在朔日 s 下：與月頭干支的出入、帶年月紀日卷首是否落在本月、各條日序是否落在合理範圍。"""
        if (k, s) in fit_cache:
            return fit_cache[(k, s)]
        gc = gcands[k]
        c = 0.0 if s in gc else 1 + min((abs(s - g) for g in gc), default=60) / 1000
        h = st[k]["header"]
        if h and len(h["gz_raw"]) == 1 and K.ganzhi_of_jdn(s)[1] != h["gz_raw"]:
            c += 1  # 月頭干支缺一字時，已知的地支須相符
        if h and h.get("lead_gz"):
            d = K.jdn_of_ganzhi_near(K.ganzhi_index(h["lead_gz"]), s + 15) - s + 1
            if not 1 <= d <= 30:
                c += 2
        ds, bad = dated_items(st[k]), 0
        for x in ds:
            gi = K.ganzhi_index(x["gz"])
            if gi is None:
                continue
            if not 1 <= K.jdn_of_ganzhi_near(gi, s + 15) - s + 1 <= 60:
                bad += 1
        c += bad / len(ds) if ds else 0
        fit_cache[(k, s)] = c
        return c

    states = [dict() for _ in range(n)]
    s0 = gcands[0][0] if gcands[0] else approx_shuo_jdn(1505, 5)
    states[0][s0] = (local_cost(0, s0), None)
    for k in range(1, n):
        for sp, (cost, _) in states[k - 1].items():
            for s in (sp + 29, sp + 30):
                c = cost + local_cost(k, s)
                if s not in states[k] or c < states[k][s][0]:
                    states[k][s] = (c, sp)
    S = [None] * n
    cur = min(states[n - 1], key=lambda s: states[n - 1][s][0])
    for k in range(n - 1, -1, -1):
        S[k] = cur
        cur = states[k][cur][1]
        if cur is None:
            break

    for k, r in enumerate(st):
        info, h, s = r["info"], r["header"], S[k]
        juan = info["juan"]
        info["shuo_jdn"] = s
        info["shuo_julian"] = K.fmt_ymd(K.jdn_to_julian(s))
        info["shuo_gregorian"] = K.fmt_ymd(K.jdn_to_gregorian(s))
        if k:
            info["days_since_prev_shuo"] = s - S[k - 1]
        best, best_d = None, None
        for (era, y, m, leap, src) in alts[k]:
            d = abs(approx_shuo_jdn(ERA_BASE[era] + y - 1, month_num(m), leap) - s)
            if best_d is None or d < best_d:
                best, best_d = (era, y, m, leap, src), d
        era, y, m, leap, src = best
        info.update({"era": era, "era_year": y, "year_ce": ERA_BASE[era] + y - 1,
                     "month": month_num(m), "leap": leap, "header_text": h["text"] if h else None,
                     "header_ganzhi_raw": h["gz_raw"] if h else None,
                     "shuo_ganzhi": K.ganzhi_of_jdn(s)})
        if h is None:
            anomalies.append({"juan": juan, "type": "month_header_missing", "resolved": info["shuo_ganzhi"] + "朔"})
        elif h["shuo"] and s not in gcands[k]:
            anomalies.append({"juan": juan, "type": "shuo_ganzhi_conflict", "header": h["gz_raw"],
                              "derived": info["shuo_ganzhi"],
                              "note": "月頭干支與前後卷朔日鏈不符，已按鏈式約束糾正"})
        if len(alts[k]) > 1 and alts[k][0][:4] != alts[k][1][:4]:
            anomalies.append({"juan": juan, "type": "header_toc_conflict", "header": alts[k][0][:4],
                              "toc": alts[k][1][:4], "adopted": src})
        # 平局檢查：另一個 29/30 選項若代價相同且與鄰卷相容，則朔日可能差一天
        if k:
            for alt in (S[k - 1] + 29, S[k - 1] + 30):
                if alt == s or (k + 1 < n and S[k + 1] - alt not in (29, 30)):
                    continue
                if local_cost(k, alt) <= local_cost(k, s) + 1e-9:
                    anomalies.append({"juan": juan, "type": "shuo_ambiguous_day",
                                      "alternatives": [K.ganzhi_of_jdn(v) for v in (s, alt)],
                                      "note": "朔日在兩個相鄰選項間無法由文本判定，已取其一"})
    return S


def lnds_keep(vals: list):
    """最長不下降子序列：返回各位置是否入選（None 視為不入選）。等長時偏好靠前者。"""
    n = len(vals)
    idx = [i for i in range(n) if vals[i] is not None]
    m = len(idx)
    if not m:
        return [False] * n
    dp, pv = [1] * m, [-1] * m
    for b in range(m):
        for a in range(b):
            if vals[idx[a]] <= vals[idx[b]] and dp[a] + 1 > dp[b]:
                dp[b], pv[b] = dp[a] + 1, a
    keep, b = [False] * n, max(range(m), key=lambda i: (dp[i], -i))
    while b != -1:
        keep[idx[b]] = True
        b = pv[b]
    return keep


def resolve_days(items: list, S: int, S_next, anomalies: list, juan: int, S_prev=None):
    """第三階段：逐條日序。日序超出 30 者歸入下月；識別離群日期頭；可唯一復原者給出推定值。"""
    L = (S_next - S) if S_next else None
    shuo_gi = (S - K.ANCHOR_JDN) % 60

    def locate(gidx):
        """干支序號 → (月偏移 0/+1/−1, 日序 或 None, 儒略日)。日序 =（干支 − 朔干支）mod 60 + 1。"""
        d = (gidx - shuo_gi) % 60 + 1
        j = S + d - 1
        if d <= 30:
            return 0, d, j
        if L in (29, 30) and 1 <= d - L <= 30:
            return 1, d - L, j
        if S_prev is not None and 1 <= j - S_prev + 1 <= 30:
            return -1, j - S_prev + 1, j
        return -1, None, j

    dated = []
    for x in items:
        if x["kind"] in ("first", "head") and not x.get("day_from_gz"):
            x["m_off"], x["day"], x["jdn"] = 0, 1, S
            continue
        if x.get("gz") and (x["kind"] == "circ" or x.get("day_from_gz")):
            gi = K.ganzhi_index(x["gz"])
            if gi is None:
                x["m_off"], x["day"], x["jdn"] = 0, None, None
            else:
                x["m_off"], x["day"], x["jdn"] = locate(gi)
            dated.append(x)
    key = lambda x: (None if x["day"] is None else x["m_off"] * 100 + x["day"])  # noqa: E731
    keep = lnds_keep([key(x) for x in dated])
    for x, k in zip(dated, keep):
        x["keep"] = k
    for i, x in enumerate(dated):
        if x["keep"]:
            if x["m_off"] == 1:
                anomalies.append({"juan": juan, "type": "next_month_entry", "raw": x["gz_raw"],
                                  "day": x["day"], "note": "此條日序超出本月，屬下月"})
            continue
        prev = next((y for y in reversed(dated[:i]) if y.get("keep")), None)
        nxt = next((y for y in dated[i + 1:] if y.get("keep")), None)
        lo = key(prev) if prev else 0
        hi = key(nxt) if nxt else 10 ** 6
        stem, br = x["gz"][0], x["gz"][1]
        cands = []
        for gidx in range(60):
            if K.STEMS[gidx % 10] != stem and K.BRANCHES[gidx % 12] != br:
                continue
            mo, d, j = locate(gidx)
            if mo == 0 and d is not None and lo < d < hi:
                cands.append((gidx, mo, d, j))
        if len(cands) == 1:
            gidx, mo, d, j = cands[0]
            x["m_off"], x["day"], x["jdn"], x["inferred"] = mo, d, j, K.ganzhi_of_jdn(j)
            anomalies.append({"juan": juan, "type": "ganzhi_inferred", "raw": x["gz_raw"],
                              "inferred": x["inferred"], "day": d,
                              "note": "日期頭與前後條日序不合，以同干或同支唯一可解者推定"})
        elif x["day"] is None:
            anomalies.append({"juan": juan, "type": "ganzhi_invalid", "raw": x["gz_raw"],
                              "candidates": [K.ganzhi_of_jdn(c[3]) for c in cands]})
        else:
            anomalies.append({"juan": juan, "type": "day_order_anomaly", "raw": x["gz_raw"], "day": x["day"],
                              "note": "原文此條日序早於前條，照錄原文"})


def main():
    cat = json.loads((C.RAW / "catalog_wz.json").read_text(encoding="utf-8"))["chapters"]
    toc = parse_toc(json.loads((C.PAGES / "004.json").read_text(encoding="utf-8")))
    rows = [r for r in cat if r["juan"]]
    st = [structure(json.loads((C.PAGES / f"{r['seq']:03d}.json").read_text(encoding="utf-8"))) for r in rows]
    anomalies = []
    for r in st:
        anomalies.extend({"juan": r["info"]["juan"], **f} for f in r["flags"])

    # ── 跨卷重複：卷尾帶下一卷開頭、卷首帶上一卷結尾 ───────────────
    for k in range(len(st)):
        a = st[k]
        b = st[k + 1] if k + 1 < len(st) else None
        if b:
            ta = [x for x in a["items"] if x["kind"] in ("circ", "extra")]
            tb = [x for x in b["items"] if x["kind"] in ("first", "circ")]
            for j in range(min(6, len(ta), len(tb)), 0, -1):
                if [x["text"] for x in ta[-j:]] == [y["text"] for y in tb[:j]]:
                    for x in ta[-j:]:
                        x["dup"] = "dup_of_next"
                    break
            pre = next((x for x in b["items"] if x["kind"] == "preamble"), None)
            if pre and any(x["text"].rstrip().endswith(pre["text"].rstrip()) for x in ta):
                pre["dup"] = "dup_of_prev"
        if any(x["kind"] == "extra" for x in a["items"]):
            seen = False
            for x in a["items"]:
                seen = seen or x["kind"] == "extra"
                if seen:
                    x["dup"] = "dup_of_next"

    S = resolve_month_anchors(st, toc, anomalies)

    # ── 末卷：下月朔日取自文內「四月壬午朔」────
    last = st[-1]
    S_last_next = None
    for x in last["items"][1:]:
        for m in INLINE_RE.finditer(x["text"]):
            cand = K.jdn_of_ganzhi_near(K.ganzhi_index(m.group("gz")), S[-1] + 29.5)
            if cand - S[-1] in (29, 30):
                S_last_next = cand
    if S_last_next:
        anomalies.append({"juan": last["info"]["juan"], "type": "inline_month_header_used",
                          "next_shuo": K.ganzhi_of_jdn(S_last_next),
                          "note": "末卷末尾含下月記事，下月朔日取自文內月頭"})

    # ── 定日期、輸出 ───────────────────────────────────────────
    kinds, n_entries, n_chars = {}, 0, 0
    with (C.DATA / "entries.jsonl").open("w", encoding="utf-8") as fo:
        for k, r in enumerate(st):
            juan, info, items = r["info"]["juan"], r["info"], r["items"]
            s_prev = S[k - 1] if k else None
            s_next = S[k + 1] if k + 1 < len(st) else S_last_next
            resolve_days(items, S[k], s_next, anomalies, juan, S_prev=s_prev)
            nxt = st[k + 1]["info"] if k + 1 < len(st) else None
            cur = (0, 1, info["shuo_ganzhi"], S[k])
            for seq, x in enumerate(items, start=1):
                kind = x["kind"]
                head_word, precision = x.get("head_word"), "day"
                m_off, day, gz, jdn = cur
                eflags = []
                if x.get("dup"):
                    precision, day, jdn = "unknown", None, None
                elif x.get("gz") and (kind == "circ" or x.get("day_from_gz")):
                    if x.get("fixed"):
                        eflags.append({"type": "ganzhi_ocr_fix", "raw": x["gz_raw"], "fixed": x["gz"]})
                    if x.get("inferred"):
                        eflags.append({"type": "ganzhi_inferred", "raw": x["gz_raw"], "inferred": x["inferred"]})
                    elif not x.get("keep"):
                        eflags.append({"type": "ganzhi_invalid" if x["day"] is None else "day_order_anomaly",
                                       "raw": x["gz_raw"]})
                    if x["day"] is not None:
                        cur = (x["m_off"], x["day"], K.ganzhi_of_jdn(x["jdn"]), x["jdn"])
                        m_off, day, gz, jdn = cur
                        if x["m_off"] == 1:
                            eflags.append({"type": "next_month_entry", "raw": x["gz_raw"]})
                    if head_word:
                        precision = "month" if head_word in ("是月", "本月") else \
                            "year" if head_word in ("是歲", "是年") else "day"
                    kind = "dated"
                elif kind in ("first", "head"):
                    cur = (0, 1, info["shuo_ganzhi"], S[k])
                    if kind == "head":
                        precision, day, jdn = "none", None, None
                    kind = "dated" if kind == "first" else "head"
                elif kind == "circ":  # 沿用前條日期
                    kind = "undated"
                if precision in ("month", "year", "unknown"):
                    jdn = None
                era, ey, yce, mon, lp = info["era"], info["era_year"], info["year_ce"], info["month"], info["leap"]
                if m_off == 1 and nxt:
                    era, ey, yce, mon, lp = nxt["era"], nxt["era_year"], nxt["year_ce"], nxt["month"], nxt["leap"]
                out_kind = x.get("dup") or kind
                rec = {
                    "entry_id": f"WZ{juan:03d}-{seq:03d}", "juan": juan, "seq": seq, "kind": out_kind,
                    "pages": pages_of(r["marks"], x["off"], x["off"] + len(x["raw"])),
                    "date": {"era": era, "era_year": ey, "year_ce": yce, "month": mon, "leap": lp,
                             "ganzhi": gz, "day": day, "jdn": jdn,
                             "julian": K.fmt_ymd(K.jdn_to_julian(jdn)) if jdn else None,
                             "gregorian": K.fmt_ymd(K.jdn_to_gregorian(jdn)) if jdn else None,
                             "precision": precision},
                    "head": x["head"], "head_word": head_word, "raw": x["raw"], "text": x["text"],
                    "off": x["off"], "n_sents": len(K.split_sents(x["text"])), "flags": eflags,
                }
                fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
                kinds[out_kind] = kinds.get(out_kind, 0) + 1
                n_entries += 1
                n_chars += len(x["raw"])
                anomalies.extend({"juan": juan, "entry_id": rec["entry_id"], **f} for f in eflags)
                if x.get("dup"):
                    anomalies.append({"juan": juan, "entry_id": rec["entry_id"], "type": x["dup"],
                                      "raw": x["raw"][:24]})

    (C.DATA / "meta").mkdir(exist_ok=True)
    (C.DATA / "meta" / "months.json").write_text(json.dumps([r["info"] for r in st], ensure_ascii=False, indent=1),
                                                  encoding="utf-8")
    (C.REPORTS / "parse_anomalies.json").write_text(json.dumps(anomalies, ensure_ascii=False, indent=1),
                                                     encoding="utf-8")

    # ── 彙總 ─────────────────────────────────────────────────
    print(f"卷數 {len(st)}；條數 {n_entries:,}；條字符總數 {n_chars:,}")
    print("條類型：", kinds)
    cov_ok = sum(1 for r in st if not any(f["type"] == "char_coverage_fail" for f in r["flags"]))
    print(f"條級字符覆蓋 100% 的卷：{cov_ok}/{len(st)}")
    chain = [r["info"].get("days_since_prev_shuo") for r in st[1:]]
    print(f"朔日鏈：29 日 {chain.count(29)} 個、30 日 {chain.count(30)} 個、其他 {len(chain) - chain.count(29) - chain.count(30)} 個")
    print("卷首月頭：", st[0]["info"]["header_text"], "朔日", st[0]["info"]["shuo_julian"], "（儒略曆）")
    print("卷末月頭：", st[-1]["info"]["header_text"], "朔日", st[-1]["info"]["shuo_julian"], "（儒略曆）")
    by_type = {}
    for a in anomalies:
        by_type[a["type"]] = by_type.get(a["type"], 0) + 1
    print("標記統計：", by_type)
    shown = 0
    for a in anomalies:
        if a["type"] in ("tail_title_absent", "dup_of_next", "dup_of_prev", "ganzhi_inferred", "next_month_entry"):
            continue
        print("  ", json.dumps(a, ensure_ascii=False)[:230])
        shown += 1
        if shown >= 60:
            break
    print("目錄頁解析到的卷數：", len(toc))


if __name__ == "__main__":
    main()
