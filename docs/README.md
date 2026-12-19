# 文件索引

| 文件 | 讀者 | 內容 |
|---|---|---|
| [../README.md](../README.md) | 所有人 | 專案概觀、安裝、基本使用方式 |
| [REQUIREMENTS.md](REQUIREMENTS.md) | 組員、評審 | 研究問題、功能與非功能需求、實驗規格、已知限制、風險 |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 開發者 | 資料流、目錄與模組職責、設計決策、擴充指引 |
| [TRIGGERS.md](TRIGGERS.md) | 實驗者、分析者 | trigger 碼表、後端、現場測試、分析端如何對齊、失效備援 |
| [CONFIGURATION.md](CONFIGURATION.md) | 實驗者、分析者 | 兩個 YAML 檔每個參數的意義與指令列覆寫 |
| [DATA_SPEC.md](DATA_SPEC.md) | 所有人 | 檔案與欄位格式、**資料隱私規則** |
| [EXPERIMENT_SOP.md](EXPERIMENT_SOP.md) | 實驗者 | 錄製當天的檢查表、操作步驟、異常處理、紀錄表 |
| [ANALYSIS_METHODS.md](ANALYSIS_METHODS.md) | 分析者 | 各分析步驟的方法、參數與理由、解讀注意事項 |
| [TESTING.md](TESTING.md) | 開發者、實驗者 | 驗收項目 T1–T5、自動驗收 (5 項檢查)、修改後建議重跑什麼 |
| [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | 所有人 | 常見錯誤與處理 |
| [../CONTRIBUTING.md](../CONTRIBUTING.md) | 開發者 | 開發流程、程式風格、提交規範 |
| [../CHANGELOG.md](../CHANGELOG.md) | 所有人 | 版本變更紀錄 |

## 依情境找文件

- **第一次接觸專案**：README → REQUIREMENTS → ARCHITECTURE
- **準備錄製**：TESTING (T1–T4) → TRIGGERS → EXPERIMENT_SOP
- **錄完要分析**：DATA_SPEC → TRIGGERS 第 5 節 → ANALYSIS_METHODS
- **出錯了**：TROUBLESHOOTING
- **要改程式**：CONTRIBUTING → ARCHITECTURE 第 4 節 → TESTING 第 4 節

## 維護原則

- 程式碼是事實來源：碼表在 `rhi_eeg/event_codes.py`，參數在 `config/*.yaml`。文件與程式不一致時，先確認程式，再修正文件。
- 改了碼表、設定欄位、檔案格式或指令，要在同一個 commit 更新對應文件並寫進 `CHANGELOG.md`。
- `build_doc.py` 會另外產生 Word 版專案文件 (輸出在 repo 的上一層資料夾，不納入版本控制)；本資料夾的 md 是版本控制內的主要文件。兩者內容有重疊，以 md 為準。
