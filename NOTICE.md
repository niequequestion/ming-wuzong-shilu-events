# NOTICE　數據來源與許可說明

## 1. 原文來源

- 《大明武宗毅皇帝實錄》197 卷（弘治十八年五月—正德十六年三月）。原文取自**識典古籍**（shidianguji.com），書號 LS0026：<https://www.shidianguji.com/book/LS0026>。原書為明代官修實錄，屬公版作品。
- 本倉庫逐字收錄該平台的標點整理文本（`data/entries.jsonl` 及各卷抽取結果），每個事件附原頁連結（`source_url`）。抓取下來的原始網頁（`data/raw/pages/`）**不隨倉庫發布**。
- 原書與平台整理文本的權利不因本倉庫的許可聲明而改變；轉載、再利用文本時請自行確認識典古籍平台的使用條款。

## 2. 本倉庫原創的部分與許可

| 內容 | 位置 | 許可 |
|---|---|---|
| 程序 | `pipeline/*.py`、`pipeline/prompts/`、`app/js/`、`app/css/`、`app/index.html`、`work/*.py`、`啟動軟件.bat` | MIT，見 `LICENSE` |
| 數據 | `data/`、`app/data/`、`pipeline/gazetteer/` 中的地名表數據（`places_seed.json`、`rows_*.py`） | CC BY 4.0，見 `LICENSE-DATA.txt` |
| 文檔 | `README.md`、`明武宗實錄數字化整理報告.md`、`NOTICE.md`、`work/ORCHESTRATION.md` | CC BY 4.0 |

## 3. 第三方組件（不在上述許可範圍內，權利歸原權利人）

| 組件 | 位置 | 許可／來源 |
|---|---|---|
| Apache ECharts 5.5.1 | `app/vendor/echarts.min.js` | Apache License 2.0，<https://echarts.apache.org> |
| 中國省級地圖 GeoJSON | `app/assets/china.json` | 字段結構與阿里雲 DataV GeoAtlas 的輸出一致；本項目未保留原始下載記錄。公開出版或發布時請自行確認地圖審圖合規 |

## 4. 引用格式

> niequequestion (2026). 《明武宗毅皇帝實錄》事件數字化數據集（13,265 個事件、9,686 個人物、3,370 處地點）[數據集]. GitHub. <https://github.com/niequequestion/ming-wuzong-shilu-events>. CC BY 4.0. 原文出處：識典古籍 LS0026.

## 5. 數據性質

事件的拆分、人物歸屬、地名今地考訂、補標裁定由 AI 依規範完成，經程序查漏（六道檢查全部通過）與隨機抽查，**未經史學專家逐條審核**；使用前請讀整理報告第十二節「已知局限」。
