# -*- coding: utf-8 -*-
"""s1_fetch.py —— 抓取《明武宗毅皇帝實錄》全部章節頁，保存頁面內嵌的結構化資料。

來源：識典古籍（shidianguji.com）書籍 LS0026《明實錄》。
每個章節頁的 HTML 內嵌 `window._ROUTER_DATA`（JSON），其中：
  loaderData[...]["paragraphList"]  繁體原文，行級結構（每行有 lineId、logicSentenceId、頁 ID）
  loaderData[...]["bookInfo"]["catalog"]["chapters"]  全書 3118 章目錄（含每卷 chapterId）
本腳步只保存公版原文與結構資料，不保存站點譯文。

用法：
  python -I pipeline/s1_fetch.py               全量抓取（可斷點續抓）
  python -I pipeline/s1_fetch.py --limit 3     只抓前 3 頁（測試）
  python -I pipeline/s1_fetch.py --seq 0,5,6   只抓指定序號
輸出：data/raw/pages/NNN.json、data/raw/catalog_wz.json
"""
import sys
import json
import time
import re
import gzip
import zlib
import random
import argparse
import datetime
import urllib.request
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

C.setup_console()

ROUTER_MARK = "window._ROUTER_DATA = "
CN_DIGIT = {"零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
            "〇": 0, "兩": 2}
CN_UNIT = {"十": 10, "百": 100}


def cn_to_int(s: str):
    """中文數字轉整數（支援到 999，如 一百九十七）。"""
    total, num = 0, 0
    for ch in s:
        if ch in CN_DIGIT:
            num = CN_DIGIT[ch]
        elif ch in CN_UNIT:
            u = CN_UNIT[ch]
            total += (num if num else 1) * u
            num = 0
        else:
            raise ValueError(f"無法解析數字：{s!r}")
    return total + num


def juan_number(name: str):
    """從章名解析卷號，如「大明武宗毅皇帝實錄卷之一」→ 1；非正文卷返回 None。"""
    # 站點目錄有筆誤（如卷七十四作「實錄之七十四」漏「卷」字），故「卷」設為可選
    m = re.search(r"卷?之([一二三四五六七八九十百〇]+)\s*$", name)
    if not m:
        return None
    if "武宗" not in name or "實錄" not in name:
        return None
    return cn_to_int(m.group(1))


def http_get(url: str, retries: int = 5) -> str:
    last = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": C.UA,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-TW,zh;q=0.9",
            })
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = resp.read()
                enc = (resp.headers.get("Content-Encoding") or "").lower()
            if enc == "gzip":
                data = gzip.decompress(data)
            elif enc == "deflate":
                data = zlib.decompress(data)
            return data.decode("utf-8")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as e:
            last = e
            wait = 4 * attempt + random.random() * 2
            print(f"    ! 請求失敗（第 {attempt} 次）：{e}；{wait:.1f}s 後重試", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"多次重試仍失敗：{url} :: {last}")


def extract_router(html: str) -> dict:
    i = html.find(ROUTER_MARK)
    if i < 0:
        raise ValueError("頁面中找不到 window._ROUTER_DATA")
    text = html[i + len(ROUTER_MARK):]
    try:
        obj, _ = json.JSONDecoder().raw_decode(text)
        return obj
    except json.JSONDecodeError:
        pass
    # 後備：手工配對大括號（處理字串內的大括號與轉義）
    start = text.find("{")
    depth, in_str, esc = 0, False, False
    for j, ch in enumerate(text[start:], start):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start:j + 1])
    raise ValueError("window._ROUTER_DATA 解析失敗")


def router_page(router: dict) -> dict:
    """取出章節頁資料節點（鍵名含路由萬用字元，故按內容查找）。"""
    for v in router.get("loaderData", {}).values():
        if isinstance(v, dict) and "paragraphList" in v:
            return v
    raise ValueError("loaderData 中找不到 paragraphList")


def next_chapter_id(html: str):
    m = re.search(r'class="next-button"><a href="/book/[A-Z0-9]+/chapter/([0-9a-z]+)"', html)
    return m.group(1) if m else None


def build_catalog(router: dict) -> list:
    """從全書目錄中擷取武宗實錄部分：5 個附屬頁 + 197 卷正文。"""
    page = router_page(router)
    chapters = page["bookInfo"]["catalog"]["chapters"]
    idx0 = next(k for k, c in enumerate(chapters) if c["chapterId"] == C.START_CHAPTER_ID)
    picked = chapters[idx0: idx0 + C.N_FRONT + C.N_JUAN]
    out = []
    for seq, c in enumerate(picked):
        name = c["chapterName"][0]["content"].strip()
        out.append({
            "seq": seq,
            "chapter_id": c["chapterId"],
            "name_t": name,
            "juan": juan_number(name),
            "url": C.chapter_url(c["chapterId"]),
            "paragraph_count": c.get("paragraphCount"),
            "start_page_num": c.get("startPageNum"),
        })
    # 校驗卷號連續
    juans = [x["juan"] for x in out if x["juan"] is not None]
    if juans != list(range(1, C.N_JUAN + 1)):
        raise RuntimeError(f"目錄卷號不連續：{juans[:5]} … {juans[-5:]}（共 {len(juans)} 卷）")
    return out


