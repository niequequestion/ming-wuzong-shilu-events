# -*- coding: utf-8 -*-
"""公共工具：中文數字、干支、儒略日換算、分句。全部為純函數，便於程序化校驗。"""
import re

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"

# 影抄本常見的形近訛字（僅用於日期頭的干支辨識，原文一字不改）
STEM_FIX = {"戍": "戊", "戌": "戊", "已": "己", "巳": "己"}
BRANCH_FIX = {"已": "巳", "己": "巳", "戍": "戌", "戊": "戌"}

# 錨點：1949-10-01（格里曆）儒略日 2433191，干支為甲子。干支紀日自古代連續至今，故可由儒略日直接推干支。
ANCHOR_JDN = 2433191
ANCHOR_GANZHI = 0  # 甲子

CN_DIGIT = {"零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
            "〇": 0, "兩": 2, "两": 2}
CN_UNIT = {"十": 10, "百": 100}


def cn_to_int(s: str) -> int:
    """中文數字轉整數（支援到 999，如 一百九十七）。"""
    total, num = 0, 0
    for ch in s:
        if ch in CN_DIGIT:
            num = CN_DIGIT[ch]
        elif ch in CN_UNIT:
            total += (num if num else 1) * CN_UNIT[ch]
            num = 0
        else:
            raise ValueError(f"無法解析數字：{s!r}")
    return total + num


def int_to_cn(n: int) -> str:
    """整數轉中文數字（一百九十七、一百一十、十五、十）。"""
    d = "一二三四五六七八九"
    if n < 10:
        return d[n - 1]
    out = ""
    hundreds, rem = divmod(n, 100)
    tens, ones = divmod(rem, 10)
    if hundreds:
        out += d[hundreds - 1] + "百"
    if tens == 1:
        out += ("一" if hundreds else "") + "十"
    elif tens:
        out += d[tens - 1] + "十"
    if ones:
        out += d[ones - 1]
    return out


def ganzhi_index(gz: str):
    """返回干支序號 0..59（甲子=0）；干支組合不合法（如「甲丑」）返回 None。"""
    if len(gz) != 2 or gz[0] not in STEMS or gz[1] not in BRANCHES:
        return None
    for x in range(60):
        if STEMS[x % 10] == gz[0] and BRANCHES[x % 12] == gz[1]:
            return x
    return None


def normalize_ganzhi(raw: str):
    """辨識日期頭兩字是否為干支，容忍形近訛字。返回 (規範干支 或 None, 是否作了訛字修正)。"""
    if len(raw) != 2:
        return None, False
    s0, b0 = raw[0], raw[1]
    s = STEM_FIX.get(s0, s0) if s0 not in STEMS else s0
    b = BRANCH_FIX.get(b0, b0) if b0 not in BRANCHES else b0
    if s0 in STEMS and b0 in BRANCHES:
        return (raw if ganzhi_index(raw) is not None else None), False
    if s not in STEMS or b not in BRANCHES or ganzhi_index(s + b) is None:
        return None, False
    return s + b, True


def jdn_from_calendar(y: int, m: int, d: int, gregorian: bool = True) -> int:
    a = (14 - m) // 12
    yy = y + 4800 - a
    mm = m + 12 * a - 3
    if gregorian:
        return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - 32083


def jdn_to_julian(jdn: int):
    """儒略日 → 儒略曆 (年, 月, 日)。1582-10-04 以前史學界通用儒略曆。"""
    c = jdn + 32082
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10)
    year = d - 4800 + m // 10
    return year, month, day


def jdn_to_gregorian(jdn: int):
    """儒略日 → 外推格里曆 (年, 月, 日)。"""
    a = jdn + 32044
    b = (4 * a + 3) // 146097
    c = a - (146097 * b) // 4
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10)
    year = 100 * b + d - 4800 + m // 10
    return year, month, day


def jdn_of_ganzhi_near(index: int, near_jdn: int) -> int:
    """在 near_jdn 附近，找出干支序號等於 index 的儒略日。"""
    k = round((near_jdn - ANCHOR_JDN - index) / 60)
    return ANCHOR_JDN + index + 60 * k


def ganzhi_of_jdn(jdn: int) -> str:
    x = (jdn - ANCHOR_JDN) % 60
    return STEMS[x % 10] + BRANCHES[x % 12]


def fmt_ymd(t) -> str:
    return f"{t[0]:04d}-{t[1]:02d}-{t[2]:02d}"


_SENT_RE = re.compile(r"[^。！？]*[。！？]|[^。！？]+$", re.S)


def split_sents(text: str):
    """按句末標點（。！？）切句，返回 [(起, 止)] 字符區間（左閉右開），覆蓋全部字符。"""
    out = []
    for m in _SENT_RE.finditer(text):
        if m.end() > m.start():
            out.append((m.start(), m.end()))
    return out


def _self_test():
    assert jdn_from_calendar(1949, 10, 1) == 2433191
    assert jdn_to_gregorian(2433191) == (1949, 10, 1)
    assert jdn_to_julian(2433191) == (1949, 9, 18)
    assert jdn_from_calendar(1949, 9, 18, False) == 2433191
    assert jdn_from_calendar(2000, 1, 1) == 2451545
    assert ganzhi_of_jdn(2433191) == "甲子"
    assert ganzhi_of_jdn(2451545) == "戊午"
    assert ganzhi_index("乙酉") == 21 and ganzhi_index("壬寅") == 38 and ganzhi_index("甲丑") is None
    assert cn_to_int("一百九十七") == 197 and cn_to_int("九") == 9 and int_to_cn(197) == "一百九十七"
    assert int_to_cn(10) == "十" and int_to_cn(110) == "一百一十" and int_to_cn(15) == "十五"
    assert normalize_ganzhi("戍申") == ("戊申", True) and normalize_ganzhi("己巳") == ("己巳", False)
    assert split_sents("甲。乙！丙") == [(0, 2), (2, 4), (4, 5)]
    assert split_sents("") == []


_self_test()
