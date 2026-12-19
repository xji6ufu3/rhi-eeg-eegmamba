# rhi-eeg-eegmamba

**RHI-like visuo-tactile EEG experiment and analysis pipeline with the EEGMamba foundation model.**
類橡膠手錯覺 (Rubber Hand Illusion) 視觸覺 EEG 實驗，與以 EEGMamba 基礎模型為核心的完整分析流程。

這是成功大學「神經造影與調控技術」課程期末專題（Group 3）的程式碼：從刺激呈現、trigger、資料對齊、前處理、統計、解碼，一路到 foundation model 分類，全部可用指令重現，並附模擬資料的自動驗收測試。

---

## 研究問題

受試者的一隻手（左手或右手，整場固定同一隻）被節拍式地戳點（按壓 3 s / 放開 3 s），同時觀看三種「被戳的手」之一：

| 條件 | 觀看的手 |
|---|---|
| **Own** | 自己的手 |
| **Other** | 他人的手 |
| **Print** | 手的印刷圖片 |

**能否從 32 通道 EEG 分辨受試者正在看哪一種手？** 預訓練的 EEGMamba 表徵是否優於傳統頻帶功率特徵？

## 實驗設計

- 每位受試者 5 輪 (round)，每輪 3 個 block（三個條件各一次），共 15 個 block；條件順序在每輪間平衡（依受試者編號固定隨機種子）。
- 只刺激一隻手：在 `config/experiment.yaml` 設 `hand: "R"` 或 `"L"`，或用 `--hand L` 覆寫。同一位受試者的紀錄若已有另一隻手的資料，程式會拒絕執行。
- 每個 block：60 s 戳點 → 所有權問卷 (Q1 擁有感、Q2 觸覺歸屬、Q3 控制題，1–7 分；**可跳過**) → 甩手 30 s → 靜止休息 30 s。
- 分析只取每個 block 的第 20–60 s，切成 10 段 4 s 片段；休息段作為「戳點 vs 靜止」的陽性對照 (mu/beta ERD)。
- 錄製：32 通道 EEG、CURRY 9；block 層級的 trigger 經平行埠 (預設 `0x3FF8`) 送出。每次按壓的時間只來自 beep，與實際碰觸相差 >100 ms，因此不送按壓 trigger、分析也不使用按壓時間。沒有壓電感測器，不偵測實際碰觸。
- 跳過問卷：問卷畫面按 `S` 跳過該 block 剩下的題目（CSV 記錄 `question_skipped`）；整場不做則加 `--no-questionnaire` 或設 `questionnaire.enabled: false`。沒有問卷資料時，分析會自動略過問卷統計。

## 文件

完整索引見 [docs/README.md](docs/README.md)。

| 想做的事 | 看這份 |
|---|---|
| 了解需求、實驗規格、限制 | [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) |
| 了解程式架構、要改程式 | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)、[CONTRIBUTING.md](CONTRIBUTING.md) |
| trigger 規格 | [docs/TRIGGERS.md](docs/TRIGGERS.md) |
| 調整參數 | [docs/CONFIGURATION.md](docs/CONFIGURATION.md) |
| 檔案格式與**資料隱私規則** | [docs/DATA_SPEC.md](docs/DATA_SPEC.md) |
| 錄製當天操作 | [docs/EXPERIMENT_SOP.md](docs/EXPERIMENT_SOP.md) |
| 分析方法 | [docs/ANALYSIS_METHODS.md](docs/ANALYSIS_METHODS.md) |
| 驗收與測試 | [docs/TESTING.md](docs/TESTING.md) |
| 出錯了 | [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) |
| 版本變更 | [CHANGELOG.md](CHANGELOG.md) |

## Trigger 代碼

碼表的單一事實來源是 [`rhi_eeg/event_codes.py`](rhi_eeg/event_codes.py)，實驗程式、模擬器與分析程式都從這裡匯入；後端在 [`experiment/triggers.py`](experiment/triggers.py)，參數在 `config/experiment.yaml` 的 `trigger:` 區塊。每個 trigger 是 1–255 的 8-bit 數值，脈衝約 10 ms 後歸零。

**條件編碼在 block 起始碼**：`手的偏移量 (右 10、左 20) + 觀看的手序號 (Own 1、Other 2、Print 3)`。

| 觀看的手 | 右手 | 左手 |
|---|---|---|
| Own（自己的手） | 11 | 21 |
| Other（他人的手） | 12 | 22 |
| Print（印刷假手） | 13 | 23 |

其他事件的碼不分條件：

