# RHI-like Visuo-tactile EEG × EEGMamba (Group 3 Final Project)

完整說明請看 `../RHI_EEG_專案流程與技術文件.docx`。這裡只列最常用指令（在本資料夾 `RHI_EEG_Project/` 內執行）。

> 分析端一律用 `py`（不要用 `python`）：電腦上有多個 Python 時，`python` 可能指到沒裝 MNE 的那一個。實驗電腦上的指令則用 PsychoPy 環境自己的 `python`。

## 上機前（現在就做）
```powershell
py -m pip install -r requirements-analysis.txt   # 分析環境
py scripts/00_download_weights.py              # 下載 EEGMamba 官方權重
py scripts/00_check_env.py                     # 檢查套件 / 權重 / 設定
py experiment/run_experiment.py --sub 99 --simulate --speed 30   # 實驗程式彩排 (不需 PsychoPy)
py scripts/99_smoke_test.py                    # 模擬資料跑完整分析並自動驗收 (ALL PASS 才算準備好)
```

## EEG 教學時段 / 每次錄製前
```powershell
python experiment/test_trigger.py --backend parallel --address 0x3FF8   # 對照 CURRY marker
python experiment/run_experiment.py --sub 1 --trigger parallel           # 正式實驗 (PsychoPy 環境)
```

## 錄完之後
```powershell
py scripts/01_inspect_raw.py --sub 1            # 通道、trigger、對齊檢查
py scripts/run_pipeline.py --sub 1 2            # 02 前處理 → 03 切段 → 04 統計 → 05 解碼 → 06 分類 → 07 彙整
py scripts/06_classify.py --sub 1 2 --finetune  # (選用) 另外跑 EEGMamba 微調，約數分鐘
```
EEGMamba 特徵快取 (`data/derivatives/sub-XX/*_emb_*.npz`) 會記錄權重檔指紋，換權重後自動重算，不必手動刪除。

## 結構
```
config/       experiment.yaml (實驗參數)  analysis.yaml (分析參數、32 通道順序、分區)
experiment/   run_experiment.py  ui.py  triggers.py  test_trigger.py  arduino/rhi_trigger/rhi_trigger.ino
rhi_eeg/      共用函式庫 (event_codes, schedule, io, preprocess, epoching, features, stats,
              decoding, eegmamba_torch, foundation, classify, synthetic)
scripts/      00–07 依序執行的步驟、run_pipeline.py、99_smoke_test.py
data/raw/sub-XX/          原始 EEG + PsychoPy events/ratings CSV
data/derivatives/sub-XX/  前處理後資料、segments、embeddings
results/sub-XX/           圖、JSON、CSV；results/summary_*.csv
```
