# -*- coding: utf-8 -*-
"""s6 地點回查再打磨：最長匹配、衙署排除、衛所官銜、機構名、片語前綴切分、泛指片語。"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent

lex_fp = ROOT / "pipeline" / "gazetteer" / "lex_ambiguous.json"
lex = json.loads(lex_fp.read_text(encoding="utf-8"))
if "撫順" not in lex:
    lex.append("撫順")
lex_fp.write_text(json.dumps(lex, ensure_ascii=False, indent=1), encoding="utf-8")

fp = ROOT / "pipeline" / "s6_check_coverage.py"
s = fp.read_text(encoding="utf-8")


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:60], s.count(old))
    s = s.replace(old, new)


rep('    known = sorted((n for n in gaz if len(n) >= 2), key=len, reverse=True)',
    '    NONPLACE_TYPES = {"衙署學校"}     # 衙門機構（刑部、錦衣衛、國子監）是機構不是地點，不參與地名回查\n'
    '    known = sorted((n for n in gaz if len(n) >= 2 and not all(g.get("type") in NONPLACE_TYPES for g in gaz[n])), key=len, reverse=True)')

rep('''    def tok_known(tok):        # 帶後綴的片語是否已在地名表（「陝西慶陽府」→「慶陽府」）
        if M.lookup_place(tok, gaz)[1]:
            return True
        return any(tok.startswith(rn) and len(tok) - len(rn) >= 3 and M.lookup_place(tok[len(rn):], gaz)[1]
                   for rn in region_names if len(rn) >= 2)
''', '''    def tok_known(tok):        # 帶後綴的片語是否指向地名表裡已有的地名（「陝西慶陽府」「近宣府」「鳳陽等衛」）
        if M.lookup_place(tok, gaz)[1]:
            return True
        for k in range(1, min(5, len(tok) - 1)):
            if M.lookup_place(tok[k:], gaz)[1]:
                return True
        head = re.sub(r"[二三四]?等", "", tok)
        return head != tok and bool(M.lookup_place(head, gaz)[1])

    GENERIC_CORE = ("後", "內", "外", "邊", "各", "二", "三", "四", "此", "他", "職", "命", "援", "責", "與", "占", "所", "襲", "都督", "守")
    GENERIC_TAIL = ("原衛", "本衛", "本州", "本府", "本縣", "原本")

    def generic_tok(tok):       # 「於後府」「發邊衛」「磁二州」「惟此四縣」：泛指／截斷片語
        core = re.sub(r"(?:行都司|宣慰司|長官司|都司|府|州|縣|衛|關|堡|鎮|橋|閘|驛|渡)$", "", tok)
        return any(w in core for w in GENERIC_CORE) or core.endswith(GENERIC_TAIL)
''')

rep('參政|參議|副使|僉事|廵撫|巡撫|廵按|巡按|御史|監察|"',
    '[參叅]政|[參叅]議|副使|僉事|廵撫|巡撫|廵按|巡按|御史|監察|"')
rep('大學士|學士|給事中|"',
    '大學士|學士|給事中|寺|"\n'
    '                          r"[\\u4e00-\\u9fff]{0,3}衛(?:指揮|同知|僉事|鎮撫|千戶|百戶|實授|署|試|軍|餘|學)|"\n'
    '                          r"(?:中|左|右|前|後)所(?:實授|署|試|正|副)?(?:百戶|千戶)|"')
rep('備倭|參將|游擊|遊擊|統|率|領)$")', '備倭|參將|游擊|遊擊|統|率|領|副使|[參叅]政|[參叅]議|僉事)$")')
rep('        return bool(AFTER_RE.match(text[pos:pos + 7]))', '        return bool(AFTER_RE.match(text[pos:pos + 8]))')
rep('    pers_all = {p["name"] for p in persons if len(p["name"]) >= 2}',
    '    pers_all = {p["name"] for p in persons if len(p["name"]) >= 2}\n    lnames_all = {q["name"] for q in places}')

a = s.index('            pcats = {"candidate": [], "region": [], "title": [], "alias": [], "lex": [], "always": []}')
b = s.index('            if any(pcats.values()):')
s = s[:a] + '''            hits = []
            for nm in known:
                if nm in text and nm not in keys:
                    hits += [(m.start(), m.end(), nm) for m in re.finditer(re.escape(nm), text)]
            # 只留最長匹配（「陜西寧夏」不另算「西寧」；「泗城州」不另算「泗城」）
            spans = {(h[0], h[1]) for h in hits}
            by_nm = defaultdict(list)
            for h in hits:
                if not any(s2 <= h[0] and e2 >= h[1] and (s2, e2) != (h[0], h[1]) for s2, e2 in spans):
                    by_nm[h[2]].append(h[0])
            pcats = {"candidate": [], "region": [], "title": [], "alias": [], "lex": [], "always": []}
            for nm, occ in by_nm.items():
                if any(nm != qn and (nm in qn or qn in nm) for qn in keys):
                    pcats["alias"].append(nm)
                elif nm in REGION_ALWAYS:
                    pcats["always"].append(nm)       # 京師等常駐地：尋常朝政按規則不記
                elif nm in insts[x["entry_id"]]:
                    pcats["title"].append(nm)         # 事件已記為機構（錦衣衛、國子監）
                elif all(is_title_mention(text, p, len(nm)) for p in occ):
                    pcats["region" if is_region(nm) else "title"].append(nm)   # 見於官銜（山東布政司參政、南京禮部侍郎）；「調鎮守薊州」則列為候選
                elif nm in LEX and not any(anchored(text, p, len(nm)) for p in occ):
                    pcats["lex"].append(nm)          # 「昏懦無為」「思見太平」：撞字而非地名
                else:
                    pcats["candidate"].append(nm)
''' + s[b:]

rep('                if not tok or tok in insts[x["entry_id"]] or tok_known(tok):\n                    continue',
    '                if not tok or tok in insts[x["entry_id"]] or tok in lnames_all or tok_known(tok) or generic_tok(tok):\n                    continue')
fp.write_text(s, encoding="utf-8")
print("patched")
