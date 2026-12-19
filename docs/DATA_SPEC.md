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
| EEG 檔 (副檔名 `.cdt` / `.dat`、`.fif`、`.edf`、`.bdf`、`.set`、`.vhdr`) | CURRY | EEG；必須保留 trigger。`io.find_eeg_file` 取該資料夾內第一個符合副檔名的檔案，檔名不限 |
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

## 5. 隱私與資料處理

- 本專案只有 2 位受試者 (其中 1 位是組員)，兩位都同意把資料上傳到 GitHub，未來也不會增加受試者。因此 `data/` 下的資料可以提交到 repo。
- 這個同意只涵蓋這 2 位受試者。**若日後增加受試者，須重新取得同意並重新檢討本節。**
- 檔名與 CSV 以 `sub-XX` 代號識別受試者。
- **檔案大小**：真實的 CURRY 原檔 `Acq 2026_12_17_1016.cdt` 約 308 MB，超過 GitHub 單檔 100 MB 的上限，不能用一般的 `git push` 上傳 (需要 Git LFS 或其他儲存方式)。目前 repo 內的真實資料只有 `data/raw/sub-01/` 的行為紀錄 CSV 與 schedule.json。
- 模擬受試者 (`sub-90`、`sub-91`) 與彩排資料 (`sub-99`) 由 `scripts/99_smoke_test.py` 產生，`data/derivatives/` 由分析腳本產生；它們可以重新產生，不需要提交。
- `.gitignore` 目前只排除 `results/` 與 `models/*`；`data/` 的排除規則已被註解掉。
- 第三方權重放在 `models/`，不進版本控制；取得方式見 `scripts/00_download_weights.py`。
- 原始檔不覆寫。
