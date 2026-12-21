# -*- coding: utf-8 -*-
"""hand_fix_4.py —— 主控覆核「同名併人覆核」的拆分結果後的裁定（可重複執行，結果相同）：
  1) person_overrides.json：conflate_redirect（併回確屬一人的組）、conflate_move（覆核員漏列的事件挪組）、
     conflate_extra（補列沒有覆核到的組）、rename（爵稱人物併入其人）、set_note（原號備註去掉同名別人的履歷）；
  2) 補標文件：儲巏→梁儲、徐俌、鄭康王祐枔、朱彬／朱泰頭銜。
python -I work/hand_fix_4.py    （之後依次跑 apply_conflate → s4b 46 182 24 193 164 → s5 → s6）"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
OV = ROOT / "data" / "review" / "person_overrides.json"
ov = json.loads(OV.read_text(encoding="utf-8"))

REDIRECTS = [
    {"name": "劉麟", "tag": "紹興知府", "to": "劉麟", "to_class": "文官",
     "note": "主控覆核：《明史》卷一九四本傳，劉麟正德初由刑部郎中出為紹興府知府，劉瑾摭前錄囚細故罷為民，瑾誅起補西安，歷陝西左參政（督糧儲）、雲南按察使；卷三九兩條「刑部員外郎劉麟」皆追敘其審錄時官銜，三組實為一人，併回"},
    {"name": "劉麟", "tag": "知府", "to": "劉麟", "to_class": "文官", "note": "主控覆核：同上（《明史》卷一九四劉麟傳），瑾敗起補西安，歷陝西左參政、雲南按察使，併回"},
    {"name": "杭雄", "tag": "八年三月陞署都督僉事", "to": "杭雄", "to_class": "武官",
     "note": "主控覆核：《明史》卷一七四本傳「正德七年進署都指揮僉事，剿賊四川，尋守備西寧，用楊一清薦擢延綏游擊將軍」，正與兩組事件一一相應；卷九八「署都督僉事」係實錄誤文（當作署都指揮僉事），併回"},
    {"name": "孫文", "tag": "遼東總兵", "to": "孫文", "to_class": "武官",
     "note": "主控覆核：卷一五九「總兵孫文」與卷一四六、一五五、一六六屢見之分守遼陽副總兵孫文同在遼東、同以清河等堡失事奪俸，十二年十一月、十三年九月均任副總兵，中間不容別有一總兵孫文；實錄「總兵」係泛稱或誤文，併回"},
    {"name": "張鳳", "tag": "雲南知府", "to": "張鳳", "to_class": "文官",
     "note": "主控覆核：卷四弘治十八年八月「雲南知府張鳳」奉命往掌思恩府事，十二月雲南撫定孟密木邦賞單仍稱知府，所賞乃其離滇前所辦撫諭，即宜春張鳳，併回"},
    {"name": "朱璣", "tag": "紀功左參政", "to": "朱璣", "to_class": "文官", "to_tag": "貴州按察副使",
     "note": "主控覆核：卷九九「紀功左參政朱璣」即貴州左參政（正德五至六年）陞按察使之朱璣，紀功在其官左參政時，八年四月論賞從舊銜，同月乞致仕並不相悖；給事中朱璣時在京任工科左給事中，不任川湖貴州紀功，併回"},
    {"name": "盧宅仁", "tag": "紀功右參政盧宅仁", "to": "盧宅仁", "to_class": "文官",
     "note": "主控覆核：川湖貴州軍功紀功官盧宅仁即歷廣西僉事、貴州右參議之盧宅仁（「參政」「參議」實錄稱謂小異），紀功在其官貴州時，八年四月論賞，併回"},
    {"name": "薛金", "tag": "正德九年考察不謹閒住", "to": "薛金", "to_class": "文官",
     "note": "主控覆核：正德六年十月由南京行人司左司副起為廣西按察司僉事之薛金，九年正月考察冠帶閒住，十二月梧州剿賊賞單仍繫前功稱僉事，前後一線；別無可考之第二個廣西僉事薛金，併回"},
    {"name": "忠順王", "tag": "前忠順王陝巴", "to": "陜巴", "to_class": "外族",
     "note": "主控覆核：卷六六許進卒傳「征土魯番奪還忠順王」即弘治間復位之陝巴，人物表已有其人，改掛"},
    {"name": "朱泰", "tag": "許泰", "to": "許泰", "to_class": "武官",
     "note": "主控覆核：安邊伯（定邊伯）朱泰即賜國姓之許泰（卷一五〇、一六六），人物表已有其人，併入"},
    {"name": "劉玉", "tag": "延綏遊擊將軍", "to": "劉玉", "to_class": "武官", "to_tag": "綏德衛都指揮同知",
     "note": "主控覆核：卷一四五「都指揮同知劉玉充延綏遊擊將軍」即綏德衛劉玉，卷一五八、一八七之延綏遊擊劉玉為其後任事，併回"},
]
MOVES = [
    {"name": "朱泰", "tag": "許泰", "events": ["WZ167-005.1", "WZ171-004.1", "WZ171-048.1", "WZ176-005.1", "WZ176-036.2", "WZ176-036.3",
                                               "WZ176-037.1", "WZ176-091.1", "WZ178-021.1", "WZ193-039.1", "WZ197-017.1", "WZ197-030.1",
                                               "WZ197-030.2"],
     "note": "安邊伯、定邊伯朱泰諸條覆核員漏列，默認留在山東備倭指揮朱泰名下；皆許泰（賜姓朱）事，挪回"},
    {"name": "王永", "tag": "鴻臚寺大通事", "events": ["WZ030-042.1"],
     "note": "卷三〇「鴻臚寺通事序班王永為大通事」即豹房供奉之大通事王永，覆核員漏列，挪組"},
]
EXTRAS = [
    {"name": "張俊", "label": "江津縣典史，與僉事吳景拒賊俱死", "class": "文官", "events": ["WZ071-023.1"],
     "main": {"class": "文官", "orig_class": "文官", "tag": "禮部左侍郎", "note": "主控補列：掌鴻臚寺事禮部左侍郎張俊（正德四、五年見於朝列）"}},
    {"name": "張俊", "label": "大城縣典史，城陷其子信死之", "class": "文官", "events": ["WZ083-027.1"]},
    {"name": "張俊", "label": "臨城縣主簿，拒賊斬酋遇害", "class": "文官", "events": ["WZ083-043.1"]},
    {"name": "王杲", "label": "通鑑纂要書辦序班，超進官秩", "class": "文官", "events": ["WZ032-049.1"],
     "main": {"class": "文官", "orig_class": "文官", "tag": "貴州左參議", "note": "主控補列：貴州布政司左參議，弘治十八年陞四川左參政"}},
    {"name": "王杲", "label": "光祿寺寺丞（傳奉超進）", "class": "文官", "events": ["WZ176-068.1"]},
    {"name": "王杲", "label": "知縣，正德十五年授試監察御史", "class": "文官", "events": ["WZ180-016.1", "WZ186-019.1"]},
    {"name": "劉淮", "label": "密雲案知縣劉淮，坐誣勘謫戍", "class": "文官", "events": ["WZ039-040.1"]},
    {"name": "王臣", "label": "肅州案給事中王臣，以勘事失實調外任", "class": "文官", "events": ["WZ176-008.1"]},
    {"name": "王欽", "label": "福建按察司副使，正德元年被劾不職留任", "class": "文官", "events": ["WZ010-012.1"]},
    {"name": "張欽", "label": "弘治間寧夏死節之張欽，旌其門", "class": "武官", "events": ["WZ051-037.1", "WZ067-017.1"]},
    {"name": "李鎮", "label": "蒼梧指揮李鎮，禦賊中矢死", "class": "武官", "events": ["WZ118-077.1"]},
    {"name": "趙鐸", "label": "遼東定遼等衛指揮僉事，坐達賊入邊降級", "class": "武官", "events": ["WZ140-053.2", "WZ147-048.1"]},
    {"name": "張憲", "label": "石璽案都指揮張憲，與石堅奎等肆豪惡", "class": "武官", "events": ["WZ144-013.1"]},
    {"name": "張憲", "label": "福建副千戶張憲，南靖獲賊有功", "class": "武官", "events": ["WZ166-058.1"]},
]
RENAMES = {"徽王": "祐檯", "荊王": "厚烇"}      # 只書爵稱的宗室事件，各在其人在位之年，併入其人
# 鄭王不能整名改名：卷一一七「催糧主事鄭王逮問」被抽成另一個「鄭王」（文官，P009591），只把親王的三個事件併入祐檡
ZHENG_RULE = {"events": ["WZ052-055.1", "WZ075-039.1", "WZ085-007.1"], "to": "祐檡", "to_class": "宗室",
              "note": "主控裁定：只書爵稱的鄭王事件都在祐檡襲封（正德二年十二月）之後，併入其人；卷一一七「催糧主事鄭王」是另一人，留在原號"}
ALIASES = {}      # 曾想給許泰加別名「朱泰」、祐檡加別名「鄭王」，但回查會沿別名把別的朱泰、別的鄭王（康王祐枔、卷一一七主事）的事件都算成漏掛，作罷
SET_NOTES = [
    {"name": "王永", "tag": "廣東都指揮同知", "notes": ["廣東都指揮同知，正德元年、二年錄平南海豐湖及廣東諸村寨賊功受賞"]},
    {"name": "徐鵬舉", "tag": "判官徐鵬舉", "notes": ["兩浙鹽課州縣判官，正德四年坐鹽課虧折陪納"]},
    {"name": "魏鎮", "tag": "延綏把總", "notes": ["延綏把總指揮，正德元年潘鐸薦其可充將領"]},
    {"name": "潞城王", "notes": ["代府郡王（潞城王），原文稱潞城王，全名無考"]},      # 卷一二五抽取備註誤作「周府郡王」：其子聰涀列名代府鎮國將軍
]


def merge_list(key, items, keyfn):
    cur = [x for x in (ov.get(key) or []) if keyfn(x) not in {keyfn(i) for i in items}]
    ov[key] = cur + items


merge_list("conflate_redirect", REDIRECTS, lambda x: (x["name"], x["tag"]))
ov["conflate_move"] = MOVES
ov["conflate_extra"] = EXTRAS
ov.setdefault("rename", {}).update(RENAMES)
ov["rename"].pop("鄭王", None)
ov["split_at"]["鄭王"] = [dict(ZHENG_RULE)]
for _n in ("許泰", "祐檡"):
    ov.get("add_alias", {}).pop(_n, None)
# 原文的「朱泰」（安邊伯）已改掛許泰、「鄭王」（親王）已併入祐檡：回查再拿這兩個字面找人會兩頭誤報（朱泰另有山東備倭指揮其人，
# 鄭王又指康王祐枔、卷一一七的主事），與「朱壽」同例，列入回查排除；二人以別名仍可在人物表裏檢索到
_se = ov.setdefault("sweep_exclude", [])
_se.extend(n for n in ("朱泰", "鄭王") if n not in _se)
_r = ov.get("split_at", {}).get("徐俌")                       # 手寫規則：卷一八二的「徐俌」併入徐鵬舉 → 指明是魏國公那一號
for _x in (_r if isinstance(_r, list) else [_r] if _r else []):
    if _x.get("to") == "徐鵬舉":
        _x["to_tag"] = "魏國公徐鵬舉"
merge_list("set_note", SET_NOTES, lambda x: (x["name"], x.get("tag")))
add = ("【主控覆核同名拆分後新增】conflate_redirect：某一組就是表裏已有的同姓名人物（to／to_class／to_tag 指定併入哪一號）；"
       "conflate_move：覆核員漏列、默認留在原號的事件挪到指定的組；conflate_extra：覆核員沒有覆核到的組按事件編號補列"
       "（可帶 main 給原號記身份說明）；set_note：原號的抽取備註去掉同名別人的履歷。改動後跑 work/apply_conflate.py 重新生成 split_at 規則。")
if add not in ov.get("說明", ""):
    ov["說明"] = ov.get("說明", "") + "\n" + add
OV.write_text(json.dumps(ov, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"人工裁定：併回 {len(REDIRECTS)} 組、挪動 {len(MOVES)} 組、補列 {len(EXTRAS)} 組、爵稱改名 {len(RENAMES)}、備註 {len(SET_NOTES)}")


def put_fix(juan, entry, event, note, replace=(), **fields):
    """補標文件裏同一（條，事件）只准一個對象：已有的就地合併（replace 內的鍵整個換掉，其餘按人名追加）"""
    fp = ROOT / "data" / "review" / "fixes" / f"juan_{juan:03d}.json"
    data = json.loads(fp.read_text(encoding="utf-8")) if fp.exists() else {"juan": juan, "fixes": []}
    tgt = next((f for f in data["fixes"] if f.get("entry") == entry and str(f.get("event")) == str(event)), None)
    if tgt is None:
        tgt = {"entry": entry, "event": event}
        data["fixes"].append(tgt)
    names = lambda lst: [(x["name"] if isinstance(x, dict) else x) for x in lst]  # noqa: E731
    for k, v in fields.items():
        if k in replace:
            tgt[k] = v
            continue
        cur = tgt.setdefault(k, [])
        for x in v:
            nm = x["name"] if isinstance(x, dict) else x
            if nm not in names(cur):
                cur.append(x)
    tgt["note"] = note
    fp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"補標文件 juan_{juan:03d}：{entry}.{event} 已寫入")


def pn(name, typ, note):
    return {"name": name, "type": typ, "aliases": [], "origin": "", "zi": "", "career": [], "note": note}


# 徐俌：卷一八二兩條原文作「魏國公徐俌」，抽取時按原文掛「徐俌」；前已定例「書中已有其卒條者，其後同一爵號指繼承人」，
# 由手寫 split_at 規則把卷一八二的徐俌併入徐鵬舉。併人覆核把徐鵬舉拆成判官、魏國公兩號後，這條規則默認併到了判官那一號
# （對方漏列這兩個事件）——所以只在規則上加 to_tag 指明併入「魏國公徐鵬舉」（見上方 _r 一段）。
# 下面兩個對象只為撤回我第一次寫錯的改動（當時把事件改成掛「徐俌」以外的寫法）：現在把事件恢復為按原文掛「徐俌」。
put_fix(182, "WZ182-006", 1, "原文作「南京守備魏國公徐俌」：按原文掛徐俌；俌卒於正德十二年，朝正者實為襲爵之孫鵬舉，由人物表裁定（split_at）併入魏國公徐鵬舉",
       replace=("remove_main", "add_main", "persons_new", "remove_persons_new"), remove_main=["徐鵬舉"],
       add_main=[{"name": "徐俌", "as": "徐俌", "title": "南京守備魏國公（原文如此；俌已卒於正德十二年，朝正者實為襲爵之孫鵬舉）", "action": "朝正於行在所"}],
       persons_new=[], remove_persons_new=[])
put_fix(182, "WZ182-012", 2, "同本卷朝正條：原文作「魏國公徐俌」，按原文掛徐俌；俌已前卒，稱賀者實為襲爵之孫鵬舉，由人物表裁定併入魏國公徐鵬舉",
       replace=("remove_main", "add_main", "persons_new", "remove_persons_new"), remove_main=["徐鵬舉"],
       add_main=[{"name": "徐俌", "as": "徐俌", "title": "魏國公（原文如此；俌已卒於正德十二年，稱賀者實為襲爵之孫鵬舉）", "action": "稱賀於行在所"}],
       persons_new=[], remove_persons_new=[])


put_fix(46, "WZ046-049", 1, "主控覆核：「梁次攄則學士儲之子也」，「學士儲」為大學士梁儲（單稱名），非儲巏；改掛梁儲",
       remove_other=["儲巏"], add_other=[{"name": "梁儲", "as": "學士儲", "title": "學士（梁次攄之父）", "action": "其子冐功見譴"}],
       persons_new=[pn("梁儲", "文官", "大學士梁儲；原文「學士儲」，沿全書人物表通行名")])
put_fix(24, "WZ024-024", 1, "主控覆核：正德二年三月「從鄭王請也」，鄭康王祐枔二月薨（卷二三），此為其生前之請；祐檡十二月始襲封，改掛祐枔",
       remove_main=["鄭王"], add_main=[{"name": "祐枔", "as": "鄭王", "title": "鄭王（康王，二月薨；此從其生前之請）", "action": "請"}],
       persons_new=[pn("祐枔", "宗室", "鄭康王祐枔，正德二年二月薨；原文「鄭王」，沿全書人物表通行名")])
put_fix(22, "WZ022-067", 1, "主控覆核：「鄭王之母妃胡氏卒」之鄭王即康王祐枔（次年二月薨），原未掛，補掛",
       add_other=[{"name": "朱祐枔", "as": "鄭王", "title": "鄭王（康王）", "action": "以母妃卒乞祭葬、遷葬父陵"}],
       persons_new=[pn("朱祐枔", "宗室", "鄭康王祐枔，弘治十年襲封鄭王，正德二年二月薨；原文「鄭王」「鄭王祐枔」，沿全書人物表通行名")])
put_fix(193, "WZ193-039", 1, "主控覆核：朱彬、朱泰為伯爵（平虜伯、安邊伯），非太監，正頭銜",
       remove_other=["朱彬", "朱泰"], add_other=[{"name": "朱彬", "as": "朱彬", "title": "平虜伯", "action": "受獎"},
                                                {"name": "朱泰", "as": "朱泰", "title": "安邊伯（許泰）", "action": "受獎"}])
put_fix(164, "WZ164-007", 1, "主控覆核：朱彬為邊將（次年封平虜伯），非太監，正頭銜",
       remove_other=["朱彬"], add_other=[{"name": "朱彬", "as": "朱彬", "title": "邊將（次年封平虜伯）", "action": "陞三級、廕一子"}])
