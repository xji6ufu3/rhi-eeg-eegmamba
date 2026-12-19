# 資料規格與隱私

## 1. 目錄配置

```
data/
  raw/sub-XX/            原始 EEG 與實驗程式輸出 (不覆寫)
  derivatives/sub-XX/    前處理後資料、片段、特徵快取
results/
  sub-XX/                單一受試者的圖表與 JSON
  summary_*.csv / .md    跨受試者彙整
models/
  pretrained_EEGMamba.pth   第三方權重 (scripts/00_download_weights.py 下載)
```

路徑在 `config/analysis.yaml` 的 `paths`，皆相對於專案根目錄。受試者編號 `1`、`01`、`sub-01` 都會正規化為 `sub-01`。

## 2. 原始資料 (`data/raw/sub-XX/`)

| 檔案 | 產生者 | 內容 |
|---|---|---|
| `sub-XX_task-rhi_eeg.<ext>` 或 CURRY 原檔 | CURRY | EEG。支援 `.cdt` / `.dat`、`.fif`、`.edf`、`.bdf`、`.set`、`.vhdr`；必須保留 trigger |
| `sub-XX_task-rhi_events.csv` | `run_experiment.py` | 事件紀錄，每列即時寫入 |
| `sub-XX_task-rhi_ratings.csv` | `run_experiment.py` | 問卷作答 (整場不做問卷時可能沒有此檔) |
| `sub-XX_task-rhi_schedule.json` | `run_experiment.py` | 產生時間、完整實驗設定、條件順序 |

### events.csv 欄位

| 欄位 | 說明 |
|---|---|
| `subject` | 受試者代號 |
| `block` | block 編號 (1–15，預設設定) |
| `round` | 輪數 |
| `hand` | 刺激手，`R` 或 `L` |
| `viewed` | 觀看的手，`Own` / `Other` / `Print` |
| `event` | 事件名稱，例如 `exp_start`、`block_start`、`tap_press`、`question_skipped`、`aborted` |
| `code` | 送出的 trigger 碼；沒送的事件為空 |
| `t` | 實驗時鐘 (秒)。**每次啟動實驗程式都從 0 重新開始** |
| `wall_time` | 牆鐘時間 |

讀入時 (`io.read_log`) 會新增 `run` 欄：每個 `exp_start` 開啟一個新的 run，同一 run 內的 `t` 才可比較；`aborted` 列會被移除。

### ratings.csv 欄位

`subject, block, round, hand, viewed, item, rating, t`。同一個 (block, item) 若有多筆 (中斷後重做問卷)，保留最後一筆。

## 3. 衍生資料 (`data/derivatives/sub-XX/`)

| 檔案 | 步驟 | 內容 |
|---|---|---|
| `sub-XX_events_aligned.csv` | 02 | events.csv 加上 `eeg_time` (EEG 時間軸，秒) |
| `sub-XX_blocks.csv` | 02 | 每個 block 一列：`block, round, hand, viewed, tap_on, block_end, rest_start, rest_end` |
| `sub-XX_prep_raw.fif` | 02 | 前處理後連續 EEG：32 通道固定順序、200 Hz、平均參考 |
| `sub-XX_ica.fif` | 02 | 擬合後的 ICA，供重新檢視 |
| `sub-XX_segments.npz` | 03 | `X`：(N, 32, 800) float32，單位 µV，200 Hz；`ch_names` |
| `sub-XX_segments.csv` | 03 | 每個片段一列：`block, round, hand, viewed, kind (tap/rest), label, seg_idx, t_in_block, onset_s, ptp_uv, bad` |
| `sub-XX_tap-epo.fif` | 03 | press-locked epochs；**只有** `epoching.press_locked: true` 時才產生，預設不產生 |
| `sub-XX_emb_<region>.npz` | 06 | EEGMamba 特徵快取，A：(N, 200)、B：(N, C×200)；附權重檔指紋，換權重自動重算 |

EEGMamba 的輸入是 `X.reshape(N, 32, 4, 200) / 100`，也就是 32 通道 × 4 個 1 s patch × 200 點。

## 4. 結果 (`results/`)

| 位置 | 內容 |
|---|---|
| `results/sub-XX/preprocess_report.json` | 壞通道、ICA 排除成分、對齊資訊 |
| `results/sub-XX/` 內的圖與 JSON | 頻帶功率地形圖、置換 F 檢定、tap vs rest、PSD、解碼準確率地形圖 / 時間曲線、分類結果 |
| `results/summary_classification.csv` / `.md` | 任務 × 模型 × 受試者的 balanced accuracy、kappa、置換 p |
| `results/summary_stats.csv` | 顯著的通道 × 頻帶效應、tap vs rest、問卷 |

模擬受試者使用編號 90 / 91，其結果不屬於真實資料。

## 5. 隱私與資料處理規則

本專案涉及人類受試者的 EEG，規則如下：

1. **目前的版本控制政策 (2026-12-17 組員修改 `.gitignore` 後的現況)：**
   - `.gitignore` 已把 `data/` 的排除規則註解掉，目前只排除 `results/` 與 `models/*`。**`data/` 下的任何檔案都不再被自動忽略。**
   - 組員刻意把 `data/raw/sub-01/` 的行為紀錄 (`events.csv`、`ratings.csv`、`schedule.json`) 提交進 repo，以便共享。這些檔案只有 `sub-XX` 代號，沒有姓名。
   - **EEG 原檔 (`.cdt`、`.cdt.ceo`、`.cdt.dpo`、`.edf`、`.bdf`、`.fif`)、`data/derivatives/` 與 `results/` 仍不應提交**：檔案大、屬人類受試者資料，且由它們衍生的檔案同樣敏感。這一點**尚待團隊確認**；確認前請當作「不提交」。
   - 建議的做法是讓 `.gitignore` 只放行行為紀錄，其餘仍排除，例如保留 `data/derivatives/` 與 EEG 副檔名的排除規則。修改 `.gitignore` 前先與組員討論。
2. **`.gitignore` 現在幾乎不會替你擋任何資料。** 不要 `git add .` 或 `git add -A`；先 `git status`，只 `add` 明確的檔案。專案根目錄下另開的資料夾 (例如存放 CURRY 原檔的資料夾) 同樣不會被忽略。模擬受試者 (`sub-90`、`sub-91`、`sub-99`) 的資料也不需要提交。
3. 受試者只用 `sub-XX` 代號，檔名、CSV、報告都不寫姓名。對照表另外保存，不放在 repo。
4. 同意書與紀錄表 (含慣用手、年齡、睡眠時數) 另存，不放在 repo。
5. 原始檔不覆寫；EEG 檔與 `data/raw/sub-XX` 的 CSV 一起備份至少兩份 (不要只靠 git，因為 EEG 檔不提交)。
6. 若不該提交的資料 (EEG 原檔、含姓名的檔案) 不慎提交或推送過，單純刪檔不夠，歷史紀錄仍包含它；須清理 git 歷史 (包含遠端) 並通知組員與課程負責人。
7. 第三方權重放在 `models/`，不進版本控制；來源與授權見 `scripts/00_download_weights.py` 與 README 的參考文獻。
