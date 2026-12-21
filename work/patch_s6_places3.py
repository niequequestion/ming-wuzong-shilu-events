# -*- coding: utf-8 -*-
"""s6 地點回查第三次打磨：帶後綴片語的切分（動詞前綴、并橋、知府、王府、諸府），地名表補京師橋樑宮門。"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
fp = ROOT / "pipeline" / "s6_check_coverage.py"
s = fp.read_text(encoding="utf-8")


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:60], s.count(old))
    s = s.replace(old, new)


rep('''    def tok_known(tok):        # 帶後綴的片語是否指向地名表裡已有的地名（「陝西慶陽府」「近宣府」「鳳陽等衛」）
        if M.lookup_place(tok, gaz)[1]:
            return True
        for k in range(1, min(5, len(tok) - 1)):
            if M.lookup_place(tok[k:], gaz)[1]:
                return True
        head = re.sub(r"[二三四]?等", "", tok)
        return head != tok and bool(M.lookup_place(head, gaz)[1])
''', '''    def tok_known(tok):        # 帶後綴的片語是否指向地名表裡已有的地名（「陝西慶陽府」「近宣府」「鳳陽等衛」「濟寧閘」「平樂知府」）
        cands = [tok] + [tok[k:] for k in range(1, min(5, len(tok) - 1))]
        for strip_re in (r"[二三四五六七八九十]?等", r"(?:府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡|所|并橋|并閘)$",
                         r"(?:知府|知州|知縣|府尹|府丞|州同|州判|王府)$", r"(?:知府|知州|知縣|府尹|府丞|州同|州判|王府)(?:府|州|縣)?$"):
            head = re.sub(strip_re, "", tok)
            if head != tok and head not in cands:
                cands.append(head)
        return any(M.lookup_place(c, gaz)[1] for c in cands)
''')
rep('''    GENERIC_TAIL = ("原衛", "本衛", "本州", "本府", "本縣", "原本")
''', '''    GENERIC_TAIL = ("原衛", "本衛", "本州", "本府", "本縣", "原本")
    GENERIC_RE = re.compile(r"[二三四五六七八九十]+(?:府|州|縣|衛|鎮|關)$")
    VERB_CHARS = set("".join(VERBS)) | set("而并以乃遂即於")
''')
rep('''        core = re.sub(r"(?:行都司|宣慰司|長官司|都司|府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡)$", "", tok)
        return any(w in core for w in GENERIC_CORE) or core.endswith(GENERIC_TAIL)
''', '''        core = re.sub(r"(?:行都司|宣慰司|長官司|都司|府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡)$", "", tok)
        return (any(w in core for w in GENERIC_CORE) or tok.endswith(GENERIC_TAIL) or bool(GENERIC_RE.search(tok))
                or (len(core) >= 2 and all(ch in VERB_CHARS for ch in core)))
''')
rep('''    GENERIC_CORE = ("後", "內", "外", "邊", "各", "二", "三", "四", "此", "他", "職", "命", "援", "責", "與", "占", "所", "襲", "都督", "守")''',
    '''    GENERIC_CORE = ("後", "內", "外", "邊", "各", "此", "他", "職", "命", "援", "責", "與", "占", "所", "襲", "都督", "守", "營", "不", "逼",
                    "今", "調", "又", "改", "為", "諸", "乞", "而", "曰", "弟", "官", "有")''')
# unknown_place_token：VERBS 增補、長片語只取末四字再剝動詞、「并橋／并閘」剝連接詞
rep('''    VERBS = ("裁革", "罷革", "裁", "革", "陞", "升", "降", "改", "調", "設", "屬", "往", "赴", "入", "復", "移", "併", "撥", "分", "罷",''',
    '''    VERBS = ("裁革", "罷革", "祭告", "裁", "革", "陞", "升", "降", "改", "調", "設", "屬", "往", "赴", "入", "復", "移", "併", "撥", "分", "罷",
             "告", "祭", "新", "重",''')
rep('''        core = text[i:mm.end() - len(sfx)]
        if len(core) > 4:
            return None
''', '''        tok = text[i:mm.end()]
        if tok.endswith(("并橋", "并閘", "并渡")):       # 「德勝門并橋」→「德勝門」
            tok = tok[:-2]
            sfx = tok[-1]
            mm_end = i + len(tok)
        else:
            mm_end = mm.end()
        core = text[i:mm_end - len(sfx)]
        if len(core) > 4:            # 長片語（「遣太常寺官祭告玉河橋」）只看末四字，再剝動詞
            core = core[-4:]
''')
rep('''        return core + sfx if len(core) >= 2 else None

    for j in done:''', '''        return core + sfx if len(core) >= 2 else None

    for j in done:''')
# VERB_CHARS 須在 VERBS 之後定義：把定義移到 generic_tok 之前（VERBS 定義處之後）
assert s.index("    def unknown_place_token(text, mm):") > s.index("    GENERIC_RE = re.compile")
fp.write_text(s, encoding="utf-8")
print("patched s6")

# 地名表：京師橋樑宮門（發引儀注所經）
patch = ROOT / "pipeline" / "gazetteer" / "rows_c.py"
t = patch.read_text(encoding="utf-8")
old = '("焦山兒墩", ["焦山墩"], "墩", "山西", "大同府", "山西大同市境（長城烽墩，確址無考）", 113.30, 40.08, "region", "low"),\n]'
assert t.count(old) == 1
new = old[:-2] + '''("焦山兒墩", ["焦山墩"], "墩", "山西", "大同府", "山西大同市境（長城烽墩，確址無考）", 113.30, 40.08, "region", "low"),
# 京師發引路線所經宮門、橋樑
("端門", [], "門", "北直隸", "順天府", "北京故宮午門北（端門）", 116.3912, 39.9113, "exact", "high"),
("隆宗門", [], "門", "北直隸", "順天府", "北京故宮乾清門前廣場西側", 116.3899, 39.9185, "exact", "medium"),
("御橋", ["外金水橋"], "橋", "北直隸", "順天府", "北京天安門前外金水橋", 116.3912, 39.9086, "approx", "medium"),
("玉河橋", [], "橋", "北直隸", "順天府", "北京皇城東南玉河（御河）上（約）", 116.398, 39.918, "approx", "low"),
("清河橋", [], "橋", "北直隸", "順天府", "北京海淀區清河鎮清河上", 116.335, 40.035, "approx", "medium"),
("安濟橋", [], "橋", "北直隸", "順天府", "北京昌平區沙河（南沙河）上（約）", 116.285, 40.105, "approx", "low"),
("朝宗橋", [], "橋", "北直隸", "順天府", "北京昌平區沙河鎮北溫榆河上", 116.276, 40.142, "exact", "high"),
]'''
patch.write_text(t.replace(old, new), encoding="utf-8")
print("patched rows_c")
