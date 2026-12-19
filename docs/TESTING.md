# 測試與驗收

repo 裡沒有單元測試檔 (沒有 pytest 之類的測試程式)。驗證靠 `scripts/99_smoke_test.py` 的端對端自動驗收、實驗程式的模擬模式，以及現場的 trigger 與對齊檢查。

## 1. 驗收項目

| ID | 測試 | 指令 | 通過標準 |
|---|---|---|---|
| T1 | 環境與權重 | `py scripts/00_check_env.py` | 印出 `ENVIRONMENT OK`；權重 strict 載入成功 |
| T2 | 實驗程式彩排 | `py experiment/run_experiment.py --sub 99 --simulate --speed 30` | 程式跑完不報錯；CSV 寫入 `data/raw/sub-99/` |
| T3 | 自動驗收 | `py scripts/99_smoke_test.py` | 印出 `ALL PASS` (5 項檢查，見第 2 節) |
| T4 | trigger 硬體 | `python experiment/test_trigger.py --backend parallel` | CURRY 收到 16 個碼且順序正確 |
| T5 | 真實資料對齊 | `py scripts/01_inspect_raw.py --sub N` | `alignment method = triggers`，殘差 ≤ 20 ms (超過會印 `[!!] residual > 20 ms`)；config 通道在檔案中齊全 |

T1–T3 不需要 EEG 器材；T4 與 T5 需要實際器材與錄好的資料。

## 2. 自動驗收 `99_smoke_test.py`

```powershell
py scripts/99_smoke_test.py
```

腳本的 docstring 估計在一般筆電 CPU 上約需 5–15 分鐘。5 項檢查，全部 PASS 才會印 `ALL PASS`：

| # | 檢查 | 通過條件 (取自程式) |
|---|---|---|
| 1 | 實驗程式彩排：以 `--simulate --speed 200 --start-block <倒數第 3 個 block>` 只跑最後 3 個 block | `tap_press` 恰好 30 筆，且有 `exp_end` |
| 2 | 有植入條件差異的模擬受試者 (sub-90，`--effect 1.0`) | BP + LDA 的 `viewed` 準確率 > 0.6 |
| 3 | 沒有植入差異的模擬受試者 (sub-91，`--effect 0.0`) | BP + LDA 的 `viewed` 準確率 < 0.55 (確認沒有洩漏) |
| 4 | 正向對照 (sub-90) | BP + LDA 的 `tap_vs_rest` 準確率 > 0.8 |
| 5 | 置換 F 檢定 (sub-90) | 在 FWER 校正後找到至少一個顯著通道 |

注意：

- 檢查 2–5 針對 `config/experiment.yaml` 的 `hand` (R 或 L)。
- 分析以 `run_pipeline.py --fast` 跑 (置換次數較少)。
- 腳本會**刪除** `data/raw/sub-99/` 內符合 `sub-99_task-rhi_*.csv` 的檔案後重新產生，並寫入 `data/raw/sub-90`、`sub-91`、`data/derivatives/` 與 `results/`。**不要把真實受試者編為 90、91 或 99。**

模擬資料由 `rhi_eeg/synthetic.py` 產生，也可單獨產生：

```powershell
py scripts/01_make_synthetic.py --sub 90 --effect 1.0 --hand L
```

`--effect 0` 表示沒有條件效應，準確率應落在機率水準；若不是，代表分析流程可能有洩漏。

## 3. 這些測試證明與不證明的事

- 證明的是流程能跑通、能在植入已知效應時找回它、沒有效應時不洩漏。
- 模擬資料無法反映 EEGMamba 預訓練表徵在真實 EEG 上的品質 (README「已知限制」)。
- 沒有針對真實 CURRY 檔讀取的自動化測試；那一項靠 T5 在真實資料上檢查。

## 4. 修改程式後建議重跑的項目 (建議，非強制規定)

| 修改範圍 | 建議重跑 |
|---|---|
| `event_codes.py`、`schedule.py`、`run_experiment.py`、`triggers.py` | T2、T3、T4 |
| `io.py` (讀檔 / 對齊) | T3、T5 |
| `preprocess.py`、`epoching.py`、`features.py` | T3 |
| `stats.py`、`decoding.py`、`classify.py`、`foundation.py` | T3，特別是檢查 3 (洩漏) |
| 只改文件 | 不需要 |
