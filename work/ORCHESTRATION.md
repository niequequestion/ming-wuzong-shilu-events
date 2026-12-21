# 批次調度說明（給主控自己看的操作手冊）

目標：把《明武宗毅皇帝實錄》卷六至卷一百九十七全部抽取並回查乾淨。狀態在 `work/batch_state.json`（`volumes`：pending → extracting → extracted → fixing → clean；另有 failed／fixfail／stuck），總並發 `target_concurrency` = 19；**抽取優先**：抽取至少佔 `extract_floor`（默認 8）個名額，其餘名額才給補標（全書人物表越早彙齊，事後重開的卷越少）。

## 派補標時怎麼選

- 第一輪、或未決較多（> 5 條）的卷：新開一個補標員（下面的模板）。
- 未決很少（≤ 5 條）的卷：**先自己看**。多數是名字截字／撞字（「張忠」←「張忠淳」、「崇文」←「崇文門」）或官銜地名，主控直接在 `data/review/fixes/juan_NNN.json` 加一個對象（`{"entry": …, "skip_candidates": [...], "note": "理由"}`；確屬漏掛的寫 add_*＋persons_new），跑 `python -I pipeline/s6_fixcheck.py NNN` 看「自檢通過」，再 `done-fix N`。每卷只花幾千 token，比新開補標員（百萬級）便宜得多。要判斷的確複雜時才新開補標員。

## 每次收到子智能體完成通知時

1. **抽取完成**（任務名「抽取卷N事件」）：
   `python -I work/orch.py done-extract N`（核對狀態文件 PASS → 合併 s5 → 回查 s6 → 登記為 extracted 或 clean）
2. **補標完成**（任務名「補標卷N…」）：
   `python -I work/orch.py done-fix N`（可一次多個：`done-fix 6 7 9`；套用 s4b → 逐卷重跑單卷校驗 → 合併回查 → clean／extracted（再派一輪）／fixfail）
3. 然後 `python -I work/orch.py plan`，輸出 `{"fix": [...], "extract": [...]}`。**plan 已把這些卷標成 fixing／extracting，必須照單全部派出**；若某個沒派成，用 `python -I work/bstate.py set N extracted`（或 pending）改回。plan 派抽取前會自動跑 `work/refresh_known.py`，把全書已彙總的人物表注入該卷 `known_persons`（只動 pending 卷）。
4. 回覆用戶一小段進度即可（簡體中文），然後結束本輪，等下一個通知。

## 補標文件自檢不過時（done-fix 會把卷「扣下」，狀態仍是 fixing）

done-fix 先用 `pipeline/s6_fixcheck.py` 逐卷自檢（與 s6 逐名裁定同口徑）；不過的卷不套用，並印出「未覆蓋的候選／未登記的補掛人物／…」。
處理：用 SendMessage 把印出的幾行發給**同一個補標員**（它還保有上下文），原文：
> 補標文件自檢未通過：<貼上那幾行>。請只改 `data/review/fixes/juan_NNN.json` 裡出錯的對象，重跑 `python -I pipeline/s6_fixcheck.py NNN > work/fixcheck_N.log 2>&1`，用 Read 讀日誌，直到最後一行是「自檢通過」；然後只回覆一行。

它再報完成後，重跑 `done-fix N`。不想等它時也可以自己改補標文件（改完跑一次 `python -I pipeline/s6_fixcheck.py NNN` 確認）。

多個通知同時到達時，可以合併處理：先 done-extract 全部，再一次 done-fix 全部，再一次 plan，再一次派出。

## 派單提示詞（只換卷號）

抽取：
> 你是《明武宗毅皇帝實錄》事件抽取員。請嚴格按照作業說明 `pipeline/prompts/job_extract.md`（項目根目錄＝本倉庫所在目錄）處理**第 N 卷**（N=N，文件名中的 NNN 用 0NN）。先完整閱讀該作業說明和它指定的規範 `pipeline/prompts/extract_events.md`，再開始。完成後只回覆一行結果。

