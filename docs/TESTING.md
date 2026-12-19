# 測試與驗收

專案沒有單元測試框架 (pytest)。品質保證靠三層：模擬彩排、端對端自動驗收、現場硬體測試。**錄製真實資料前，T1–T6 必須全部通過。**

## 1. 驗收項目

| ID | 測試 | 指令 | 通過標準 |
|---|---|---|---|
| T1 | 環境與權重 | `py scripts/00_check_env.py` | `ENVIRONMENT OK`，權重 strict 載入 |
| T2 | 實驗彩排 | `py experiment/run_experiment.py --sub 99 --simulate --speed 30` | 15 個 block、150 筆 `tap_press` 紀錄、有 `exp_end` |
| T3 | 已知效應找回 | `py scripts/99_smoke_test.py` (sub-90) | BP + LDA 的 `viewed` 準確率 > 0.6 |
| T4 | 無效應不洩漏 | `py scripts/99_smoke_test.py` (sub-91) | BP + LDA 的 `viewed` 準確率 < 0.55 |
| T5 | 正向對照 | `py scripts/99_smoke_test.py` | tap vs rest > 0.8；置換 F 檢定在正確腦區找到顯著通道 |
| T6 | trigger 硬體 | `python experiment/test_trigger.py --backend parallel` | CURRY 收到 16 個碼且順序正確 |
| T7 | 真實資料對齊 | `py scripts/01_inspect_raw.py --sub N` | `alignment method = triggers`，殘差 < 20 ms，通道齊全 |

T2 到 T5 可在沒有任何硬體的分析電腦上執行；T6 與 T7 需要實際器材與錄好的資料。

## 2. 自動驗收 `99_smoke_test.py`

```powershell
py scripts/99_smoke_test.py
```

在一般筆電 CPU 上約需 5–15 分鐘。它依序：

1. 以主控台模式、200 倍速跑一遍實驗程式，檢查 CSV 紀錄是否完整；
2. 產生**有**植入條件差異的模擬受試者 (sub-90)，跑完整分析，檢查能找回效應；
3. 產生**沒有**植入差異的受試者 (sub-91)，檢查準確率維持在機率水準 (確認交叉驗證沒有資料洩漏)；
4. 檢查 tap vs rest 正向對照與置換 F 檢定。

共 5 項檢查，全部印出 PASS 才算通過。參考實測值：有效應 0.95、無效應 0.23、正向對照 0.93 (取自 README 的驗證紀錄，會隨程式與環境變動)。

模擬資料由 `rhi_eeg/synthetic.py` 產生，依照真實實驗的時間軸與 trigger 碼，並加入時鐘漂移、眨眼與 60 Hz 雜訊。也可單獨產生：

```powershell
py scripts/01_make_synthetic.py --sub 90 --effect 1.0 --hand L
```

`--effect 0` 表示沒有條件效應，準確率應落在機率水準；若不是，代表分析流程有洩漏。

## 3. 這些測試**不能**證明的事

- 模擬資料無法反映 EEGMamba 預訓練表徵在真實 EEG 上的品質。
- 驗證的是流程正確與無洩漏，不是科學結論。
- 沒有自動化測試覆蓋真實 CURRY 檔的讀取；這一項靠 T7 在真實資料上驗證。
- 權重尚未下載時，EEGMamba 模型會以隨機權重跑通流程，結果接近機率值屬預期；下載權重後須重跑 T1 與步驟 06。

## 4. 修改程式後該跑什麼

| 修改範圍 | 至少重跑 |
|---|---|
| `event_codes.py`、`schedule.py`、`run_experiment.py`、`triggers.py` | T2、T3 (排程與碼表被多處匯入)、T6 |
| `io.py` (讀檔 / 對齊) | T3、T7 |
| `preprocess.py`、`epoching.py`、`features.py` | T3–T5 |
| `stats.py`、`decoding.py`、`classify.py`、`foundation.py` | T3–T5，特別是 T4 (洩漏) |
| 設定檔預設值 | T2–T5 |
| 只改文件 | 不需要 |

提交前請確認驗收通過，並在 commit 訊息或 PR 說明寫明跑了哪些項目。
