# -*- coding: utf-8 -*-
"""s6 回查降噪：未登記人名須姓氏起頭且非地名；未登記地名片語的前綴／等字／泛稱尾處理。"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
fp = Path(__file__).resolve().parent.parent / "pipeline" / "s6_check_coverage.py"
s = fp.read_text(encoding="utf-8")


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:60], s.count(old))
    s = s.replace(old, new)


# A. 未登記人名：姓氏起頭才像人名
rep('''    for j in done:
        for x in by_j[j]:
            if x["kind"] not in ("dated", "undated", "preamble"):
                continue
            text = x["text"]
            linked = set()
            for e in ev_by_entry[x["entry_id"]]:
                linked.update(e["main"])''', '''    gaz = M.load_gazetteer()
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
                linked.update(e["main"])''')
rep('''                if len(cand) < 2:
                    continue
                if any(cand in nm or nm in cand for nm in names_by_len):
                    continue''', '''                if len(cand) < 2:
                    continue
                if not (cand[0] in SURNAMES or any(ch in NONHAN for ch in cand[:3])):
                    continue               # 非姓氏起頭：「巡撫宣府」「侍郎兼翰林」「內官祭恭讓」皆非人名
                if cand in gaz or any(cand[:k] in gaz for k in (2, 3, 4)):
                    continue               # 與地名同形（「巡撫甘肅」）
                if any(cand in nm or nm in cand for nm in names_by_len):
                    continue''')
# 地名回查段落裡重複載入地名表：改為沿用
rep('''    gaz = M.load_gazetteer()
    NONPLACE_TYPES = {"衙署學校"}''', '''    NONPLACE_TYPES = {"衙署學校"}''')

# B. 未登記地名片語
rep('''        cands = [tok] + [tok[k:] for k in range(1, min(5, len(tok) - 1))]
        for strip_re in (r"[二三四五六七八九十]?等", r"(?:府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡|所|并橋|并閘)$",
                         r"(?:知府|知州|知縣|府尹|府丞|州同|州判|王府)$", r"(?:知府|知州|知縣|府尹|府丞|州同|州判|王府)(?:府|州|縣)?$",
                         r"(?:水|馬|遞運)驛$"):
            head = re.sub(strip_re, "", tok)
            if head != tok and head not in cands:
                cands.append(head)
        return any(M.lookup_place(c, gaz)[1] for c in cands)''', '''        cands = [tok] + [tok[k:] for k in range(1, min(5, len(tok) - 1))] + [tok[:k] for k in (5, 4, 3, 2) if len(tok) > k]
        for strip_re in (r"[一二三四五六七八九十]?等", r"(?:府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡|所|并橋|并閘)$",
                         r"(?:知府|知州|知縣|府尹|府丞|州同|州判|王府)$", r"(?:知府|知州|知縣|府尹|府丞|州同|州判|王府)(?:府|州|縣)?$",
                         r"(?:水|馬|遞運)驛$"):
            for c in list(cands):
                head = re.sub(strip_re, "", c)
                if head != c and len(head) >= 2 and head not in cands:
                    cands.append(head)
        return any(M.lookup_place(c, gaz)[1] for c in cands)''')
rep('''    GENERIC_RE = re.compile(r"[二三四五六七八九十]+(?:府|州|縣|衛|鎮|關|閘|橋)$")''',
    '''    GENERIC_RE = re.compile(r"[一二三四五六七八九十]+(?:府|州|縣|衛|鎮|關|閘|橋|王府)$")
    GENERIC_TAIL2 = ("地方", "沿海", "附近", "掌府", "事府", "樞府", "督府", "入關", "入衛", "宿衛", "別衛", "妃衛", "近衛", "京衛", "赴府", "原府",
                     "空府", "坐府", "集府", "事關", "論鎮", "文鎮", "心鎮", "越關", "修關", "呈鎮", "至州", "謁州", "令縣", "由縣", "索州", "攬州",
                     "派關", "處關", "庫關", "行都司", "宮府")''')
rep('''                or (len(core) >= 2 and all(ch in VERB_CHARS for ch in core)))''',
    '''                or core.endswith(GENERIC_TAIL2) or ("等" in core and core.index("等") <= 1)
                or (len(core) >= 2 and all(ch in VERB_CHARS for ch in core)))''')
fp.write_text(s, encoding="utf-8")
print("patched")
