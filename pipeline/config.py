# -*- coding: utf-8 -*-
"""全局配置：路徑、來源站點、常量。所有文字資料一律使用繁體，與原典一致。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIPELINE = ROOT / "pipeline"
DATA = ROOT / "data"
RAW = DATA / "raw"
PAGES = RAW / "pages"
REPORTS = DATA / "reports"
REVIEW = DATA / "review"
EXTRACTED = DATA / "extracted"
WORK = ROOT / "work"
APP = ROOT / "app"

SITE = "https://www.shidianguji.com"
BOOK_ID = "LS0026"                      # 識典古籍《明實錄》
START_CHAPTER_ID = "1k6to555no9bm"      # 大明武宗毅皇帝實錄序（武宗實錄部分首章）
N_JUAN = 197                            # 武宗實錄卷數
N_FRONT = 5                             # 序、進實錄表、修纂凡例、修纂官、目錄
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
DELAY_SEC = 1.8                         # 抓取間隔（秒），對站點保持禮貌


def chapter_url(chapter_id: str) -> str:
    return f"{SITE}/book/{BOOK_ID}/chapter/{chapter_id}"


def setup_console():
    """主控台輸出：直接顯示時沿用系統編碼（生僻字以 ? 代替）；設 SHILU_UTF8=1 時輸出 UTF-8（寫入日誌文件用）。"""
    import os
    import sys
    utf8 = os.environ.get("SHILU_UTF8") == "1"
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8") if utf8 else s.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


for _d in (DATA, RAW, PAGES, REPORTS, REVIEW, EXTRACTED, WORK):
    _d.mkdir(parents=True, exist_ok=True)
