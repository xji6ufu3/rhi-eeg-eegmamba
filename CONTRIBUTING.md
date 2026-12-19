# 貢獻指南

這是課程期末專題 (Group 3) 的程式碼。

## 1. 環境

- 分析電腦：`py -m pip install -r requirements-analysis.txt`，再跑 `py scripts/00_check_env.py`。
- 實驗電腦：PsychoPy Standalone，或 `pip install -r requirements-experiment.txt`。
- Windows 上分析指令用 `py`，不要用 `python` (README 說明：電腦有多個 Python 時，`python` 可能指到沒有安裝 MNE 的那一個)。

## 2. 提交

- 預設分支是 `main`，目前提交都直接在 `main` 上。
- commit 訊息用英文，說明做了什麼與為什麼，例如 `Fix analysis of sessions resumed with --start-block`。
- 提交前先 `git status`，只 `add` 明確的檔案，避免誤加不相關的檔案。
- 改了碼表、設定欄位、檔案格式或指令時，建議同一個 commit 更新對應文件並寫入 [CHANGELOG.md](CHANGELOG.md)。

## 3. 資料

受試者資料可以提交，條件與範圍見 [docs/DATA_SPEC.md](docs/DATA_SPEC.md) 第 5 節。模型權重放 `models/`，不進版本控制。

## 4. 程式約定

以下是現有程式碼已遵循的約定：

- `rhi_eeg/event_codes.py` 與 `rhi_eeg/schedule.py` 不匯入 numpy / psychopy，因為實驗環境與分析環境都要匯入它們 (見 `event_codes.py` 開頭的 docstring)。
- 編號腳本放 `scripts/`，使用 `--sub`、`--config` 參數並匯入 `_common`；共用邏輯放 `rhi_eeg/`。
- 數字參數放 `config/*.yaml`。
- 交叉驗證與置換檢定以 round / block 為單位 (見 [docs/ANALYSIS_METHODS.md](docs/ANALYSIS_METHODS.md))。

## 5. 驗證

驗收項目與修改後建議重跑的項目見 [docs/TESTING.md](docs/TESTING.md)。

## 6. 文件

文件索引在 [docs/README.md](docs/README.md)。

| 改了什麼 | 更新 |
|---|---|
| trigger 碼或後端 | `docs/TRIGGERS.md`、`experiment/test_trigger.py` 的 `SEQ` |
| YAML 欄位 | `docs/CONFIGURATION.md` |
| 檔案或欄位格式 | `docs/DATA_SPEC.md` |
| 分析方法或參數 | `docs/ANALYSIS_METHODS.md` |
| 模組、目錄、設計 | `docs/ARCHITECTURE.md` |
| 需求或限制 | `docs/REQUIREMENTS.md` |
| 任何使用者可見的變更 | `CHANGELOG.md` |
