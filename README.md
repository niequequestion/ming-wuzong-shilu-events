# 明武宗實錄 · 歷史事件數字化研究系統

**English** — The *Veritable Records of the Wuzong Emperor of Ming* (《明武宗毅皇帝實錄》, 197 juan, 1505–1521), digitised as structured data: **13,265 events**, **9,686 persons** and **3,370 places** (3,139 georeferenced). Each event carries its date (lunar / sexagenary / Julian / Gregorian), participants with their titles as written, places, a plain-language summary and a link to the source passage. The repository also contains the extraction-and-checking pipeline (Python, standard library only), every review record, and an offline browser app (chronicle, biography, co-occurrence network, places, map). Data: [`data/`](data/) (CC BY 4.0) · Code: MIT · Caveat: extraction was AI-assisted and has not been reviewed line by line by historians (see the report, §12).

把《大明武宗毅皇帝實錄》（197 卷，弘治十八年五月—正德十六年三月）逐條轉為結構化事件（時間、地點、主體／次要人物、分類、白話摘要），配一套「不遺漏」檢查程序和一個本地可視化軟件。

**全書已完成**：197 / 197 卷、13,265 個事件、9,686 個人物、3,370 處地點（已定位 3,139）。六道檢查全部通過。詳見 [明武宗實錄數字化整理報告.md](明武宗實錄數字化整理報告.md)。

## 在線演示

不下載也可以直接在瀏覽器裡打開：<https://niequequestion.github.io/ming-wuzong-shilu-events/>（由 GitHub Pages 發布 `app/` 目錄，與本地版本數據相同；首次加載約 17 MB，之後有緩存）。

## 啟動

雙擊 `啟動軟件.bat`，或在本目錄執行：

```
python -I pipeline/serve_app.py
```

然後打開 <http://127.0.0.1:8765/>。只需要 Python 3（標準庫），不需要聯網。

## 軟件視圖

| 視圖 | 內容 |
|---|---|
| 編年 | 年→月→日事件流；關鍵詞、類型、人物、地名、時間範圍篩選 |
| 紀傳 | 人物檔案（別名、身份、籍貫、履歷、備註）＋ 其事件按時間排列 |
| 關係網絡 | 共同參與事件的人物網絡；時間滑塊；可不含皇帝 |
| 地點 | 地點表 → 該地先後事件；未定位地點單獨列出 |
| 地圖 | 現代中國地圖＋明代地名；滾輪縮放、拖動平移（紅點隨縮放一起放大縮小）；時間播放；事件詳情可一鍵定位 |
| 統計 | 事件量、類型分佈、活躍人物地點、數字化進度與校驗狀態 |
| 卷首文獻 | 序、進表、凡例、修纂官、目錄全文 |

每個事件詳情都列出原文（高亮所屬各句）、卷條號、識典古籍原頁連結、農曆＋干支＋儒略曆＋格里曆。

## 數據

| 文件 | 內容 | 規模 |
|---|---|---|
| `data/entries.jsonl` | 逐字原文條目＋日期（干支、儒略日、儒略曆、格里曆） | 12,114 條 |
| `data/events.jsonl` | 事件：分類、白話摘要、人物（原文稱呼、官職、動作）、地點、認領的分句號、原頁連結 | 13,265 個 |
| `data/persons.json` | 人物：類型、辨識標籤、別名、籍貫、字、履歷、備註、事件數 | 9,686 人 |
| `data/places.json` | 地點：明代地名、所屬政區、今地、經緯度、精度、把握度 | 3,370 處 |
| `data/extracted/juan_NNN.json` | 每卷抽取結果（已含補標） | 197 卷 |
| `data/review/` | 補標記錄（`fixes/`，每處附理由）、人物表人工裁定（`person_overrides.json`）、四類覆核的輸入輸出、未定位與重名地名清單、抽取備註 | — |
| `data/reports/` | 六道檢查報告、原文日期異常、重切記錄 | — |
| `app/data/` | 軟件用的精簡版數據（由 `s7_build_app.py` 從上表生成） | 16.3 MB |

