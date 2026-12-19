# Trigger 規格

本文件是 trigger 的完整規格。單一事實來源是程式碼 [`rhi_eeg/event_codes.py`](../rhi_eeg/event_codes.py)，實驗程式、模擬器與分析程式都從該檔匯入；本文件與程式不一致時，以程式為準，並請修正本文件。

## 1. 基本規則

- 每個 trigger 是 1–255 的 8-bit 整數，脈衝寬度由 `config/experiment.yaml` 的 `trigger.pulse_ms` 決定 (預設 10 ms)，送完後資料線歸零。
- 每個事件**同時**做兩件事：送 trigger、立即寫入 CSV (`sub-XX_task-rhi_events.csv`)。因此即使 trigger 硬體失效，CSV 仍有完整事件序列。
- **條件資訊編在 block 起始碼**；其他事件的碼不分條件。

## 2. 碼表

### 2.1 Block 起始碼 (條件)

`碼 = 手的偏移量 (右 10、左 20) + 觀看的手序號 (Own 1、Other 2、Print 3)`，見 `block_code()`。序號來自 `event_codes.py` 的 `VIEWED = ["Own", "Other", "Print"]`。`block_code()` 用這個清單算碼，與 `experiment.yaml` 的 `viewed_hands` 順序無關 (yaml 的順序只影響 `schedule.py` 的條件排列；yaml 內的註解寫「順序決定 trigger 代碼」，與程式實作不符，以程式為準)。

| 觀看的手 | 右手 | 左手 |
|---|---|---|
| Own（自己的手） | 11 | 21 |
| Other（他人的手） | 12 | 22 |
| Print（印刷假手） | 13 | 23 |

戳點起點 = block 起始碼的時間 + 0.1 s：`run_experiment.py` 以 `event("block_start", ...) + 0.1` 作為 `t_on`，之後按壓的節拍都從 `t_on` 起算 (見 `run_experiment.py` 的 tapping 區段)；`io.py` 的 `TAP_ONSET_AFTER_BLOCK_START` 對應分析端的偏移。

### 2.2 其他事件

| 碼 | 常數 | 事件 | 備註 |
|---|---|---|---|
| 1 | `TAP_PRESS` | 每次按壓 | **預設不送**，見 2.3 |
| 2 | `TAP_RELEASE` | 每次放開 | **預設不送**，見 2.3 |
| 30 | `BLOCK_END` | 60 s 戳點結束 | |
| 40 | `QUESTION` | 問卷開始 | 關閉問卷時不送 |
| 50 | `SHAKE` | 甩手期開始 | |
| 60 / 61 | `REST_START` / `REST_END` | 靜止休息的開始 / 結束 | |
| 100 / 101 | `EXP_START` / `EXP_END` | 實驗開始 / 結束 | block trigger 失效時的單點對齊錨點 |
| 111–119 | `ROUND_BASE` + 輪數 | 第 N 輪開始 | 預設 5 輪，即 111–115；`NAMES` 只註冊到第 9 輪 |

### 2.3 為什麼預設不送敲擊 trigger

節拍提示 (beep) 與實際碰觸相差超過 100 ms，而本實驗沒有壓電感測器，無法偵測實際碰觸時間。敲擊 trigger 因此不可信，`experiment.yaml` 設為 `send_tap_triggers: false`，分析也不使用按壓時間 (`analysis.yaml` 的 `epoching.press_locked: false`)。

設為 `true` 時才會送 1 和 2。不送時，CSV 的 `tap_press` / `tap_release` 列仍會寫入，只是 `code` 欄為空。

## 3. 後端

| 後端 | 用途 | 設定 |
|---|---|---|
| `dummy` | 只印出與記錄，不需硬體。上機前彩排用，**是 `experiment.yaml` 的預設** | |
| `parallel` | PsychoPy 平行埠，助教範例位址 `0x3FF8` | `trigger.parallel_address`；實際位址到現場用裝置管理員確認 |
| `serial` | USB-TTL 轉接器，電腦沒有平行埠時使用。每次寫 1 byte，脈衝寬度由轉接器決定 | `trigger.serial_port` (例如 `COM3`)；需安裝 `pyserial` |

選擇方式：改 `trigger.backend`，或在指令加 `--trigger parallel`。**正式錄製前務必確認不是 `dummy`**，否則 EEG 裡不會有 marker。

接到放大器 trigger 輸入前，須與助教確認腳位與電壓。

## 4. 現場測試

```powershell
python experiment/test_trigger.py --backend parallel --address 0x3FF8
```

依序送出 16 個碼：`1, 2, 11, 12, 13, 21, 22, 23, 30, 40, 50, 60, 61, 100, 101, 64`，間隔預設 1 s (`--interval` 可改)。其中 64 是助教範例碼。在 CURRY 確認這 16 個 marker 全部出現、順序正確、間隔約 1 s。

## 5. 分析端如何使用

實作在 [`rhi_eeg/io.py`](../rhi_eeg/io.py) 的 `read_events()` 與 `align()`。

1. **讀取**：EEG 若有 stim 通道，從中取事件；否則把數字型 annotation 當作事件。
2. **條件標籤不是從 trigger 數值解出來的**。hand、viewed、round 都來自 CSV。
3. **trigger 只用來對時**：EEG 中的 block 起始碼 (11–13、21–23) 必須與 CSV 的 `block_start` 碼逐一相同、順序一致。中斷後用 `--start-block` 續跑時，被中斷的 block 的 trigger 也已送出，所以 EEG 裡會比有效 block 多出這些碼，CSV 也會記錄它們。
4. **時鐘對齊**：每次 run (每次啟動 `run_experiment.py`) 的 PsychoPy 時鐘都從 0 重新開始，所以對每個 run 各自做線性擬合 `t_eeg = slope × t_csv + intercept`，同時校正偏移與時鐘漂移，再把每個 CSV 事件換算成 `eeg_time`。之後切段、統計、分類都用 `eeg_time`。
5. **品質檢查**：最大殘差應小於 20 ms。執行 `py scripts/01_inspect_raw.py --sub N`，會印出 EEG 中各碼的次數與殘差，`alignment method` 應為 `triggers`。

### 5.1 trigger 失效時的備援

| 情況 | 做法 | 限制 |
|---|---|---|
| EEG 中的 block 碼與 CSV 不一致，但有 EXP_START (100) | 自動以 EXP_START 當單點錨點 | 只能對齊固定偏移，**不校正漂移**，會印警告 |
| 完全沒有 trigger | `--offset <EEG 中 exp_start 的時間(秒)>` 手動指定 | 同上；須自行目視檢查 |
| CSV 有多次 run (用過 `--start-block`) 且碼不一致 | **無法備援**，會直接報錯 | 先修正 marker 清單；單一 offset 無法對齊多個 run |

## 6. 修改碼表的注意事項

- 新增或修改碼時，只改 `event_codes.py`，並同步更新本文件、`test_trigger.py` 的 `SEQ` 與 `CHANGELOG.md`。
- 1–255 以外的值無法經 8-bit 資料線送出。
- `test_trigger.py` 的測試序列最後送一個 64 (助教範例碼)，新增碼時避免與它衝突。