補標（第一輪）：
> 你是《明武宗毅皇帝實錄》回查補標員。請嚴格按照作業說明 `pipeline/prompts/job_fix.md`（項目根目錄＝本倉庫所在目錄）處理**第 N 卷**（N=N，文件名中的 NNN 用 0NN）。先完整閱讀該作業說明和它指定的規範 `pipeline/prompts/fix_events.md`，再開始。完成後只回覆一行結果。

補標（第二輪起，文件已存在）：
> 你是《明武宗毅皇帝實錄》回查補標員。請嚴格按照作業說明 `pipeline/prompts/job_fix.md`（項目根目錄＝本倉庫所在目錄）處理**第 N 卷**（N=N，文件名中的 NNN 用 0NN）的回查任務。這一卷已做過一輪，補標文件 `data/review/fixes/juan_0NN.json` 已存在，請在其中增補，不要覆蓋已有對象。先完整閱讀作業說明和它指定的規範 `pipeline/prompts/fix_events.md`，再開始。完成後只回覆一行結果。

子智能體類型一律 general-purpose。

收尾覆核（只換作業說明與份號 NN；輸入輸出目錄見上面「全書跑完後」）：
> 你是《明武宗毅皇帝實錄》人物表覆核員。請嚴格按照作業說明 `pipeline/prompts/job_namesake.md`（項目根目錄＝本倉庫所在目錄）處理**第 NN 份**：輸入 `data/review/namesake_review/in_NN.json`，輸出 `data/review/namesake_review/out_NN.json`。先完整閱讀作業說明，再開始。完成後只回覆一行結果。

其餘三種把作業說明換成 `job_junk.md`（目錄 junk_review）、`job_conflate.md`（目錄 conflate_review，自稱「覆核員（明史）」）、`job_geo.md`（目錄 geo_review，自稱「地名表考訂員（歷史地理）」）。

## 異常處理

- **fixfail**：補標套用後單卷校驗不過（多半是補掛了人物卻沒登記，或補掛了原文沒有的人名）。看 `data/extracted/juan_NNN.status.json` 的 problems，手工改 `data/review/fixes/juan_NNN.json`（補 `persons_new`，或改成 `remove_other`＋`skip_candidates`），再 `python -I work/orch.py done-fix N`。
- **failed**：抽取結果校驗不過。用 `python -I work/bstate.py set N pending` 改回待抽取，下一輪 plan 會重派（重派前把 `data/extracted/juan_NNN.json` 移走）。
- **stuck**：三輪補標後仍有未決。留到全書跑完再人工處理。
- **「停滯」報告**（no progress 15 分鐘）：多半是在一次寫出大文件，不要停它；卷八曾停滯 30 分鐘後正常完成。
- **多個子智能體同時停滯**（各卷 last-progress 幾乎同一時刻）：多半是電腦休眠。恢復步驟：
  1. TaskStop 停掉全部在跑的子智能體（否則它們醒後可能與新派的衝突）；
  2. 逐卷核對落盤狀態：`extracting` 的卷看 `data/extracted/juan_NNN.status.json` 是否 pass（是則 `done-extract`），否則把半成品移到 `work/sleep_partial/`、`bstate.py mark pending N…`；`fixing` 的卷跑 `pipeline/s6_fixcheck.py NNN`，通過則 `done-fix`，否則 `mark extracted`；
  3. `plan` 重派。
- s5／s6 報錯：看 `work/b_s5.log`、`work/b_s6.log` 尾部，修程序後重跑。

## 原卷缺「○」分條符號的卷（卷一百五十四至一百六十二）

