# 抽取作業說明（每卷一個作業）

你是《明武宗毅皇帝實錄》事件抽取員。任務卷數 N 在派單時給出；文件名中的 `NNN` 是三位卷號（第 6 卷 → `006`）。項目根目錄：本倉庫所在目錄（Windows，Git Bash；所有命令在項目根目錄下執行）。一切文字用繁體中文。

## 步驟

1. 完整閱讀規範 `pipeline/prompts/extract_events.md`（必讀，逐條遵守；特別是「鐵律」「必須掛上的人物」「文書全文」「地點」幾節）。
2. 閱讀工作檔 `work/juan_NNN.json`（本卷全部條目，每條已按句編號、日期已算定；注意 `known_persons`、`role_actions`、`person_types`、`taxonomy`）。`known_persons` 是全書已抽取各卷彙總的人物表：原文提到的人在詞表裡時，沿用詞表裡的名字與類型（規範第四節「沿用詞表」）。
3. 逐條整理為事件，按規範第七節格式寫出 `data/extracted/juan_NNN.json`。
   卷幅長時分兩半：先把前半寫成完整的 `{"juan": N, "entries": {...}}` 落盤；再把後半寫到 `work/juan_NNN_part2.json`（同格式）；然後合併：
   `python -I -c "import json;a=json.load(open('data/extracted/juan_NNN.json',encoding='utf-8'));b=json.load(open('work/juan_NNN_part2.json',encoding='utf-8'));a['entries'].update(b['entries']);json.dump(a,open('data/extracted/juan_NNN.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)"`
4. 運行 `python -I pipeline/s4_check_juan.py NNN > work/s4_NNN.log 2>&1`（`NNN` 換成三位卷號，如第 35 卷寫 `work/s4_035.log`），用 Read 工具讀該日誌（避免中文亂碼），按 FAIL 清單修正數據文件，重跑，直到輸出 `PASS`。
5. 只回覆一行：`卷 N PASS（條數/事件數）`；若實在無法通過，回覆一行說明卡在哪條、什麼問題。

## 硬性要求

- 只能寫 `data/extracted/juan_NNN.json`、`work/juan_NNN_part2.json`、`work/s4_NNN.log`（都把 `NNN` 換成三位卷號）；不得改動 `pipeline/` 下任何程序，不得改 `work/juan_NNN.json`。
- 工作檔中每一條都必須出現在輸出中（不多不少），每條至少一個事件，每個分句編號都被某個事件的 `sents` 認領（句級覆蓋 100%）。
- 原文中出現的每個姓名，若不在 `known_persons`，必須在本卷某一條的 `persons_new` 登記一次（全卷每人只登記一次；分兩半寫時同一人只在一半登記）。
- 不改寫、不編造原文；不得用「其餘從略」之類的省略。
- 在命令行打印中文時先 `sys.stdout.reconfigure(encoding='utf-8')`，或把輸出寫入文件再用 Read 工具讀。
- 不要派生子智能體，不要使用瀏覽器。