| 碼 | 事件 | 備註 |
|---|---|---|
| 1 / 2 | TAP_PRESS / TAP_RELEASE | **預設不送** (`send_tap_triggers: false`)：beep 與實際碰觸相差 >100 ms，分析也不用 |
| 30 | BLOCK_END | 60 s 戳點結束 |
| 40 | QUESTION | 問卷開始；關閉問卷時不送 |
| 50 | SHAKE | 甩手開始 |
| 60 / 61 | REST_START / REST_END | 靜止休息的開始 / 結束 |
| 100 / 101 | EXP_START / EXP_END | 實驗開始 / 結束；也是 block trigger 失效時的對齊錨點 |
| 111–119 | ROUND_START | 110 + 輪數 |

**後端**：`dummy` (只印出，無硬體；`experiment.yaml` 預設) / `parallel` (PsychoPy 平行埠，`0x3FF8`) / `serial` (USB-TTL 轉接器，無平行埠時用)。正式錄製要改成 `parallel`，或加 `--trigger parallel`。上機時先跑 `experiment/test_trigger.py`，確認 CURRY 的 marker 與送出的碼一致。

**分析端怎麼用 trigger**（`rhi_eeg/io.py` 的 `align`）：

1. 條件標籤 (hand、viewed、round) **不是從 EEG 的 trigger 數值解出來的**，而是來自實驗程式寫的 CSV (`sub-XX_task-rhi_events.csv`)。
2. EEG 裡的 block 起始碼 (11–13、21–23) 只用來對時：必須與 CSV 的 block_start 碼逐一相同、順序一致 (中斷重跑時也要一致)，再以線性擬合 (offset + 時鐘漂移) 把每個 CSV 事件轉成 EEG 時間 `eeg_time`。之後切段 (步驟 03) 都用 `eeg_time`。
3. 對齊殘差 <20 ms 才算正常；`01_inspect_raw.py` 會印出 EEG 中各碼的次數與殘差，`alignment method` 應為 `triggers`。
4. trigger 失效時：用 EXP_START (100) 當單點錨點，或 `--offset <EEG 中 exp_start 的時間(秒)>` 手動指定；此時只做固定偏移，不校正漂移，會印警告，須自行目視檢查。若 CSV 有多次 run (用過 `--start-block`) 則不能用手動 offset。

完整規格 (後端、現場測試、失效備援、修改碼表的注意事項) 見 [docs/TRIGGERS.md](docs/TRIGGERS.md)。

## 分析流程

```
CURRY EEG + PsychoPy CSV
   │ 01  檢查通道、trigger、時鐘對齊 (線性擬合漂移)
   │ 02  前處理：notch → 0.3–75 Hz → 200 Hz → 壞通道 → ICA (EOG) → 平均參考
   │ 03  切段：4 s 片段 (N, 32, 800)，戳點與靜止各自切段
   │ 04  統計：block 層級置換 F 檢定 (max-stat FWER)、tap vs rest（右手 C3 / 左手 C4）、問卷 Friedman（有作答才做）
   │ 05  解碼：逐通道 / 頻帶 / 腦區 / block 內時間位置 (shrinkage LDA)
   │ 06  分類：頻帶功率 (BP) vs EEGMamba 凍結特徵 (A: 200 維, B: 32×200 維) ± 微調
   │ 07  彙整成報告用表格
   ▼
results/
```

- **交叉驗證**：leave-one-round-out (LORO)，超參數在內層 LORO 選擇，避免同一 block 的片段洩漏到測試集。
- **顯著性**：在 round 內以 block 為單位置換標籤（片段彼此不獨立，不能用二項檢定）。
- **EEGMamba**：Wang et al. (2025, *Neural Networks*) 的純 PyTorch 實作（`rhi_eeg/eegmamba_torch.py`），不需 `mamba-ssm` CUDA 擴充，Windows / CPU 皆可執行；以 strict 模式載入官方權重。

## 安裝

需求：Python 3.10–3.14（開發測試於 Python 3.14、MNE 1.13、scikit-learn 1.9、PyTorch 2.14）。

```powershell
git clone https://github.com/xji6ufu3/rhi-eeg-eegmamba.git
cd rhi-eeg-eegmamba
py -m pip install -r requirements-analysis.txt
py scripts/00_download_weights.py      # 下載 EEGMamba 官方權重到 models/pretrained_EEGMamba.pth
py scripts/00_check_env.py             # 檢查套件、GPU、權重 strict 載入
```

> Windows 上請用 `py` 而不是 `python`：電腦裡有多個 Python（例如 MSYS2、Anaconda）時，`python` 可能指到沒有安裝 MNE 的那一個。
> 實驗電腦上的指令則用 PsychoPy 環境自己的 `python`（建議安裝 PsychoPy Standalone，或 `pip install -r requirements-experiment.txt`）。

若權重下載失敗，可從 Hugging Face `weighting666/EEGMamba` 手動下載 `pretrained_EEGMamba.pth`，放到 `models/`。

## 使用方式

### 1. 上機前：彩排與自動驗收