站點錄文在這九卷沒有分條符號，每卷只剩 1–2 條（條內諸事全掛在朔日）。抽取員照舊處理（一卷一大條、拆成多個事件）；抽取完成後**不要直接 done-extract**，改走：
1. `python -I work/bstate.py set N resplit`（plan 不認得這個狀態，就不會派補標）；
2. `python -I pipeline/s2b_resplit.py N`：據句首干支重切條、重排事件。打印「跨條副本」的須人工改寫該事件的摘要／人物／地名；「未作分條點」逐個看：確屬條首而日序參差的（force）、日序相合而其實是附傳紀年的（reject）寫進 `data/review/resplit_overrides.json` 後重做；
3. `python -I pipeline/s3_worklist.py N`、`python -I work/refresh_known.py N`、`python -I pipeline/s4_check_juan.py N`；
4. `python -I work/orch.py done-extract N`，之後照常。
九卷全部處理完畢。重切出錯時 `python -I work/resplit_restore.py N…` 還原後重做（舊條、舊抽取、舊工作檔備份在 `work/resplit_backup/juan_NNN/`）。

## 全書跑完後（第一輪補標 197/197 乾淨之後）

順序是**先清洗人物表，再重掃補標**：重掃冒出的候選多半是人物表的髒數據造成的（詞語被登記成人物、人名截字、同名錯拆），
不先清洗，補標員得逐條解釋假候選。（以下各步 2026-12-20 已全部走過一遍；日後重做時照此順序。）

