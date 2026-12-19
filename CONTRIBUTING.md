# 貢獻指南

這是課程期末專題 (Group 3) 的程式碼，請組員依下列方式協作。

## 1. 環境

- 分析電腦：`py -m pip install -r requirements-analysis.txt`，再跑 `py scripts/00_check_env.py`。
- 實驗電腦：PsychoPy Standalone，或 `pip install -r requirements-experiment.txt`。
- Windows 上分析指令用 `py`，不要用 `python` (可能指到沒有安裝 MNE 的 Python)。

## 2. 分支與提交

- 預設分支是 `main`。較大的修改先開分支，例如 `feature/xxx`、`fix/xxx`，再合併。
- commit 訊息用英文祈使句、說明「做了什麼與為什麼」，與既有歷史一致，例如 `Fix analysis of sessions resumed with --start-block`。
- 一個 commit 只做一件事；改碼表、設定欄位、檔案格式或指令時，**同一個 commit** 更新對應文件並寫入 [CHANGELOG.md](CHANGELOG.md)。
- 不要 `git add .` 或 `git add -A`。先 `git status`，只加入明確的檔案。

## 3. 絕對不可提交的東西

| 類別 | 原因 |
|---|---|
| 受試者 EEG 原檔 (`.cdt`、`.cdt.ceo`、`.cdt.dpo`、`.edf`、`.bdf`、`.fif` 等) | 人類受試者資料，檔案大 |
| `data/derivatives/`、`results/` 的內容 | 由真實資料衍生 |
| 含姓名或可識別身分的任何檔案 | 隱私 |
| `models/*` 的權重 | 第三方檔案，用 `00_download_weights.py` 取得 |
| 密碼、金鑰、token | 安全 |

目前 `.gitignore` 只排除 `results/` 與 `models/*`，`data/` 的排除規則已被組員註解掉 (為了共享 `data/raw/sub-XX/` 的行為紀錄 CSV)，所以**不能依賴 `.gitignore` 擋資料**。提交前先 `git status`，只 `add` 明確的檔案。政策現況與待確認事項見 [docs/DATA_SPEC.md](docs/DATA_SPEC.md) 第 5 節。

## 4. 程式風格

- Python 3.10–3.14，與現有程式一致：模組與函式用 docstring 說明用途，數字參數放 YAML 而不是寫死。
- `rhi_eeg/event_codes.py` 與 `rhi_eeg/schedule.py` 必須維持純 Python (不匯入 numpy / psychopy)，因為實驗環境與分析環境都要匯入它們。
- 編號腳本放 `scripts/`，使用 `--sub`、`--config` 參數並匯入 `_common`；共用邏輯放 `rhi_eeg/`，不要在腳本之間複製。
- 所有亂數固定種子。
- 評估一律以 round / block 為單位，不可以片段為單位切交叉驗證或做檢定，見 [docs/ANALYSIS_METHODS.md](docs/ANALYSIS_METHODS.md)。

## 5. 驗證

- 提交前依 [docs/TESTING.md](docs/TESTING.md) 第 4 節跑對應的驗收項目；改動分析流程或交叉驗證時一定要跑 `py scripts/99_smoke_test.py`。
- 在 commit 訊息或 PR 說明寫明跑了哪些項目與結果。
- 改了實驗程式或 trigger，要在實驗電腦上用 `--simulate` 彩排，並在現場用 `test_trigger.py` 驗證。

## 6. 文件

文件索引在 [docs/README.md](docs/README.md)。新增功能時請想一下需要更新哪份文件：

| 改了什麼 | 更新 |
|---|---|
| trigger 碼或後端 | `docs/TRIGGERS.md`、`experiment/test_trigger.py` 的 `SEQ` |
| YAML 欄位 | `docs/CONFIGURATION.md` |
| 檔案或欄位格式 | `docs/DATA_SPEC.md` |
| 分析方法或參數 | `docs/ANALYSIS_METHODS.md` |
| 模組、目錄、設計 | `docs/ARCHITECTURE.md` |
| 需求或限制 | `docs/REQUIREMENTS.md` |
| 任何使用者可見的變更 | `CHANGELOG.md` |

## 7. 回報問題

請附上完整指令、完整錯誤訊息與版本資訊，格式見 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) 末段。不要附上真實受試者資料。