```powershell
py experiment/run_experiment.py --sub 99 --simulate --speed 30   # 不需 PsychoPy，以終端機加速模擬整場實驗
py scripts/99_smoke_test.py                                       # 產生模擬受試者並跑完整分析，5 項檢查全部 PASS 才算準備好
```

### 2. 錄製當天（實驗電腦）

```powershell
python experiment/test_trigger.py --backend parallel --address 0x3FF8            # 依序送出所有 trigger 碼，對照 CURRY 的 marker
python experiment/run_experiment.py --sub 1 --trigger parallel                    # 正式實驗；每個事件即時寫入 CSV
python experiment/run_experiment.py --sub 1 --trigger parallel --start-block 7    # 中途中斷時從第 7 個 block 續跑
python experiment/run_experiment.py --sub 2 --trigger parallel --hand L           # 改刺激左手 (續跑時也要加同樣的 --hand)
python experiment/run_experiment.py --sub 1 --trigger parallel --no-questionnaire # 整場不做問卷
```

### 3. 錄製之後（分析電腦）

把 CURRY 檔放進 `data/raw/sub-XX/`（與實驗程式輸出的 CSV 同一資料夾），然後：

```powershell
py scripts/01_inspect_raw.py --sub 1               # 通道、trigger 數量、時鐘對齊殘差
py scripts/run_pipeline.py --sub 1 2               # 02 → 07 一次跑完
py scripts/06_classify.py --sub 1 2 --finetune     # (選用) 另外跑 EEGMamba 微調
```

每一步也可單獨執行（`scripts/02_preprocess.py` … `07_summary.py`），參數說明見各檔開頭的 docstring。
EEGMamba 特徵會快取在 `data/derivatives/`，並記錄權重檔指紋，換權重後自動重算。

完整的流程、規格書與每個指令的使用時機，可用 `py docs/build_doc.py` 產生 Word 文件（輸出在 repo 的上一層資料夾）。

## 專案結構

```
config/
  experiment.yaml      實驗參數：刺激手、條件、輪數、時間、問卷、trigger
  analysis.yaml        分析參數：32 通道順序、腦區、濾波、頻帶、CV、微調
experiment/
  run_experiment.py    刺激程式 (PsychoPy / --simulate)
  ui.py  triggers.py   畫面與 trigger 後端 (parallel / serial / dummy)
  test_trigger.py      trigger 硬體測試
rhi_eeg/               共用函式庫：event_codes, schedule, io, preprocess, epoching, features,
                       stats, decoding, eegmamba_torch, foundation, classify, synthetic
scripts/               00–07 依序執行的步驟、run_pipeline.py、99_smoke_test.py
docs/                  規格與說明文件 (*.md)；build_doc.py 產生 Word 版專案文件
CONTRIBUTING.md  CHANGELOG.md   貢獻指南、變更紀錄
models/                放 EEGMamba 權重 (不納入版本控制)
data/  results/        受試者資料與輸出 (不納入版本控制)
```

## 驗證

`scripts/99_smoke_test.py` 用 `rhi_eeg/synthetic.py` 產生具已知效果的模擬 EEG（含時鐘漂移、眨眼、60 Hz 雜訊），確認：

1. 實驗程式彩排紀錄完整；
2. 有植入條件差異的受試者，BP 分類準確率 > 0.6（實測 0.95）；
3. 沒有植入差異的受試者 < 0.55（實測 0.23，確認交叉驗證沒有資料洩漏）；
4. tap vs rest 陽性對照 > 0.8（實測 0.93）；
5. 置換 F 檢定在正確腦區找到顯著通道。

**已知限制**：EEGMamba 凍結特徵對訊號振幅縮放近乎不變（振幅 ×2 時特徵只變約 12%，換一段訊號約變 45%），因此純頻帶功率的差異可能編碼不足；模擬資料也無法反映預訓練表徵在真實 EEG 上的品質。

## 資料與隱私

本 repo **不應包含受試者 EEG 原檔、衍生資料、分析結果或模型權重**。目前 repo 內只有 `data/raw/sub-01/` 的行為紀錄 CSV (只有 `sub-XX` 代號)。請勿提交真實 EEG；目前 `.gitignore` 只排除 `results/` 與 `models/*`，`data/` 的排除規則已被註解掉 (組員為了共享行為紀錄 CSV)，因此 EEG 原檔與衍生資料不會被自動擋下，提交前請自行檢查。政策現況與待確認事項見 [docs/DATA_SPEC.md](docs/DATA_SPEC.md)。

## 參考文獻

- Wang J, et al. EEGMamba: An EEG foundation model with Mamba. *Neural Networks* 192 (2025) 107816.
- Botvinick M, Cohen J. Rubber hands 'feel' touch that eyes see. *Nature* 391 (1998) 756.
- Gramfort A, et al. MEG and EEG data analysis with MNE-Python. *Front. Neurosci.* 7 (2013) 267.