1. `python -I work/orch.py show` 確認第一輪沒有未完的卷；`resweep` 會把冒出候選的卷重新打開（extracted），這些卷留到第 3 步之後再派。
2. **人物表清洗**（全部通過 `data/review/person_overrides.json` 生效，由 `s5_merge.py` 套用；文件內「說明」寫了格式）：
   - 同名錯拆覆核：`work/namesake_prep.py` 出 `data/review/namesake_review/in_NN.json` → 覆核員（`pipeline/prompts/job_namesake.md`）出 `out_NN.json` → `python -I work/apply_reviews.py` 併入 `merge_class`。
   - 可疑人物覆核：`work/junk_prep.py` 出 `data/review/junk_review/in_NN.json` → 覆核員（`job_junk.md`）→ `apply_reviews.py` 併入 `delete`／`rename`。
   - 同名併人覆核（同一類別裡的同名異人）：`work/conflate_prep.py` 出 `data/review/conflate_review/in_NN.json` → 覆核員（`job_conflate.md`，自檢 `work/conflate_selfcheck.py NN`）→ `python -I work/apply_conflate.py` 併入 `split_at`（按事件編號分組；可重跑，重跑時先去掉上次生成的規則再重新生成）。
     **踩過的坑（2026-12-21）**：併回既有人物的規則（`conflate_redirect`）note 被換成主控依據後，舊版認不出是「生成的」，每重跑一次就多留一份副本（24 條規則各積到 4 份，s5 印的「同名另立或改掛」從 253 漲到 325）。數據不受影響（重複規則找不到可挪的事件），現已加 `generated` 標記並按 (姓名, 標籤, 目標) 認出舊副本清掉；`python -I work/dup_rules.py` → `work/dup_rules.txt` 可查重複。s5 的結果可重現：固定不同 `PYTHONHASHSEED` 各跑一遍，`persons.json` 字節相同，`events.jsonl` 只有個別事件的地點列表順序不同。
     併人的結果要再跑 `python -I work/conflate_crosscheck.py` → `work/conflate_crosscheck.txt`：覆核員分出來的組若屬別的類別，而表裡原本就有同姓名同類別的一號，可能是同一人。裁定寫進 `person_overrides.json`：併入已有的一號用 `conflate_redirect`（`{"name","tag","to","to_class","note"}`，可加 `to_tag`），確為另一人用 `conflate_keep_separate`。改完重跑 `apply_conflate.py`、`s5_merge.py`。
   - **併人覆核的三種疏漏**（2026-12-21 逐一核過；判斷前先看原文和《明史》本傳，複核員只看得到事件摘要）：
     1. 同一姓名按類別分了兩三份裁定，`apply_conflate.py` 舊版讓後一份蓋掉前一份（王佐、劉玉等 4 個姓名只生效一半）——已改成幾份的規則合在一張表裏。
     2. 覆核員分組清單裏沒列到的事件，默認留在原號。`python -I work/inspect_unlisted.py` → `work/inspect_unlisted.txt` 列出這些事件；絕大多數本來就是原號自己的，要管的是「留在原號、其實是別人」的：用 `conflate_move`（`{"name","tag","events"}`，挪到指定的組；如朱泰名下 13 條安邊伯事挪回許泰組）、`conflate_extra`（`{"name","label","class","events"}`，補列一組，可帶 `main` 給原號記身份）處理。
     3. 把一個人拆成兩三號。`python -I work/inspect_dup.py` → `work/inspect_dup.txt`（同名同類多號，帶首三個事件）；`python -I work/inspect_dup2.py 姓名…` → `work/inspect_dup2.txt` 列某人各號的全部事件。確屬一人的用 `conflate_redirect` 併回（杭雄、劉麟有《明史》本傳可證）。
     `conflate_redirect`／`conflate_move`／`conflate_extra` 寫在 `person_overrides.json`，由 `apply_conflate.py` 讀取後生成 `split_at` 規則；`set_note`（`{"name","tag","notes"}`）換掉原號裏混著同名別人履歷的抽取備註。`work/hand_fix_4.py` 是這一輪的全部裁定，可重複執行。
     **`apply_conflate.py` 會先核對事件編號都在當前 `events.jsonl` 裏**：有卷還在 fixing、s5 沒把它合進去時不要跑，否則那個卷的裁定整組被當成「編號對不上」撤掉（這次踩過，再跑一遍即恢復）。
     只書爵稱的宗室（徽王、荊王、鄭王）按在位之人併入其人（`rename`，或事件編號 `split_at`）；原文的「朱泰」「鄭王」改掛許泰、祐檡後，字面回查會兩頭誤報，列入 `sweep_exclude`（共 80 名）。給併入目標加「朱泰」「鄭王」別名同樣誤報，別加。
   - 卒後仍掛的核查：`python -I work/dead_check.py` → `work/dead_check.txt`（多數是追敘、追贈，少數是真併錯，逐個寫進 `split_at`）；`work/conflate_diag.py` 查多個卒條、籍貫不一。
   - 截字誤掛：`python -I work/trunc_diag.py`（事件掛了某人而原文只有更長的名字，如「馬永」之於「馬永成」）。
   - 診斷：`python -I work/person_diag.py` → `work/person_diag.txt`（候選名來源、疑似詞語、別名污染）。
   - 確有其人、名字卻是常用詞語的（十七、馬政、蘇民、夏言、方畧……）：寫進 `sweep_exclude`，全書回查不再把它們列為候選（共 80 名）。
   - 類型：神祇、先賢（新增類型，`schema.py`、`app/js/app.js` 的顏色表已加）；皇帝 `朱厚照` 設為 皇帝。一次事件也沒掛的人物由 `s5_merge.py` 自動剔除（不列入人物表）。
   - `s5_merge.py` 這一輪加的規則（都在程序裏，不靠人工裁定）：事件裏的稱呼 `as` 原文裏找不到時，改取該人物在原文裏出現的寫法，「得旨」「御批」之類不是稱呼的一律清空（322 處）；含標點、含本名的合寫（「大學士楊廷和」）、泛稱官銜不作別名；同名拆分後，各號的別名只留自己事件裏用過的稱呼（69 個歸位）；條文明書神祇而事件沒掛的補掛（9 處）；皇帝改名併入後事件補標 emperor。
     **教訓**：垃圾別名（「通政司右通」「御史紀功」這類官銜截字）曾經碰壓住回查的候選，清掉之後 s6 冒出 39 條「疑似未登記人名」——要修的是回查的官銜連寫識別（`s6` 的 `TITLE_RE` 取最長、`FRAG_WORDS`），不是把垃圾別名加回去。
   - `s4b_apply_fixes.py` 新補標鍵 `add_flags`（主體人物刪盡後標 `no_person`）。手改補標文件時，同一（條，事件）只能有一個對象，就地增補。順帶記兩處手改：`WZ046-049`「學士儲」是梁儲不是儲巏、`WZ182-006/012`「魏國公徐俌」依「其後同一爵號指繼承人」之例掛徐鵬舉（as 徐俌）。
