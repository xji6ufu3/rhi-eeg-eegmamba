# 錄製當天 SOP

給實驗者使用的操作手冊。參數意義見 [CONFIGURATION.md](CONFIGURATION.md)，trigger 細節見 [TRIGGERS.md](TRIGGERS.md)。

## 1. 前一天

- [ ] 筆電充電；列印紀錄表 (第 5 節) 與同意書
- [ ] 準備隔板、協助者 (給 Other 條件)、彩色手部照片面紙盒 (給 Print 條件)、戳棒
- [ ] 在分析電腦上跑通自動驗收：`py scripts/99_smoke_test.py`，5 項全部 PASS
- [ ] 在實驗電腦上彩排一次：`python experiment/run_experiment.py --sub 99 --simulate --speed 30`
- [ ] 確認 `config/experiment.yaml` 的 `hand` (左 / 右) 與當天受試者要刺激的手一致

## 2. 到場後

1. 開 CURRY，戴電極帽、上膠，阻抗依助教標準。
2. 記錄實際取樣率、參考電極與**實際通道名稱**；若與 `config/analysis.yaml` 的 `channels` 不同，事後要修改。
3. 測試 trigger：

   ```powershell
   python experiment/test_trigger.py --backend parallel --address 0x3FF8
   ```

   在 CURRY 確認 16 個測試碼全部出現、順序正確、間隔約 1 s。若沒有平行埠，改用 `--backend serial --port COM3`。
4. 確認正式設定使用真實 trigger：`config/experiment.yaml` 的 `trigger.backend` 改成 `parallel`，或之後的指令加 `--trigger parallel`。**沒有這一步，EEG 裡不會有 marker。**

## 3. 正式錄製

1. 在 CURRY 開始錄製。
2. 執行：

   ```powershell
   python experiment/run_experiment.py --sub 1 --trigger parallel
   ```

   換左手加 `--hand L`；整場不做問卷加 `--no-questionnaire`。
3. 確認畫面顯示的 Trigger 類型是 `ParallelTrigger`，再按 `space` 開始。
4. 每個 block：
   - 依畫面指示佈置該條件 (Own / Other / Print)，佈置完成按 `space`。
   - 受試者注視眼前的手、身體不動。
   - 實驗者依 beep 同步戳受試者的手與觀看的手 (高音按壓、低音放開)，共 60 s。
   - 問卷：受試者口頭回答，實驗者輸入 1–7；按 `S` 跳過該 block 剩下的題目。
   - 甩手 30 s，再靜止 30 s。
5. 全部 block 結束後，畫面提示可停止 CURRY 錄製。

## 4. 異常處理

| 狀況 | 處理 |
|---|---|
| 受試者咳嗽、移動、不適 | 在紀錄表記下 block 編號與時間；之後分析會以峰對峰門檻剔除明顯雜訊片段 |
| trigger 沒亮 (CURRY 沒收到 marker) | 繼續錄製並記下 block 編號；CSV 仍有完整紀錄，事後可用 `--offset` 或 EXP_START 備援對齊，見 TRIGGERS.md 第 5.1 節 |
| 程式當機或必須中止 | 按 `Esc`。**CURRY 保持錄製**，不要停止 |
| 要續跑 | `python experiment/run_experiment.py --sub 1 --trigger parallel --start-block <被中斷的 block>`。若有用 `--hand` 或 `--no-questionnaire`，續跑時也要加同樣的參數 |
| 想中途換另一隻手 | 不行：同一位受試者整場只能用同一隻手，程式會拒絕 |

## 5. 錄製後

1. 停止錄製、存檔；若 CURRY 檔無法直接讀取，匯出 EDF / BDF 並保留 trigger 通道。
2. 把 EEG 檔與 `data/raw/sub-XX/` 的 CSV 放在同一資料夾，並**備份兩份**。
3. **當天**執行檢查，確認對齊無誤後再讓受試者離開 (必要時補錄)：

   ```powershell
   py scripts/01_inspect_raw.py --sub 1
   ```

   通過條件：通道齊全、`alignment method = triggers`、殘差 < 20 ms。
4. **EEG 檔不要提交到 git**；行為紀錄 CSV 是否提交依 [DATA_SPEC.md](DATA_SPEC.md) 第 5 節的現況。`.gitignore` 現在不擋 `data/`，提交前先 `git status`。

## 6. 紀錄表

| 欄位 | 填寫 |
|---|---|
| 受試者代號 / 日期 / 實驗者 | |
| 刺激手 (R / L) | |
| 慣用手 / 年齡 / 睡眠時數 | |
| 取樣率 / 參考電極 / 阻抗 | |
| CURRY 檔名 | |
| trigger 測試結果 (16 碼是否全出現) | |
| 異常事件 (block、時間、描述) | |
| 壞通道 (現場觀察) | |
| 是否中斷續跑 (從哪個 block) | |
