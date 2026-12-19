# 疑難排解

## 實驗電腦

| 症狀 | 原因與處理 |
|---|---|
| 啟動時 `UnicodeDecodeError` (建立音效時) | 繁體中文 Windows 預設編碼是 cp950，PsychoPy 讀自己的 UTF-8 檔會失敗。`run_experiment.py` 會自動以 `python -X utf8` 重新啟動；若你繞過它直接匯入模組，請自己加 `-X utf8` |
| `Could not open the trigger port` | 位址或驅動錯誤。到裝置管理員確認平行埠位址，修改 `trigger.parallel_address`；先用 `--trigger dummy` 確認程式本身沒問題 |
| 程式跑完但 CURRY 沒有 marker | 多半是 `trigger.backend` 還是預設的 `dummy`。畫面開頭會顯示 `Trigger: <類型>`，正式錄製前確認是 `ParallelTrigger` |
| `already has data for hand X ... but this run uses Y` | 同一位受試者整場只能刺激一隻手。檢查 `--hand` 或 `experiment.yaml` 的 `hand`；續跑時要沿用原本的手 |
| 實驗突然結束 | 錯誤訊息會印出 (含 traceback)，CSV 會記錄 `aborted`。依訊息 `Resume with --start-block <被中斷的 block>` 續跑 |

## 分析電腦

| 症狀 | 原因與處理 |
|---|---|
| `python` 找不到 MNE | 電腦有多個 Python (MSYS2、Anaconda 等)。在 Windows 改用 `py`，它會指到安裝了套件的那個 |
| 權重下載失敗 | 從 Hugging Face `weighting666/EEGMamba` 手動下載 `pretrained_EEGMamba.pth`，放到 `models/`，再跑 `00_check_env.py` |
| 找不到 EEG 檔 | 檔案副檔名須是 `.cdt .dat .fif .edf .bdf .set .vhdr` 之一，且與 CSV 放在 `data/raw/sub-XX/`。CURRY 檔讀不進 MNE 時，從 CURRY 匯出 EDF / BDF 並保留 trigger 通道 |
| 缺少 config 通道 | `01_inspect_raw.py` 會列出缺少的通道。實際名稱與 `analysis.yaml` 的 `channels` 不同時，修改該清單 (順序必須固定且所有受試者一致) |
| `Cannot align: EEG block-start codes ... != CSV ...` | EEG 裡的 block 起始碼與 CSV 不一致 (marker 漏掉、多出、順序不同)。先看 `01_inspect_raw.py` 列出的各碼次數；對不起來時用 `--offset <EEG 中 exp_start 的時間(秒)>`，見下一列 |
| `The log has N runs (the experiment was resumed) but ...` | 續跑過的紀錄無法用單一 offset 對齊。需先修正 marker 清單 (例如補回漏掉的 trigger) 再重跑 |
| `WARNING: aligned by a constant offset` | 使用了備援對齊 (固定偏移，沒有校正漂移)。須目視檢查，並在報告中註明 |
| 對齊殘差 > 20 ms | `01_inspect_raw.py` 會印出 `residual > 20 ms: some triggers may be missing or delayed`，表示可能有 trigger 遺失或延遲，先檢查 EEG 裡各碼的次數 |
| ICA 排除了不該排的成分 | 02 的 ICA 成分圖須人工確認，用 `--ica-exclude 0 3` 覆寫，`--bads T7` 手動加壞通道，再重跑 02 之後的步驟 |
| 改了設定但結果沒變 | 各步驟的輸出在 `data/derivatives/`，須從受影響的步驟重跑：`run_pipeline.py --from N`。EEGMamba 特徵另有快取，換權重會自動重算 |
| 分類準確率高得不合理 | 先跑 `99_smoke_test.py` 的第 3 項檢查 (沒有植入效應時準確率應 < 0.55)；確認交叉驗證以 round / block 為單位，沒有以片段為單位 |

## 回報問題時請附上

- 執行的完整指令與完整錯誤訊息
- `01_inspect_raw.py` 的輸出 (通道、各 trigger 碼次數、對齊殘差)
- Python、MNE、PyTorch 版本 (`py scripts/00_check_env.py` 會印出)
