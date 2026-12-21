# -*- coding: utf-8 -*-
"""gen_out_07.py —— 由覆核裁定生成 out_07.json（份號 07）"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "review" / "conflate_review"

inp = json.loads((D / "in_07.json").read_text(encoding="utf-8"))
by_name = {}
for it in inp:
    by_name.setdefault(it["name"], []).append(it)

# verdict: one / mixed / unsure；mixed 時給 groups；label/class 按 作業說明。
# groups 的 evs 用 "全量減去" 或顯式列表均可，由本腳本展開成精確列表。
DECISIONS = {
    "陳寬": dict(verdict="one", note="始終為傳旨太監，後為司禮監太監，一人"),
    "孫交": dict(verdict="one", note="太常寺少卿經略邊務→光祿寺卿→戶部右侍郎→吏部右侍郎→南京吏部尚書→戶部尚書，正德八年六月致仕，一人"),
    "張雄": dict(verdict="mixed", note="卷一虞臺嶺戰歿之遊擊將軍張雄；卷八十五以後為內官監、提督東廠、後入司禮監之太監張雄（弟瑄、姪張林）；卷五十四宣寧王隰川王案「撥置人張雄」謫戍，非前兩人（一已戰歿、一係內廷太監），身份無考，自為一組", groups=[
        dict(label="遊擊將軍，弘治十八年虞臺嶺之役戰歿", cls="武官",
             evs=["WZ001-040.1", "WZ001-055.1", "WZ003-055.1", "WZ026-044.1"]),
        dict(label="宣寧王隰川王案撥置人，謫戍邊方（身份無考）", cls="平民",
             evs=["WZ054-022.1"]),
        dict(label="內官監太監，提督東廠，後入司禮監（張瑄之兄、張林之伯）", cls="宦官", evs=None),
    ]),
    "徐俌": dict(verdict="one", note="魏國公徐俌一人；惟卷一百五十一卒條（正德十二年七月）之後，卷一百八十二（十五年正月）尚有「南京守備魏國公徐俌」朝正、稱賀記事，與卒條牴牾，當係原文誤書（或應作襲爵之孫徐鵬舉），非另一人"),
    "李充嗣": dict(verdict="one", note="陝西僉事守制違限致仕後起復江西僉事，歷山東副使、雲南按察使、布政使、順天府尹、河南巡撫、蘇松巡撫、戶部侍郎、工部尚書兼管水利，一人"),
    "毛銳": dict(verdict="one", note="伏羌伯毛銳，兩廣總兵→漕運總兵→坐岑猛事革祿→復起剿山東直隸賊→長垣敗績→中軍都督府僉書，一人"),
    "速壇滿速兒": dict(verdict="one", note="土魯番速壇滿速兒一人，通和入貢、據哈密、寇肅州諸事相承"),
    "邊憲": dict(verdict="one", note="鳳陽知府→浙江副使→浙江按察使→右布政使→右副都御史巡撫山東→被劾下獄復職→乞罷→起巡撫寧夏→南京刑部右侍郎→戶部右侍郎督餉宣府，一人"),
    "孫需": dict(verdict="one", note="鄖陽撫治→南京兵部右侍郎（陝西諸劾係追論舊任巡撫）→南京禮部尚書→瑾時致仕→復起南京工部、刑部、吏部尚書，一人"),
    "張憲": dict(verdict="mixed", note="整理鹽法右都御史張憲（弘治間久任，歷南京禮部、工部尚書，正德六年二月卒，子珩蔭生）與常州知府張憲（升山東徐州兵備副使，後改肅州兵備）兩人；卷八所列郎中張憲時，整理鹽法者已為侍郎，姑歸知府一系", groups=[
        dict(label="右都御史整理兩浙兩淮鹽法，終南京禮部、工部尚書（正德六年卒）", cls="文官",
             evs=["WZ018-024.1", "WZ019-031.1", "WZ021-029.1", "WZ023-021.1", "WZ028-085.1", "WZ028-086.1",
                  "WZ035-019.1", "WZ043-055.1", "WZ045-003.1", "WZ050-023.1", "WZ058-036.1", "WZ058-058.1",
                  "WZ059-018.1", "WZ067-074.1", "WZ067-106.1", "WZ072-003.1", "WZ143-043.1"]),
        dict(label="常州知府，山東徐州兵備副使，改肅州兵備", cls="文官", evs=None),
    ]),
    "張昇": dict(verdict="one", note="禮部尚書張昇（南昌人，成化乙丑進士第一），正德二年乞歸，十三年十二月卒，一人；卷四十三哈密使臣事中「尚書張昇啟之」係追述其在任時舊例，非其時仍在任"),
    "張瓚": dict(verdict="mixed", note="進士出身吏科給事中張瓚（勘四川、劾諸臣，官至通政司右通政）一人；常賜案刑部員外郎張瓚（常賜妻之父）與以鹽課事謫南海之戶部員外郎張瓚，以員外郎遷轉相承姑併一組（先刑部後戶部係常調，是否一人未可必）；正德三年考察冠帶閒住之山東運同張瓚又一人", groups=[
        dict(label="刑部員外郎、常賜妻之父（後官戶部員外郎，以鹽課事謫南海為民）", cls="文官",
             evs=["WZ015-030.1", "WZ045-037.1"]),
        dict(label="進士，吏科給事中，歷兵科都給事中，官至通政司右通政", cls="文官", evs=None),
        dict(label="山東運同，正德三年考察冠帶閒住", cls="文官",
             evs=["WZ034-011.2"]),
    ]),
    "朱祐樞": dict(verdict="one", note="憲宗子榮王祐樞，弘治十八年後屢請之國，正德三年之國常德，一人"),
    "李士實": dict(verdict="one", note="刑部右侍郎→致仕→起巡撫鄖陽、湖廣→南京都察院右都御史→致仕，後附宸濠偽授國師，死於繫所，附傳可證一人"),
    "李昆": dict(verdict="one", note="兵部員外郎（李介之子）→解州知州→陝西僉事→副使→湖廣按察使→右布政使→陝西左布政使→巡撫甘肅，彭澤案下獄，一人"),
    "李貢": dict(verdict="one", note="蕪湖人字惟正，歷官與卒附傳相合：巡撫遼東→瑾時罰米致仕→復起薊州邊備兼撫順天→陞兵部右侍郎未任致仕，一人"),
    "李遜學": dict(verdict="one", note="上蔡人，成化丁未進士，提學副使→太常少卿四夷館→戶部右侍郎→禮部右、左侍郎→南京禮部尚書→禮部尚書兼學士掌詹事府，十四年二月卒，一人"),
    "毛倫": dict(verdict="one", note="廣西副總兵→京營坐營→大同副總兵→遼東總兵→湖廣總兵→坐瑾黨謫大同右衛充軍，後宥為民，一人"),
    "洪鍾": dict(verdict="one", note="總督漕運→右都御史→工部、刑部尚書→總制湖廣川陝剿藍廷瑞鄢本恕→致仕，一人"),
    "溫祥": dict(verdict="one", note="司禮監太監溫祥，傳旨、按問宗室、勘江彬、迎嗣君諸事相承，一人"),
    "潘浩": dict(verdict="one", note="山西行都司都指揮同知→大同遊擊→大同左副總兵→署都督僉事鎮寧夏→調宣府總兵→失機逮問降級，一人"),
    "陸誾": dict(verdict="one", note="太監陸誾，宣大監軍、寧夏出征、河南賊監督諸事相承，弟陸永封鎮平伯，一人"),
    "馬永成": dict(verdict="one", note="八黨太監馬永成，兄山封平涼伯、家人馬釗諸條並繫，一人"),
    "黃珂": dict(verdict="one", note="巡按御史→山西按察使→巡撫延綏→戶部右侍郎督餉→刑部侍郎→兵部左侍郎→南京右都御史→南京工部尚書，一人"),
    "周璽": dict(verdict="mixed", note="禮科都給事中、順天府丞周璽，會勘皇莊忤劉瑾，杖殺，後贈恤，一人（明史有傳）；卷一百二十九朱寧旗校捕獲之「強賊周璽」另是一人", groups=[
        dict(label="禮科都給事中、順天府丞，劉瑾時杖殺，後贈恤", cls="文官", evs=None),
        dict(label="強賊周璽（朱寧旗校捕獲）", cls="盜賊",
             evs=["WZ129-009.1"]),
    ]),
    "孛來罕": dict(verdict="one", note="泰寧等衛都督孛來罕，皆遣頭目貢馬事；卷七十一「大寧等衞都督索來罕」係同名異寫"),
    "孫應爵": dict(verdict="one", note="懷寧侯孫應爵，歷掌京營、提督團營、南京操江，正德十二年六月卒，子瑛襲爵，一人；卷一百五十八襲爵條作「懷慶侯」係原文異寫"),
    "孫銘": dict(verdict="one", note="會昌侯孫銘（孝恭章皇后姪孫，鄒平人），歷掌諸營、代行大祀，卒後子杲襲爵，一人"),
    "崔巖": dict(verdict="one", note="江西右布政→河南左布政→巡撫大同→巡撫陝西→工部右、左侍郎治河→致仕，一人"),
    "廖堂": dict(verdict="one", note="鎮守河南太監→鎮守陝西→取回南京，死後廖鵬為乞恩典，弟鵬、姪鎧諸條並繫，一人；卷一百沿江守備查劾條列其名，係究治前任守備太監"),
    "張元禎": dict(verdict="one", note="南昌人字廷祥，吏部左侍郎兼學士掌詹事府，正德元年十二月卒於位，一人"),
    "李鐸": dict(verdict="one", note="行人→戶科給事中→刑科都給事中→南京大理寺右寺丞→大理寺左寺丞→右少卿→左少卿，一人"),
    "邵寶": dict(verdict="one", note="江西副使→浙江按察使→浙江右布政→湖廣左布政→右副都御史總督漕運→瑾時勒致仕→復巡撫貴州→戶部侍郎→終養→南京禮部尚書，一人"),
    "馬昂": dict(verdict="one", note="大同遊擊→大同副總兵→延綏總兵→罷→鳳陽參將→以妹進御驟授右都督→罷，一人"),
    "亦卜剌": dict(verdict="one", note="虜酋亦卜剌（阿爾禿廝部），為小王子所敗，住牧莊涼西海，屢寇甘肅川陝，一人"),
    "張津": dict(verdict="one", note="博羅人字廣漢，巡按廣西→瑾時為民→起知府→山東參政→南京操江僉都御史→巡撫蘇松→戶部右侍郎，十三年卒贈南京戶部尚書，卒附傳可證一人"),
    "張綸": dict(verdict="one", note="光祿少卿→通政司右通政→僉都御史→大理寺卿→工部右侍郎→刑部右、左侍郎→右都御史，一人"),
    "曹雄": dict(verdict="one", note="鎮守陝西署都督僉事，與劉瑾聯姻，坐瑾黨謫海南，一人"),
    "桂勇": dict(verdict="one", note="德州守備→保定參將→江西討賊→團營參將→宣大參將→捕盜，一人"),
    "王純": dict(verdict="one", note="慈谿人，弘治癸丑進士，歷大理寺及江西河南廣東雲南兵備→右僉都御史巡撫宣府→致仕，卒附傳可證一人"),
    "王鏊": dict(verdict="one", note="吏部侍郎→入閣→戶部尚書兼大學士→正德四年四月致仕歸里，一人"),
    "秦文": dict(verdict="one", note="太監秦文，由司副、署內承運庫、尚衣監至司禮監，傳旨諸事相承，一人"),
    "苗逵": dict(verdict="one", note="弘治十八年監督宣大軍務太監苗逵，後提督團營，一人"),
    "速壇拜牙即": dict(verdict="one", note="陜巴之子，嗣為哈密忠順王，後為寫亦虎仙所誘羈土魯番，一人"),
    "金獻民": dict(verdict="one", note="湖廣按察副使→按察使→瑾時繫獄為民→復起貴州、山東按察使→僉都御史巡撫延綏→右副都御史→刑部左侍郎→南京刑部尚書，一人"),
    "韋霦": dict(verdict="one", note="司禮監少監奉差兩廣查盤，後為司禮監太監屢傳旨，十六年傳遺旨迎興獻王，一人"),
    "顧佐": dict(verdict="one", note="戶部右侍郎→左侍郎→尚書（代韓文），瑾時罰米、詞連下獄，卒贈太子太保，一人"),
    "馬文升": dict(verdict="one", note="吏部尚書馬文升，正德元年致仕，三年為民，五年六月卒謚端肅，一人"),
    "馮禎": dict(verdict="one", note="寧夏西路都指揮僉事→延綏副總兵→剿河南賊，戰歿贈官，舒城人，一人"),
}


def resolve(person):
    d = DECISIONS[person["name"]]
    alle = [e["ev"] for e in person["events"]]
    if d["verdict"] != "mixed":
        return dict(name=person["name"], cls=person["class"], verdict=d["verdict"], groups=[], note=d.get("note", ""))
    explicit = {e for g in d["groups"] for e in (g["evs"] or [])}
    assigned = []
    for g in d["groups"]:
        evs = g["evs"] if g["evs"] is not None else [e for e in alle if e not in explicit]
        assigned.extend(evs)
        g["_evs"] = evs
    if sorted(assigned) != sorted(alle):
        raise SystemExit(f"{person['name']} 分組不齊: 缺{sorted(set(alle)-set(assigned))} 多{sorted(set(assigned)-set(alle))}")
    return dict(name=person["name"], cls=person["class"], verdict="mixed",
                groups=[dict(label=g["label"], cls2=g["cls"], evs=g["_evs"]) for g in d["groups"]],
                note=d.get("note", ""))


out = []
for it in inp:
    if it["name"] not in DECISIONS:
        raise SystemExit(f"缺裁定: {it['name']}")
    r = resolve(it)
    out.append({"name": r["name"], "class": r["cls"], "verdict": r["verdict"],
                "groups": [{"label": g["label"], "class": g["cls2"], "evs": g["evs"]} for g in r["groups"]],
                "note": r["note"]})

(D / "out_07.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"寫出 {len(out)} 人")