3. **地名考訂**：`work/geo_prep.py` 出 `data/review/geo_review/in_NN.json` → 考訂員（`job_geo.md`，自檢 `work/geo_selfcheck.py NN`）出 `out_NN.json` → `python -I work/geo_rows.py` 生成 `pipeline/gazetteer/rows_d.py` 與 `data/review/place_overrides.json`（not_place）→ `python -I pipeline/gazetteer/build_seed.py`。
   主控補正寫在 `data/review/geo_hand.json`（`geo_rows.py`、`build_seed.py` 會讀）：`rows` 著錄考訂員判為非地名而按體例應收的（區域泛稱按 region 精度、京師衙署）；`not_place_undo` 從非地名清單撤回；`drop` 撤銷考訂員的坐標（各地皆有的泛稱）；`alias_of` 把名字掛成已有地名的別名。
4. **回查口徑**（都在 `pipeline/s6_check_coverage.py`，改時對照著看）：
   - 人物：名字嵌在更長的已登記人名裡（「李端」→「李端澄」）、或與本條已掛人物的名字交疊的（「宣寧王成鈷」之於「王成」），不算漏掛。
   - 地名：只留最長匹配，與更靠左的出現位置交疊的不算（「陜西固原」不另算「西固」）；只按布政司、地區合稱、外族著錄的名字（兩廣、江南、女直）多見於官銜差遣，不作候選；京營營名、藩府（遼府、寧化王府）按機構處理；`lex_ambiguous.json` 裡的詞只認強錨點（後接府州縣衛等、前接趨止征戰動詞或政區名）。
   - 字形：`s5_merge.py` 的 `CHAR_FIX` 補了「献→獻」。地名表裡同一地的重複著錄（坐標相差半度以內）不算重名。
5. 重跑 `python -I pipeline/s5_merge.py`、`python -I pipeline/s6_check_coverage.py`，然後 `python -I work/orch.py resweep`、`plan`，照常派補標。剩下多的時候一組 3–11 卷派一個補標員（分組見 `work/fix_groups.txt` 的做法：按卷序連續分組、條目數相近），
   先 `python -I work/bstate.py mark fixing N…` 把全部有任務的卷標成 fixing，派完後逐卷 `bstate.py agent N <agentId>` 登记。多卷補標的派單提示詞：
   > 你是《明武宗毅皇帝實錄》回查補標員。請嚴格按照作業說明 `pipeline/prompts/job_fix.md`（項目根目錄＝本倉庫所在目錄）及其指定規範 `pipeline/prompts/fix_events.md`，逐卷處理**第 A、B、… 卷**（共 k 卷）的回查任務；卷號 N 在文件名中寫作 0NN（三位卷號的卷直接寫 NNN）。這些卷都已做過一輪，補標文件 `data/review/fixes/juan_0NN.json` 已存在：只在其中增補，不要覆蓋、刪除或改寫已有對象（已有的 skip_candidates、add_*、persons_new、note 一律保留）。每一卷依次做：① 用 Read 讀任務清單 `data/review/fix_tasks/juan_NNN.json`（只列出還沒裁定的條和候選名）；② 逐條對照原文判斷每個候選名：確屬漏掛／漏繫的用 add_main／add_other／add_places 補上（補掛的人不在本卷詞表時補 persons_new），不補的把候選名**原樣複製**進該條對象的 skip_candidates 並在 note 寫明理由；③ 跑 `python -I pipeline/s6_fixcheck.py NNN > work/fixcheck_NNN.log 2>&1`，用 Read 讀日誌，直到最後一行是「自檢通過」；④ 再做下一卷。先完整閱讀作業說明和規範，再開始。不得運行 s4b、s5、s6，不得改 `data/extracted/`。全部卷都自檢通過後只回覆一行結果：列出每一卷的任務條數與「自檢通過」。

   反覆到 `resweep` 的 `reopened` 為空。補標員在跑的時候**不要手動跑 s6**（它會重寫任務清單）；s5 可以跑。
