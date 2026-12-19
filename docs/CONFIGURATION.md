# 設定參考

所有參數都在兩個 YAML 檔，不需要改程式碼。程式以 `rhi_eeg/config.py` 載入。

## 1. `config/experiment.yaml` (實驗程式)

| 參數 | 預設 | 說明 |
|---|---|---|
| `hand` | `"R"` | 刺激的手，`"R"` 或 `"L"`。整場固定；`--hand` 可覆寫。同一位受試者若已有另一隻手的紀錄，程式拒絕執行 |
| `viewed_hands` | `[Own, Other, Print]` | 條件清單，`schedule.py` 用它產生每輪的排列。trigger 碼不從這裡算，而是由 `event_codes.VIEWED` 決定 (yaml 內的註解寫「順序決定 trigger 代碼」，與程式不符)，兩邊的條件名稱必須一致 |
| `n_rounds` | `5` | 每位受試者輪數；每輪每個條件各一次 |
| `order_seed_base` | `2026` | 條件順序種子 = 此值 + 受試者編號 |
| `timing.tapping` | `60` | 戳點總長 (s) |
| `timing.press` / `timing.release` | `3` / `3` | 每次按壓 / 放開 (s) |
| `timing.shake` | `30` | 條件間甩手 (s) |
| `timing.rest` | `30` | 甩手後靜止 (s)，作為 rest / 正向對照 |
| `timing.questionnaire_max` | `60` | 問卷最長等待 (s) |
| `metronome.beep` | `true` | press / release 切換時發出 beep，給實驗者的節拍提示 |
| `metronome.beep_freq_press` / `_release` | `1000` / `600` Hz | 兩種提示音頻率 |
| `metronome.beep_dur` | `0.05` | beep 長度 (s) |
| `questionnaire.enabled` | `true` | `false` 則整場不做問卷 (等同 `--no-questionnaire`) |
| `questionnaire.scale_min` / `scale_max` | `1` / `7` | Likert 範圍 |
| `questionnaire.items` | Q1–Q3 | 題目 `id` 與 `text` |
| `trigger.backend` | `dummy` | `dummy` / `parallel` / `serial`。**正式錄製要改成 `parallel`** |
| `trigger.parallel_address` | `0x3FF8` | 平行埠位址，現場以裝置管理員確認 |
| `trigger.serial_port` | `COM3` | USB-TTL 轉接器埠 |
| `trigger.pulse_ms` | `10` | 脈衝寬度 |
| `trigger.send_tap_triggers` | `false` | 是否送敲擊 trigger (1 / 2)，理由見 [TRIGGERS.md](TRIGGERS.md) |
| `output_dir` | `data/raw` | 輸出位置 |
| `screen.fullscreen` / `screen.size` | `false` / `[1280, 800]` | 視窗設定 |

## 2. `config/analysis.yaml` (分析腳本)

### 路徑與通道

| 參數 | 說明 |
|---|---|
| `paths.raw_dir` / `deriv_dir` / `results_dir` / `weights` | 資料、衍生、結果、權重的位置 |
| `channels` | 32 通道的**固定順序**。EEGMamba 對通道順序敏感，所有受試者必須一致。到現場先跑 `01_inspect_raw.py` 看實際通道名稱，再修改這份清單 |
| `eog_channels` | 若 CURRY 有 EOG 通道 (預設 `HEO`、`VEO`)，ICA 用它偵測眨眼；沒有就留空，改用 Fp1 / Fp2 |
| `regions` | 腦區分組 (`occipital`、`centro_parietal`、`frontal`)，用於分區解碼，檢查分類靠的是視覺還是感覺運動 |

### 前處理 `preprocess`

| 參數 | 預設 | 說明 |
|---|---|---|
| `l_freq` / `h_freq` | `0.3` / `75.0` | 帶通，與 EEGMamba 預訓練一致 |
| `notch` | `60.0` | 台灣市電 60 Hz (含諧波) |
| `resample` | `200` | EEGMamba 需要 200 Hz |
| `reference` | `average` | 平均參考 |
| `ica` | `true` | 是否做 ICA |
| `ica_n_components` | `20` | 成分數 |
| `ica_random_state` | `97` | ICA 種子 |
| `ica_decim` | `2` | 擬合時每 2 點取 1 點以加速 |
| `bad_channel_z` | `5.0` | 標準差 robust z 超過此值自動標為壞通道 (仍需人工確認) |

### 切段 `epoching`

| 參數 | 預設 | 說明 |
|---|---|---|
| `discard_first` | `20.0` | 每個條件丟前 20 s (induction) |
| `analysis_len` | `40.0` | 保留 20–60 s |
| `seg_len` | `4.0` | 片段長度，每 block 得 10 段 |
| `rest_skip` | `5.0` | 靜止期丟前 5 s |
| `reject_uv` | `250.0` | 片段峰對峰 > 250 µV 標為 bad |
| `press_locked` | `false` | 以按壓為時間零點的 epochs / TFR / 時間解析解碼。**預設關閉**：按壓時間只知道 beep，不可信 |
| `tap_tmin` / `tap_tmax` | `-1.0` / `5.0` | 僅 `press_locked: true` 時使用 |

### 統計與分類

| 參數 | 預設 | 說明 |
|---|---|---|
| `bands` | delta 1–4、theta 4–8、alpha_mu 8–13、beta 13–30、gamma 30–45 Hz | gamma 解讀需注意 EMG |
| `stats.n_perm` / `alpha` | `2000` / `0.05` | 置換檢定次數與顯著水準 |
| `classify.cv` | `leave_one_round_out` | 5 折；同一 block 的片段不會同時出現在訓練與測試 |
| `classify.n_perm` | `500` | block 層級置換次數 |
| `classify.svm_C` / `lr_C` | 見檔案 | 內層 LORO 選擇的候選值 |
| `classify.finetune.enabled` | `false` | 是否微調；小樣本建議先關 |
| `classify.finetune.epochs` / `lr_backbone` / `lr_head` / `batch_size` / `train_last_n_layers` | `10` / `1e-5` / `1e-3` / `8` / `2` | 只解凍最後 n 層 Mamba2 block |
| `seed` | `42` | 全域種子 |

## 3. 常用指令列覆寫

| 指令 | 覆寫 |
|---|---|
| `run_experiment.py --hand L` | `hand` |
| `run_experiment.py --trigger parallel` | `trigger.backend` |
| `run_experiment.py --no-questionnaire` | `questionnaire.enabled` |
| `run_experiment.py --start-block N` | 從第 N 個 block 續跑 |
| `scripts/*.py --config path.yaml` | 改用其他分析設定檔 |
| `04_stats.py --n-perm N`、`06_classify.py --n-perm N` | 置換次數 |
| `run_pipeline.py --fast` | 減少置換次數，**僅供快速檢查，不可用於報告** |

## 4. 改設定的注意事項

- 改 `viewed_hands`、`hand`、`n_rounds` 或 `order_seed_base` 會改變條件排程；已錄的資料應以錄製當時的設定分析 (`schedule.json` 存有當時的設定)。
- 改了前處理或切段參數後，用 `run_pipeline.py --from N` 從對應步驟重跑。
- 設定檔是實驗紀錄的一部分：`schedule.json` 會存下錄製當時的完整實驗設定。
