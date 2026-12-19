# 需求與實驗規格

## 1. 目的與範圍

回答兩個問題：

1. 能否從 32 通道 EEG 分辨受試者正在看哪一種手 (Own / Other / Print)？
2. 預訓練的 EEGMamba 表徵是否優於傳統頻帶功率 (BP) 特徵？

範圍是單一受試者內 (within-subject) 的狀態分類，從刺激呈現、trigger、資料對齊、前處理、統計、解碼到基礎模型分類。**不在範圍內**：跨受試者泛化、即時 (online) 分類、實際碰觸偵測 (沒有壓電感測器)。

## 2. 功能需求

| ID | 需求 | 實作位置 |
|---|---|---|
| FR-1 | 依受試者編號產生可重現、每輪不同的條件順序 | `rhi_eeg/schedule.py` `make_schedule` |
| FR-2 | 給實驗者的視覺提示與 press / release 節拍 beep (3 s / 3 s)，並顯示 induction / analysis 階段 | `experiment/run_experiment.py`、`ui.py` |
| FR-3 | 每個事件同時送出 trigger 並寫入 CSV (含實驗時間與牆鐘時間) | `run_experiment.py` 的 `event()` |
| FR-4 | 每個條件後收集 3 題 1–7 分問卷；按 `S` 可跳過該 block 剩下的題目，`--no-questionnaire` 可整場關閉 | `ui.py`、`*_ratings.csv` |
| FR-5 | 按 `Esc` 中止；用 `--start-block` 從指定 block 續跑 | `run_experiment.py` |
| FR-6 | 沒有 PsychoPy 也能模擬彩排 (可加速) | `--simulate`、`ConsoleUI` |
| FR-7 | 讀取 CURRY 或匯出格式；EEG trigger 與 CSV 自動對齊並校正時鐘漂移；續跑時逐段對齊，重做的 block 取最後一次；trigger 失效可用 `--offset` | `rhi_eeg/io.py` `align` |
| FR-8 | 前處理、切段、統計、解碼、分類各為獨立指令，輸出圖表與 JSON / CSV | `scripts/02–06` |
| FR-9 | EEGMamba 凍結特徵擷取 (可指定通道子集)，可選擇微調最後 n 層 | `rhi_eeg/foundation.py` |
| FR-10 | 跨受試者彙整成報告用表格 | `scripts/07_summary.py` |
| FR-11 | 產生含已知效應的模擬受試者，用於上機前驗收 | `scripts/01_make_synthetic.py`、`rhi_eeg/synthetic.py` |

## 3. 非功能需求

| ID | 類別 | 規格 |
|---|---|---|
| NFR-1 | 時間精度 | trigger 脈衝 10 ms；trigger 與 CSV 對齊殘差 < 20 ms (`01_inspect_raw.py` 檢查) |
| NFR-2 | 可重現 | 所有亂數固定種子 (條件順序、ICA、CV、置換)；參數全在 YAML，不寫死在程式 |
| NFR-3 | 運算資源 | EEGMamba 為純 PyTorch 實作，Windows / CPU 即可執行，不需 `mamba-ssm` CUDA 擴充 |
| NFR-4 | 資料安全與隱私 | 受試者以 `sub-XX` 代號，不寫姓名；原始檔不覆寫；EEG 原檔與衍生資料不進版本控制，政策現況見 [DATA_SPEC.md](DATA_SPEC.md) |
| NFR-5 | 可驗證 | `scripts/99_smoke_test.py` 自動檢查 5 項，錄資料前必須全部 PASS，見 [TESTING.md](TESTING.md) |
| NFR-6 | 防呆與可追溯 | CSV 每列即時寫入 (當機不遺失)；可續跑；每步輸出 JSON 報告 (壞通道、ICA 排除、對齊殘差) |
| NFR-7 | 可攜 | Python 3.10–3.14；實驗電腦與分析電腦的環境分開 (`requirements-experiment.txt` / `requirements-analysis.txt`) |