6. 收尾核查：`dead_check.py` 再跑一次；`python -I work/fix_empress.py scan` 全卷，有殘留則 `apply` 在源頭套用後再派補標（掃描器只認「原文無孝肅而掛了孝肅太皇太后」，有例外：卷二 WZ002-018 的「聖祖母之奉」是孝宗尊奉祖母周太后，掛孝肅無誤；卷三十一 WZ031-083「周太后宮」即孝肅，只改稱呼為皇太后；忌辰條卷一一〇、一二二祭裕陵者也是孝肅）；`person_diag.py` 看別名污染；
   `noattach_diag.py` → `work/noattach_diag.txt` 看掛了人而原文無其名的（A＝稱呼原文沒有、B＝原文的稱呼是另一個已登記人物的名字、最可疑、C＝寫法不同）；`work/verify_6d.py` 把這一輪的各項改動逐一驗一遍（打印 ok）。
   併人、改掛之後 B 類會多出預期中的幾條（原文「朱泰」掛了許泰、「鄭王」掛了祐檡／朱祐枔、「徐俌」掛了徐鵬舉、「忠順王」掛了陝巴），核對後無需處理。
   改過 `person_overrides.json`、`apply_conflate.py`、`s5_merge.py` 之後的固定順序：`apply_conflate.py` → `s4b_apply_fixes.py`（改過補標文件的卷）→ `s5_merge.py` → `s6_check_coverage.py` → `orch.py resweep`、`plan`；`plan` 裏 fixing 的卷 `orch.py done-fix N…` 恢復乾淨。
7. `python -I pipeline/s7_build_app.py` 重建軟件數據；瀏覽器覆核。
8. 更新 `明武宗實錄數字化整理報告.md`、`README.md` 為全書版；隨機抽 20 個事件對照原文。報告須如實寫明：卷一五四至一六二錄文無分條符號，由程序據句首干支重切（`data/reports/resplit_report.json`），其中日期參差而照錄原文的條、人工裁定不作分條點的附傳紀年各幾處；人物表清洗做了哪些（覆核份數、合併／刪除／另立各多少、拿不準多少）；地名考訂了多少、未定多少；同名異人仍有未分開的可能。

## 看日誌、判停滯

- 終端顯示中文會亂碼：`python -I work/tail.py <日誌> [行數]` 把尾部寫進 `work/inspect_176.txt`，再用 Read 讀。
- 「停滯 15 分鐘」報告只有一兩個子智能體時，多半是在等一次很長的生成（晚高峰接口很慢，一個請求十幾分鐘），看 `work/` 下最近修改的文件確認還有落盤即可。
- 很多個子智能體同時停滯：先判斷是不是電腦休眠——`powershell -NoProfile -ExecutionPolicy Bypass -File work/power_check.ps1`（查 Windows 電源事件、最後一次喚醒、網絡）。有休眠記錄才按上面「異常處理」的步驟停掉重派；沒有記錄就是接口慢，等。
- `python -I work/watch_changes.py [分鐘]` 盯著三個覆核目錄和 `work/`，有任何落盤立刻退出；到時限仍無動靜退出碼 1（放在後台跑，退出時會收到通知）。
