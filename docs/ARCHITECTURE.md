# 系統架構

## 1. 整體資料流

```
實驗電腦 (PsychoPy 環境)                         分析電腦
┌───────────────────────────┐                  ┌──────────────────────────────────────┐
│ config/experiment.yaml     │                  │ config/analysis.yaml                  │
│        │                   │                  │        │                              │
│ run_experiment.py          │   CURRY .cdt     │ 01 inspect ─► 02 preprocess ─► 03 epoch│
│   ├─ trigger ─────────────────► EEG 錄製 ────►│                                  │     │
│   └─ CSV (events, ratings)─────────────────►  │ 04 stats ◄───────────────────────┤     │
└───────────────────────────┘   data/raw/sub-XX │ 05 decoding ◄────────────────────┤     │
                                                │ 06 classify (BP vs EEGMamba) ◄────┘     │
                                                │ 07 summary ─► results/                  │
                                                └──────────────────────────────────────┘
```

兩台電腦以 `data/raw/sub-XX/` 這個資料夾交接：CURRY 的 EEG 檔與實驗程式的 CSV 放在一起。兩邊唯一的共同依賴是 `rhi_eeg/event_codes.py` 與 `rhi_eeg/schedule.py`，因此實驗環境不需要安裝 MNE / PyTorch，分析環境也不需要 PsychoPy。

## 2. 目錄與職責

| 路徑 | 職責 |
|---|---|
| `config/experiment.yaml` | 實驗參數：刺激手、條件、輪數、時間、問卷、trigger |
| `config/analysis.yaml` | 分析參數：32 通道順序、腦區、濾波、頻帶、切段、CV、微調 |
| `experiment/run_experiment.py` | 刺激程式 (PsychoPy 或 `--simulate` 終端機模式)；每個事件送 trigger 並即時寫 CSV |
| `experiment/ui.py` | 畫面層：PsychoPy 視窗與 `ConsoleUI` (模擬用) |
| `experiment/triggers.py` | trigger 後端：`DummyTrigger`、`ParallelTrigger`、`SerialTrigger`，都有 `send(code)` 與 `close()` |
| `experiment/test_trigger.py` | 現場 trigger 硬體測試 |
| `rhi_eeg/` | 共用函式庫，見下表 |
| `scripts/` | 依序執行的步驟 `00`–`07`、`run_pipeline.py`、`99_smoke_test.py` |
| `docs/` | 本文件集；`build_doc.py` 另外產生 Word 版專案文件 |
| `data/`、`results/`、`models/` | 受試者資料、輸出、權重。`results/`、`models/*` 不納入版本控制；`data/` 的政策見 [DATA_SPEC.md](DATA_SPEC.md) 第 5 節 |

### `rhi_eeg/` 模組

| 模組 | 功能 |
|---|---|
| `event_codes.py` | trigger 碼表 (純 Python，兩個環境都能匯入) |
| `schedule.py` | 條件順序 (由受試者編號決定，可重現) |
| `config.py` | 讀 YAML、解析路徑、`sub_id` / `sub_dirs` |
| `io.py` | 讀 EEG 與事件、讀 CSV、與 EEG 時鐘對齊 |
| `preprocess.py` | notch、帶通、重取樣、壞通道、ICA、平均參考 |
| `epoching.py` | 切 4 s 片段與 (選用) press-locked epochs |
| `features.py` | 頻帶功率等特徵 |
| `stats.py` | 置換 F 檢定、max-statistic 校正、Wilcoxon、Friedman |
| `decoding.py` | 逐通道 / 頻帶 / 腦區 / 時間位置解碼 (shrinkage LDA) |
| `eegmamba_torch.py` | EEGMamba 的純 PyTorch 實作 |
| `foundation.py` | 載入權重、擷取凍結特徵、選用微調 |
| `classify.py` | 模型清單、LORO、block 層級置換檢定 |
| `synthetic.py` | 含時鐘漂移、眨眼、60 Hz 雜訊的模擬 EEG 與模擬 log |

## 3. 設計決策

- **單一事實來源**：trigger 碼表與條件排程只有一份，實驗程式、模擬器、分析程式都匯入同一份，避免兩邊不一致。
- **條件標籤來自 CSV，trigger 只負責對時**：避免 EEG marker 遺失或錯位時，條件標籤跟著錯。兩者不一致時分析會報錯而不是靜默繼續。
- **每個步驟是獨立腳本**：輸出落在 `data/derivatives/` 與 `results/`，可單獨重跑；`run_pipeline.py` 只是依序呼叫它們，遇到第一個錯誤就停止。
- **以 round / block 為統計單位**：同一 block 內的 10 個片段高度相關，所以 LORO 交叉驗證、內層超參數選擇與置換檢定都以 round / block 為單位，避免洩漏。
- **EEGMamba 通道順序固定**：該模型靠通道順序提供空間資訊，所有受試者必須使用 `analysis.yaml` 的同一份 `channels`。
- **純 PyTorch 的 EEGMamba**：不需要 `mamba-ssm` 的 CUDA 擴充，Windows / CPU 即可執行；以 strict 模式載入官方權重，載入失敗就報錯。特徵快取附權重檔指紋，換權重後自動重算。
- **可續跑**：每次啟動 `run_experiment.py` 都是一個 run，各有獨立時鐘；分析端對每個 run 各自對齊，重做的 block 取最後一次。

## 4. 擴充指引

- **新增條件**：同步修改 `experiment.yaml` 的 `viewed_hands` 與 `event_codes.py` 的 `VIEWED` (trigger 碼由後者決定)；條件超過 9 個時，右手碼 (11 起) 會與左手碼 (21 起) 重疊，須重新設計編碼。並更新 [TRIGGERS.md](TRIGGERS.md)。
- **新增 trigger 後端**：在 `triggers.py` 新增含 `send(code)` / `close()` 的類別，並在 `make_trigger()` 註冊。
- **新增分析步驟**：在 `scripts/` 新增腳本，遵循既有的 `--sub`、`--config` 參數與 `_common` 匯入方式，並在 `run_pipeline.py` 的 `STEPS` 註冊。
- **新增特徵 / 模型**：特徵放 `features.py`，模型放 `classify.py` 的 `models()`；保持 round / block 為單位的交叉驗證。