## 4. 實驗規格

| 項目 | 規格 |
|---|---|
| 實驗類型 | 類橡膠手錯覺 (RHI-like) 同步視觸覺刺激 |
| 觀看的手 (條件) | **Own**：看自己被戳的手。**Other**：自己的手被遮住，看協助者的手。**Print**：自己的手被遮住，看彩色手部照片 |
| 受刺激的手 | 只用一隻 (`hand: "R"` 或 `"L"`，或 `--hand`)，整場固定；同一位受試者的紀錄若已有另一隻手的資料，程式拒絕執行 |
| 輪數與順序 | 預設 5 輪，每輪三個條件各一次，排列每輪不同；種子 = `order_seed_base` (2026) + 受試者編號，因此可重現 |
| Block 時間軸 | setup (不計時) → 倒數 3 s → 戳點 60 s (press 3 s / release 3 s，共 10 次) → 問卷 (可跳過) → 甩手 30 s → 靜止 30 s |
| 分析窗 | 戳點開始後 20–60 s (前 20 s 為 induction，丟棄) → 10 個 4 s 片段；靜止期丟前 5 s，之後切成 6 個 rest 片段 |
| 問卷 | Q1 擁有感、Q2 觸覺歸屬、Q3 控制題，1–7 分，由實驗者鍵入受試者口頭回答；可跳過 |
| 錄製 | 32 通道 EEG、CURRY 9；trigger 經平行埠送出 |
| 受試者 | 至少 2 位 (含 1 位組員)，需同意書；記錄慣用手、年齡、睡眠 |
| 混淆控制 | 同一位實驗者、同節拍戳點；三種手擺同一位置與姿勢；燈光固定；受試者注視手而非螢幕；條件間甩手與靜止讓狀態重置；條件順序每輪不同 |

資料筆數：每位受試者 15 個 block × 10 段 = 150 個 tap 片段，加上靜止期片段。

## 5. 已知限制

- **視覺混淆**：三種手外觀不同，分類可能學到視覺差異而非擁有感。因此做分區解碼 (枕葉 vs 中央頂葉) 並用問卷驗證操弄；報告中須明確寫出這個限制。
- **無法偵測實際碰觸**：沒有壓電感測器，按壓時間只有 beep，與實際碰觸相差超過 100 ms，所以不送敲擊 trigger、分析也不使用按壓時間 (沒有 press-locked 分析)。
- **樣本少**：片段彼此高度相關，統計與交叉驗證一律以 round / block 為單位，不可用片段層級的二項檢定。
- **EEGMamba 的限制**：凍結特徵對訊號振幅縮放近乎不變 (振幅 ×2 時特徵只變約 12%，換一段訊號約變 45%)，純頻帶功率的差異 (例如 ERD) 可能編碼不足；預訓練資料偏臨床 / 睡眠 EEG，與本實驗有領域落差。結果應與 BP 基準並列，如實報告 null result。
- 模擬資料無法反映預訓練表徵在真實 EEG 上的品質。

## 6. 風險與對策

| 風險 | 對策 |
|---|---|
| 分類學到視覺差異而非擁有感 | 分區解碼、問卷驗證、報告限制；可討論加入非同步戳點控制 |
| 片段相關造成準確率灌水 | LORO 交叉驗證、block 層級置換；`99_smoke_test` 的無效應檢查 |
| trigger 失效 | CSV 全程記錄 + EXP_START 錨點 / `--offset`，見 [TRIGGERS.md](TRIGGERS.md) |
| CURRY 檔讀不進 MNE | 從 CURRY 匯出 EDF / BDF (保留 trigger 通道)，`io.py` 自動支援 |
| 通道名稱與 config 不同 | `01_inspect_raw.py` 列出缺少的通道，再修改 `analysis.yaml` |
| 預訓練領域落差 | 與 BP 基準比較並如實報告 |
| 時間 / 疲勞漂移 | 每輪順序不同；輪內置換；多位受試者分開分析 |