從識典古籍抓取的原始網頁不在倉庫裡（可用 `pipeline/s1_fetch.py` 重新抓取）；事件裡的 `source_url` 指向原頁。

## 目錄

| 位置 | 內容 |
|---|---|
| `pipeline/` | 處理程序：s1 抓取、s2 切條定日（s2b 重切）、s3 工作檔、s4 單卷校驗、s4b 套用補標、s5 合併編碼、s6 六道檢查、s7 生成軟件數據 |
| `pipeline/prompts/` | 抽取規範、補標規範、各類覆核作業說明 |
| `pipeline/gazetteer/` | 明代地名表源文件（考訂結果在 `rows_d.py`） |
| `data/entries.jsonl` | 12,114 條原文（逐字）＋ 日期 |
| `data/extracted/` | 每卷抽取結果（已含補標） |
| `data/persons.json` `places.json` `events.jsonl` | 全書總表 |
| `data/reports/coverage_report.md` | 六道檢查報告（另有 `parse_anomalies.json` 日期異常、`resplit_report.json` 重切記錄） |
| `data/review/` | 補標記錄（`fixes/`）、人物表人工裁定（`person_overrides.json`）、各類覆核的輸入輸出、未定位與重名地名清單、抽取備註 |
| `work/` | 整理過程用的腳本：批次調度、四類覆核的準備與套用、人工裁定的記錄（`hand_fix_*.py`）、各種診斷與抽查（`spot20.py`）；`ORCHESTRATION.md` 是操作手冊。運行日誌與臨時輸出不在倉庫裡 |
| `app/` | 軟件（純前端單頁，離線庫在 `app/vendor/`，數據在 `app/data/`） |
| `LICENSE`、`LICENSE-DATA.txt`、`NOTICE.md` | 許可證與數據來源說明 |

## 常用命令

```
python -I pipeline/s6_check_coverage.py      # 六道檢查＋回查
python -I pipeline/s5_merge.py               # 合併編碼（改了人物表裁定之後）
python -I pipeline/s7_build_app.py           # 重建軟件數據
python -I work/spot20.py                     # 隨機抽 20 個事件對照原文 → work/spot20.txt
```

在 Windows 命令提示符下如出現亂碼，在命令前加 `set SHILU_UTF8=1 &&`（Git Bash 用 `SHILU_UTF8=1`）。

## 數據格式速覽

- **條** `WZ卷號-條號`：原文、日期（干支、儒略日、儒略曆、格里曆）。
- **事件** `E000001…`：所屬條、認領的分句號 `sents`、`type`／`subtype`、`summary`、`places`、`persons`（每次提及的角色、原文稱呼、官職、動作）、`main`／`other`、`emperor`、`flags`（追敘、預敘、文書全文、附傳、評論、校勘記、無具名人物、原文存疑）、`source_url`。
- **人物** `P000001…`：姓名、辨識標籤（同名拆分）、類型、別名、籍貫、字、履歷、備註、事件數。
- **地點** `L00001…`：明代地名、今地、經緯度、精度、把握度。

## 許可與引用

- **程序**：MIT，見 `LICENSE`。
- **數據與文檔**：CC BY 4.0，見 `LICENSE-DATA.txt`。
- 原文出自識典古籍（書號 LS0026），原書與平台整理文本的權利不因本倉庫的許可而改變；第三方組件（Apache ECharts、地圖 GeoJSON）保留各自許可。詳見 `NOTICE.md`。
- 引用數據請用：niequequestion (2026). 《明武宗毅皇帝實錄》事件數字化數據集. <https://github.com/niequequestion/ming-wuzong-shilu-events>

## 注意

- 原文一字未改；粗校錯字照錄，只打標記。
- 坐標為考訂近似值；定不了的標「未定位」，不上圖。
- 事件的拆分、人物歸屬、補標裁定由 AI 依規範完成，經程序查漏與隨機抽查，**未經史學專家逐條審核**；同名異人仍可能有未分開的。使用前請讀報告第十二節「已知局限」。
