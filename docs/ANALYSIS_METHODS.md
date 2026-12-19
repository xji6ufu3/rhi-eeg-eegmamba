# 分析方法

參數的實際數值見 [CONFIGURATION.md](CONFIGURATION.md)，檔案格式見 [DATA_SPEC.md](DATA_SPEC.md)。

## 1. 步驟總覽

| 步驟 | 指令 | 輸入 | 輸出 |
|---|---|---|---|
| 00 | `00_check_env.py`、`00_download_weights.py` | | 環境檢查、權重 |
| 01 | `01_inspect_raw.py --sub N` | 原始 EEG + CSV | 通道、trigger 次數、對齊殘差、QC 圖 |
| 02 | `02_preprocess.py --sub N` | 原始 EEG + CSV | 對齊事件、前處理後連續 EEG、ICA |
| 03 | `03_epoch.py --sub N` | 前處理後 EEG | 4 s 片段 `(N, 32, 800)` |
| 04 | `04_stats.py --sub N` | 片段 | 置換 F 檢定、正向對照、PSD、問卷 |
| 05 | `05_decoding.py --sub N` | 片段 | 通道 / 頻帶 / 腦區 / 時間位置解碼 |
| 06 | `06_classify.py --sub N` | 片段 | BP vs EEGMamba 分類與置換檢定 |
| 07 | `07_summary.py --sub N M` | 各受試者結果 | 報告用彙整表 |

`run_pipeline.py --sub 1 2` 依序跑 02 → 07，遇到第一個錯誤就停止；`--from` / `--to` 只跑一段，`--fast` 減少置換次數 (僅供快速檢查)。每一步也可單獨執行，參數說明見各檔開頭的 docstring。

## 2. 方法與理由

| 項目 | 方法 | 理由 |
|---|---|---|
| 通道 | `analysis.yaml` 固定 32 通道順序；名稱不分大小寫對應 | EEGMamba 沒有電極身分嵌入，空間資訊靠通道順序，所有受試者必須一致 |
| 濾波 | 60 Hz notch (含諧波)；0.3–75 Hz 帶通 | 與 EEGMamba 預訓練一致；台灣市電 60 Hz |
| 重取樣 | 200 Hz | EEGMamba 每個 patch = 1 s = 200 點 |
| 壞通道 | log 標準差 robust z > 5 或平坦者內插；可 `--bads` 手動加 | 避免單一通道主導特徵 |
| ICA | 20 成分，1 Hz 高通副本擬合；以 EOG (沒有則 Fp1 / Fp2) 自動找眨眼成分；可用 `--ica-exclude` 覆寫 | 去除眼動；**須人工看成分圖確認** |
| 參考 | 平均參考 | 與預訓練資料處理相容 |
| 片段剔除 | 峰對峰 > 250 µV 標為 bad，不進統計與分類 | 去除殘餘動作雜訊 |
| 切段 | 每個 block 的 20–60 s 切成 10 段 4 s；靜止期丟前 5 s 後切段 | 前 20 s 為 induction；靜止期當正向對照 |
| 頻帶 | delta 1–4、theta 4–8、alpha/mu 8–13、beta 13–30、gamma 30–45 Hz | RHI 文獻報告 alpha / beta 降低；gamma 需注意 EMG |

## 3. 統計 (步驟 04)

- **條件差異**：以 block 平均後做單因子 F 檢定；標籤在 round 內置換 2000 次，用 max-statistic 校正 32 通道 × 5 頻帶的多重比較 (FWER)。
- **正向對照**：對側感覺運動電極 (右手 C3、左手 C4) 的 mu / beta 功率，tap vs rest，以 block 為單位做配對 Wilcoxon。觸覺刺激應產生 ERD；失敗表示資料或流程有問題。
- **問卷**：各題平均與 Friedman 檢定；沒有問卷資料時自動略過。

## 4. 解碼與分類 (步驟 05、06)

任務：

| 任務 | 類別 | 機率水準 |
|---|---|---|
| `viewed` (主要問題) | Own / Other / Print | 1/3 |
| `tap_vs_rest` (正向對照) | tapping / rest | 1/2 |

特徵與分類器：

| 特徵 | 分類器 |
|---|---|
| BP：log 頻帶功率 (32 通道 × 5 頻帶) | LDA、線性 SVM |
| EEGMamba-A：凍結，對通道與 patch 取平均 (200 維) | LR |
| EEGMamba-B：凍結，對 patch 取平均 (32 × 200 = 6400 維) | LR、線性 SVM、RBF SVM |
| EEGMamba-B 分區：只把某一腦區的通道送進模型 | LR |
| EEGMamba-FT (選用)：只解凍最後 n 層，在訓練折內微調 | `classify.finetune.enabled` |

小樣本下凍結特徵加線性模型最穩；B 保留通道資訊。BP 基準回答「預訓練表徵是否優於傳統特徵」。

### 評估

- **交叉驗證**：leave-one-round-out (LORO)，5 折；超參數 (`C`) 在內層 LORO 選擇。同一 block 的片段不會同時出現在訓練與測試，避免洩漏。
- **指標**：balanced accuracy、Cohen's kappa、macro-F1、混淆矩陣。
- **顯著性**：對最佳 BP 與最佳 EEGMamba 模型做 block 層級置換檢定 (500 次)。片段彼此不獨立，**不能用二項檢定**。
- **分區解碼**：若只有枕葉能分、中央頂葉不能，較可能是視覺差異而非擁有感。

## 5. 解讀時的注意事項

- 三種手外觀不同，視覺差異可能就足以讓分類成功；要結合分區解碼與問卷判斷。
- EEGMamba 凍結特徵對振幅縮放近乎不變，純頻帶功率差異可能編碼不足；請與 BP 並列討論。
- 模擬資料的準確率不代表真實 EEG 的表現。
- 使用 `--fast` 得到的數字不可放進報告。
- 沒有 press-locked 分析：按壓時間不可信，`epoching.press_locked` 預設為 `false`。
