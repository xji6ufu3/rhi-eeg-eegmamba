# Changelog

格式參考 [Keep a Changelog](https://keepachangelog.com/)。專案尚未使用版本號，以日期分段；每條對應 git 歷史中的提交。

## [Unreleased]

### Added
- 文件集：`docs/` 下的 `README.md` (索引)、`REQUIREMENTS.md`、`ARCHITECTURE.md`、`TRIGGERS.md`、`CONFIGURATION.md`、`DATA_SPEC.md`、`EXPERIMENT_SOP.md`、`ANALYSIS_METHODS.md`、`TESTING.md`、`TROUBLESHOOTING.md`，以及根目錄的 `CONTRIBUTING.md` 與本檔。
- README 新增「Trigger 代碼」一節：碼表、後端，以及分析端如何用 trigger 對時。

### Changed
- 組員修改 `.gitignore`，註解掉 `data/` 的排除規則，並提交 `data/raw/sub-01/` 的行為紀錄 CSV (`8cfd397`、`e9ab0df`)。文件已據此改寫資料政策；EEG 原檔與衍生資料是否仍排除，待團隊確認。

## 2026-12-17

### Changed
- 只刺激一隻手 (`hand: "R"` 或 `"L"`，整場固定)，每輪 3 個 block；同一位受試者若已有另一隻手的紀錄，程式拒絕執行。
- 問卷可跳過：問卷畫面按 `S` 跳過該 block 剩下的題目 (CSV 記錄 `question_skipped`)；`--no-questionnaire` 或 `questionnaire.enabled: false` 可整場關閉。沒有問卷資料時，分析自動略過問卷統計。

### Removed
- 壓電感測器 trigger：沒有硬體可偵測實際碰觸。

(commit `463a085`)

## 2026-12-11

### Changed
- 同時處理左右兩隻手 (6 種片段類型)，並停止使用按壓時間：按壓時間只來自 beep，與實際碰觸相差超過 100 ms，所以預設不送敲擊 trigger (`send_tap_triggers: false`)，`epoching.press_locked` 預設 `false`。 (`0cce974`)

### Fixed
- 繁體中文 Windows (cp950) 上建立 PsychoPy 音效時 `UnicodeDecodeError` 當掉：腳本自動以 Python UTF-8 模式重新啟動。 (`cf608bf`)
- 實驗意外結束時顯示錯誤訊息。 (`34635f8`)
- 修正以 `--start-block` 續跑的紀錄的分析：逐 run 對齊時鐘，重做的 block 取最後一次。 (`3ea5c14`)

### Documentation
- README 改寫：專案概觀、安裝、使用方式；clone 指令改用實際的 repository URL。 (`95affec`、`1ac0892`)

### Added
- 初始版本：RHI 視觸覺 EEG 實驗程式與以 EEGMamba 為核心的分析流程。 (`6ea3c91`)