def fetch_one(ch: dict, catalog: list) -> dict:
    html = http_get(ch["url"])
    router = extract_router(html)
    page = router_page(router)
    pl = page.get("paragraphList") or []
    if page.get("ssrChapterId") != ch["chapter_id"]:
        raise RuntimeError(f"ssrChapterId 不符：{page.get('ssrChapterId')} != {ch['chapter_id']}")
    # 去除站點譯文，只留原文結構
    for p in pl:
        p.pop("translateContent", None)
    bi = page.get("bookInfo", {})
    char_count = 0
    for p in pl:
        for ln in json.loads(p["content"]).get("lines", []):
            if ln.get("lineType") == 1:
                char_count += len(ln.get("content") or "")
    nxt = next_chapter_id(html)
    expect_next = catalog[ch["seq"] + 1]["chapter_id"] if ch["seq"] + 1 < len(catalog) else None
    return {
        "seq": ch["seq"],
        "chapter_id": ch["chapter_id"],
        "name_t": ch["name_t"],
        "juan": ch["juan"],
        "url": ch["url"],
        "fetched_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "next_id": nxt,
        "next_id_expected": expect_next,
        "paragraph_count_catalog": ch.get("paragraph_count"),
        "paragraph_count_got": len(pl),
        "char_count": char_count,
        "book": {k: bi.get(k) for k in ("bookId", "bookName", "imageSource", "library", "checkType")},
        "paragraphs": pl,
    }


def load_done(seq: int):
    fp = C.PAGES / f"{seq:03d}.json"
    if fp.exists():
        try:
            return json.loads(fp.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--seq", type=str, default="")
    ap.add_argument("--force", action="store_true", help="忽略已有檔案重新抓取")
    args = ap.parse_args()

    cat_fp = C.RAW / "catalog_wz.json"
    need_seq = sorted({int(x) for x in args.seq.split(",") if x.strip()}) if args.seq else None

    if cat_fp.exists() and not need_seq:
        catalog = json.loads(cat_fp.read_text(encoding="utf-8"))["chapters"]
        print(f"已載入目錄：{len(catalog)} 章")
    else:
        print("首次抓取，建立目錄 …")
        first = http_get(C.chapter_url(C.START_CHAPTER_ID))
        router = extract_router(first)
        catalog = build_catalog(router)
        print(f"目錄建立完成：{len(catalog)} 章（含 {C.N_JUAN} 卷正文）")
        time.sleep(C.DELAY_SEC)

    targets = catalog if need_seq is None else [c for c in catalog if c["seq"] in need_seq]
    if args.limit:
        targets = targets[: args.limit]

    failures, done_now = [], 0
    for k, ch in enumerate(targets):
        seq = ch["seq"]
        if not args.force:
            prev = load_done(seq)
            if prev and prev.get("paragraph_count_got") == prev.get("paragraph_count_catalog"):
                continue
        try:
            print(f"[{k + 1}/{len(targets)}] 抓取 seq={seq:03d} {ch['name_t']} …", flush=True)
            rec = fetch_one(ch, catalog)
            fp = C.PAGES / f"{seq:03d}.json"
            fp.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
            done_now += 1
            warn = ""
            if rec["paragraph_count_got"] != rec["paragraph_count_catalog"]:
                warn += f"  ! 段落數不符（目錄 {rec['paragraph_count_catalog']}，實得 {rec['paragraph_count_got']}）"
            if rec["next_id"] != rec["next_id_expected"]:
                warn += f"  ! 下一章連結與目錄不符（{rec['next_id']} vs {rec['next_id_expected']}）"
            print(f"    段落 {rec['paragraph_count_got']}，字數 {rec['char_count']}{warn}", flush=True)
        except Exception as e:  # noqa: BLE001
            failures.append({"seq": seq, "chapter_id": ch["chapter_id"], "error": repr(e)})
            print(f"    !! 失敗：{e!r}", flush=True)
        time.sleep(C.DELAY_SEC + random.random() * 0.8)

    # 彙總目錄
    rows, missing, mismatch = [], [], []
    for ch in catalog:
        rec = load_done(ch["seq"])
        if not rec:
            missing.append(ch["seq"])
            rows.append({**ch, "fetched": False})
            continue
        ok = rec.get("paragraph_count_got") == rec.get("paragraph_count_catalog")
        if not ok:
            mismatch.append(ch["seq"])
        rows.append({**ch, "fetched": True, "char_count": rec.get("char_count"),
                     "paragraphs": rec.get("paragraph_count_got"),
                     "next_id": rec.get("next_id"), "fetched_at": rec.get("fetched_at"),
                     "ok": ok})
    cat_fp.write_text(json.dumps({"book_id": C.BOOK_ID, "n_chapters": len(catalog), "chapters": rows,
                                  "failures": failures}, ensure_ascii=False, indent=1), encoding="utf-8")
    total_chars = sum(r.get("char_count") or 0 for r in rows)
    print("=" * 60)
    print(f"目錄章數 {len(catalog)}；已抓 {len(catalog) - len(missing)}；缺失 {len(missing)}；"
          f"段落數不符 {len(mismatch)}；原文總字數 {total_chars:,}")
    if missing:
        print("缺失 seq：", missing)
    if mismatch:
        print("段落數不符 seq：", mismatch)
    if failures:
        print("本次失敗：", failures)


if __name__ == "__main__":
    main()
