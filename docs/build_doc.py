# -*- coding: utf-8 -*-
"""Build ../RHI_EEG_專案流程與技術文件.docx (python-docx). usage: py docs/build_doc.py"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT = Path(__file__).resolve().parents[2] / "RHI_EEG_專案流程與技術文件.docx"
CJK = "Microsoft JhengHei"
LAT = "Calibri"
MONO = "Consolas"
ACCENT = RGBColor(0x1F, 0x4E, 0x79)

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
for side in ("left_margin", "right_margin"):
    setattr(sec, side, Cm(2.2))
sec.top_margin = sec.bottom_margin = Cm(2.0)


def set_font(run_or_style, size=None, bold=None, color=None, mono=False):
    f = run_or_style.font
    f.name = MONO if mono else LAT
    rpr = run_or_style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    fonts.set(qn("w:eastAsia"), CJK)
    fonts.set(qn("w:ascii"), MONO if mono else LAT)
    fonts.set(qn("w:hAnsi"), MONO if mono else LAT)
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if color is not None:
        f.color.rgb = color


st = doc.styles["Normal"]
set_font(st, 10.5)
st.paragraph_format.space_after = Pt(4)
st.paragraph_format.line_spacing = 1.15
for lvl, size in ((1, 16), (2, 13), (3, 11.5)):
    h = doc.styles[f"Heading {lvl}"]
    set_font(h, size, True, ACCENT)
    h.paragraph_format.space_before = Pt(14 if lvl == 1 else 10)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True


def H(text, lvl=1):
    doc.add_heading(text, lvl)


def P(text="", bold_prefix=None, italic=False, size=None):
    p = doc.add_paragraph()
    if bold_prefix:
        r = p.add_run(bold_prefix)
        set_font(r, size, True)
    r = p.add_run(text)
    set_font(r, size)
    r.italic = italic
    return p


def B(items, style="List Bullet"):
    for it in items:
        p = doc.add_paragraph(style=style)
        if isinstance(it, tuple):
            r = p.add_run(it[0]); set_font(r, None, True)  # noqa: E702
            r = p.add_run(it[1]); set_font(r)  # noqa: E702
        else:
            r = p.add_run(it); set_font(r)  # noqa: E702
        p.paragraph_format.space_after = Pt(2)


def N(items):
    B(items, "List Number")


def shade(cell, hex_):
    tcpr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hex_)  # noqa: E702
    tcpr.append(s)


def T(header, rows, widths=None, size=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        set_font(r, size, True, RGBColor(0xFF, 0xFF, 0xFF))
        shade(c, "1F4E79")
    for k, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            set_font(r, size, mono=str(v).startswith("python ") or str(v).endswith(".py"))
            if k % 2:
                shade(cells[i], "EAF1F8")
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def CODE(lines):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    c = t.rows[0].cells[0]
    shade(c, "F3F3F3")
    c.text = ""
    for i, ln in enumerate(lines if isinstance(lines, list) else lines.split("\n")):
        p = c.paragraphs[0] if i == 0 else c.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(ln)
        set_font(r, 8.5, mono=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def CMD(when, cmd, what):
    """Command card: when / command / what it does."""
    p = P("", bold_prefix="時機：")
    set_font(p.add_run(when))
    CODE(cmd)
    p = P("", bold_prefix="它在做什麼：")
    r = p.add_run(what); set_font(r)  # noqa: E702


# =====================================================================
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("視觸覺 (RHI-like) EEG 實驗 × EEGMamba\n專案流程、程式架構與技術文件")
set_font(r, 20, True, ACCENT)
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("神經造影與調控技術 期末專題 · Group 3 · 版本 1.0 · 2026-12-11")
set_font(r, 10.5, color=RGBColor(0x59, 0x59, 0x59))

P("本文件把期末專題從「準備程式」到「繳交報告」的每一步具體化：要做什麼、何時做、執行哪一支程式、"
  "產出什麼、怎樣才算完成。程式碼已實作並以模擬資料完成端對端驗收，位於 "
  "Final_Project/RHI_EEG_Project/。", size=10.5)
B([("依據：", "作業說明 Final_Project.pdf、提案 (11/2)、進度報告 (11/30, Final_Project_Progress_Group3.pptx)、"
            "Assignment 3 EEGMamba 報告與其 Bonus 2 純 PyTorch 實作。"),
   ("設計版本：", "以 11/30 進度報告為準：觀看的手 3 類 (Own / Other / Print) × 受刺激手 2 隻 (左 / 右) = 6 種段落、每人 5 輪、"
                "EEGMamba 凍結特徵 + SVM/LR，並與頻帶功率基準比較。"),
   ("受試者數：", "作業規定至少 2 位 (含 1 位組員)。Report_Revised 草稿寫 1 位，與規定不符，本文件一律以 ≥2 位規劃。"),
   ("AI 使用界線：", "作業允許 AI 協助寫程式；但分析流程的決定、結果解讀、模型選擇理由與報告內容須由組員完成，"
                   "本文件中的分析設計應由組員確認後採用。")])

# =====================================================================
H("1. 作業要求對照表")
T(["作業要求", "本專案的做法", "對應程式 / 產出"], [
    ["32 通道 EEG、情緒或狀態分類", "狀態分類：同步戳點時觀看 Own / Other / Print 三種手 (3 類，chance 33.3%)",
     "experiment/run_experiment.py"],
    ["≥2 位受試者 (含組員)", "每人 5 輪 × 6 條件 (左右手 × 3) = 30 blocks，每類 50 個 4-s 片段 (符合每類 40–60 個建議)", "config/experiment.yaml"],
    ["上機前實驗程式須完成 (trigger 除外)", "PsychoPy 實驗程式 + dummy trigger 已完成，可模擬彩排", "--simulate 模式、test_trigger.py"],
    ["統計分析 (ERP / band power / 時頻)", "頻帶功率地形圖、置換 F 檢定 (FWER)、tap vs rest、各條件 PSD、問卷 Friedman",
     "scripts/04_stats.py"],
    ["解碼分析 (找出通道與時段)", "逐通道 / 逐頻帶 / 分區解碼；block 內時間位置 (20–60 s 中哪一段最好分)", "scripts/05_decoding.py"],
    ["EEG foundation model 分類", "EEGMamba (Wang et al., 2025) 凍結特徵 Method A/B + LR/SVM；可選擇性微調；與 BP 基準比較",
     "scripts/06_classify.py"],
    ["避免混淆 (亮度、動作、肌電)", "分區解碼 (枕葉 vs 中央頂葉)、問卷驗證、條件順序每輪不同、丟前 20 s、ICA、片段剔除",
     "regions 設定、schedule.py"],
    ["書面報告 IEEE 格式 + 流程圖", "第 8 節列出每張圖表對應的報告章節", "results/、07_summary.py"],
], [4.2, 8.2, 4.2])

# =====================================================================
H("2. 專案完整流程")
H("2.1 時程 (今天 12/11 → 報告 12/20、口頭 12/21)", 2)
T(["日期", "階段", "要完成的事", "完成標準"], [
    ["12/11–12/12", "P0 程式就緒", "安裝環境、下載權重、跑 99_smoke_test、實驗彩排、確認通道清單", "smoke test ALL PASS；彩排 CSV 完整"],
    ["12/12–12/13", "P1 器材教學", "約助教教學；test_trigger 對照 CURRY marker；記下實際通道名稱與取樣率", "14 個測試碼全部出現在 CURRY"],
    ["12/13–12/15", "P2 試錄 + 正式收資料", "受試者 1 (組員)、受試者 2；每人實驗約 75–90 分鐘 (不含戴帽)", "每人 30 blocks、CSV 與 EEG 檔齊全"],
    ["收完當天", "P3 檢查", "01_inspect_raw：trigger 對齊殘差 < 20 ms、通道齊全", "alignment method = triggers"],
    ["12/15–12/17", "P4 分析", "02 前處理 (確認 ICA) → 03 切段 → 04 統計 → 05 解碼 → 06 分類", "results/sub-XX 圖表齊全"],
    ["12/17–12/18", "P5 彙整與解讀", "07_summary；判讀正向對照、視覺混淆、EEGMamba vs BP", "結果表、討論重點"],
    ["12/18–12/20", "P6 報告", "IEEE 書面報告 (Word)、20 分鐘簡報", "12/20 23:59 上傳 Moodle"],
], [2.4, 2.8, 7.4, 4.0])
H("2.2 流程步驟 (資料流)", 2)
CODE([
    "[P0] 設定檔 config/*.yaml ─► 實驗彩排 (--simulate) ─► 模擬資料 + 完整分析 (99_smoke_test)",
    "[P1] test_trigger.py ─► CURRY 出現正確 marker",
    "[P2] run_experiment.py ──► data/raw/sub-XX/  {EEG 檔 (CURRY 匯出), events.csv, ratings.csv, schedule.json}",
    "[P3] 01_inspect_raw ──► 通道 / trigger / 對齊檢查 + QC 圖",
    "[P4] 02_preprocess : 對齊事件 → 通道對應 → 60 Hz notch → 0.3–75 Hz → 200 Hz → 壞通道 → ICA → 內插 → 平均參考",
    "     03_epoch      : 每 block 20–60 s → 10 × 4 s 片段 (32×800)；rest 片段",
    "     04_stats      : 頻帶功率、置換 F 檢定、tap vs rest、時頻圖、問卷",
    "     05_decoding   : 通道 / 頻帶 / 分區 / 時間解碼 (BP + LDA, LORO)",
    "     06_classify   : EEGMamba 凍結特徵 (A: 200 維, B: 32×200=6400 維) vs BP；LORO + block 置換檢定",
    "[P5] 07_summary ──► results/summary_*.csv / .md ──► 報告圖表",
])

# =====================================================================
H("3. 使用 EEG 器材之前必須準備好的程式碼")
P("助教規定：與助教約器材教學前，實驗設計與實驗程式必須完全準備好 (trigger 功能可先註解，到現場再測)。"
  "下表是上機前的檢查清單；全部打勾才去約時間。")
T(["#", "項目", "檔案 / 指令", "驗收方式"], [
    ["1", "實驗參數定案 (時間、輪數、問卷題目)", "config/experiment.yaml", "組員共同確認並記錄版本"],
    ["2", "實驗呈現程式 (提示、節拍 beep、問卷、CSV 記錄)", "experiment/run_experiment.py", "--simulate 跑完 30 blocks，CSV 事件數正確"],
    ["3", "條件順序隨機化 (每輪不同排列、可重現)", "rhi_eeg/schedule.py", "schedule.json 中每輪順序不同"],
    ["4", "Trigger 代碼表 + 三種後端 (dummy / parallel / serial)", "rhi_eeg/event_codes.py、experiment/triggers.py", "dummy 模式印出代碼"],
    ["5", "Trigger 現場測試程式", "experiment/test_trigger.py", "教學時段用；dummy 先跑通"],
    ["6", "(已放棄) 壓電 + Arduino TTL 盒：無法接上放大器", "experiment/arduino/rhi_trigger/rhi_trigger.ino", "Serial Monitor 校正閾值；接線須助教同意"],
    ["7", "分析環境 + EEGMamba 權重", "00_download_weights.py、00_check_env.py", "ENVIRONMENT OK；權重 strict 載入"],
    ["8", "整條分析流程 (讀檔→分類)", "scripts/02–07、run_pipeline.py", "99_smoke_test 全部 PASS"],
    ["9", "收資料當天紀錄表 (受試者、阻抗、異常事件)", "本文件 5.6 節", "列印帶到現場"],
], [0.7, 5.6, 5.8, 4.5])
P("為什麼需要「模擬資料」測試：", bold_prefix=None)
B(["01_make_synthetic.py 依照真實實驗的時間軸與 trigger 代碼產生假 EEG，並植入已知效應 (中央頂葉 alpha/beta 依 Own < Other < Print 降低、"
   "戳點時對側 (右手→C3、左手→C4) 的 mu/beta 去同步化、press 誘發反應、60 Hz 雜訊與眨眼)。",
   "有效應 (sub-90) 時流程必須找回效應；無效應 (sub-91) 時準確率必須接近機率值——用來抓資料洩漏 (leakage) 等程式錯誤。",
   "正式資料只能錄一次；先用模擬資料把程式錯誤排除，收資料當天才不會因為程式問題浪費受試者時間。"])

# =====================================================================
H("4. 專案程式碼架構")
CODE([
    "Final_Project/",
    "├─ RHI_EEG_專案流程與技術文件.docx        ← 本文件",
    "└─ RHI_EEG_Project/",
    "   ├─ README.md                          常用指令速查",
    "   ├─ requirements-analysis.txt          分析環境套件",
    "   ├─ requirements-experiment.txt        實驗電腦 (PsychoPy) 套件",
    "   ├─ config/",
    "   │  ├─ experiment.yaml                 實驗：手、條件、輪數、時間、問卷、trigger 後端",
    "   │  └─ analysis.yaml                   分析：路徑、32 通道固定順序、分區、濾波、頻帶、CV、微調",
    "   ├─ experiment/                        (實驗電腦執行)",
    "   │  ├─ run_experiment.py               主程式：setup → 60 s 戳點 → 問卷 → 甩手 30 s → 靜止 30 s",
    "   │  ├─ ui.py                           PsychoPyUI (正式) / ConsoleUI (模擬彩排)",
    "   │  ├─ triggers.py                     DummyTrigger / ParallelTrigger(0x3FF8) / SerialTrigger",
    "   │  ├─ test_trigger.py                 現場送測試碼，對照 CURRY",
    "   │  └─ arduino/rhi_trigger/rhi_trigger.ino   壓電偵測 + 8-bit TTL 輸出 (選用)",
    "   ├─ rhi_eeg/                           共用函式庫 (分析電腦)",
    "   │  ├─ event_codes.py  schedule.py  config.py",
    "   │  ├─ io.py           讀 CURRY/FIF/EDF/BDF/SET/VHDR、讀 trigger、與 CSV 對齊 (含時鐘漂移校正)",
    "   │  ├─ preprocess.py   通道對應、濾波、重取樣、壞通道、ICA、平均參考",
    "   │  ├─ epoching.py     4-s 片段 (N×32×800)、rest 片段、(選用) press-locked epochs",
    "   │  ├─ features.py     Welch PSD、log 頻帶功率",
    "   │  ├─ stats.py        block 平均、置換 F 檢定 (max-stat)、Wilcoxon、Friedman",
    "   │  ├─ decoding.py     通道 / 頻帶 / 分區 / block 內位置解碼",
    "   │  ├─ eegmamba_torch.py  純 PyTorch EEGMamba (載入官方權重，Windows 可跑)",
    "   │  ├─ foundation.py   Method A/B 特徵擷取、選擇性微調",
    "   │  ├─ classify.py     LORO 巢狀 CV、指標、block 置換檢定",
    "   │  └─ synthetic.py    依實驗流程產生模擬資料",
    "   ├─ scripts/  00_check_env  00_download_weights  01_make_synthetic  01_inspect_raw",
    "   │            02_preprocess  03_epoch  04_stats  05_decoding  06_classify  07_summary",
    "   │            run_pipeline.py  99_smoke_test.py",
    "   ├─ models/pretrained_EEGMamba.pth     (下載後)",
    "   ├─ data/raw/sub-XX/  data/derivatives/sub-XX/",
    "   └─ results/sub-XX/  results/summary_*.csv",
])
H("4.1 設計原則", 2)
B([("設定與程式分離：", "所有參數放 YAML；改時間、通道、頻帶不需要改程式，且設定檔本身就是實驗規格的紀錄。"),
   ("單一事實來源：", "trigger 代碼 (event_codes.py) 與條件排程 (schedule.py) 同時被實驗程式、模擬器與分析程式匯入，避免兩邊不一致。"),
   ("雙環境：", "實驗電腦只需 PsychoPy + PyYAML；分析電腦需要 MNE / scikit-learn / PyTorch。experiment/ 不匯入任何分析套件。"),
   ("步驟化、可重跑：", "每一步讀上一步的檔案、寫自己的輸出；改了某步參數只需從該步重跑 (run_pipeline --from N)。"),
   ("防呆與可追溯：", "CSV 每列立即寫入 (當機不遺失)、可從指定 block 續跑、每步輸出 JSON 報告 (壞通道、ICA 排除、對齊殘差)。"),
   ("正確的評估單位：", "同一 block 內 10 個片段高度相關；交叉驗證與置換檢定一律以「輪 / block」為單位。")])

# =====================================================================
H("5. 技術文件：規格書")
H("5.1 軟體需求規格 (SRS)", 2)
T(["ID", "功能需求", "實作位置"], [
    ["FR-1", "依受試者編號產生可重現、每輪不同的條件順序", "schedule.make_schedule"],
    ["FR-2", "給實驗者的視覺提示與 press/release 節拍 beep (3 s / 3 s)，顯示 induction / analysis 階段", "run_experiment.py, ui.py"],
    ["FR-3", "每個事件同時送出 trigger 並寫入 CSV (含實驗時間與牆鐘時間)", "run_experiment.event()"],
    ["FR-4", "每個條件後收集 3 題 1–7 分問卷並記錄", "ui.rating, *_ratings.csv"],
    ["FR-5", "Esc 中止、--start-block 續跑", "run_experiment.py"],
    ["FR-6", "無 PsychoPy 也能模擬彩排 (加速時間)", "ConsoleUI, --simulate"],
    ["FR-7", "讀取 CURRY 或匯出格式；EEG trigger 與 CSV 自動對齊並校正時鐘漂移 (續跑時逐段對齊、重做的 block 取最後一次)；trigger 失效時可用 --offset", "io.align"],
    ["FR-8", "前處理、切段、統計、解碼、分類各為獨立指令，輸出圖表與 JSON/CSV", "scripts/02–06"],
    ["FR-9", "EEGMamba 凍結特徵擷取 (任意通道子集)，可選擇微調最後 n 層", "foundation.py"],
    ["FR-10", "跨受試者彙整表", "07_summary.py"],
], [1.4, 11.0, 4.2])
T(["ID", "非功能需求", "規格"], [
    ["NFR-1", "時間精度", "trigger 脈衝 10 ms；trigger 與 CSV 對齊殘差 < 20 ms (01_inspect_raw 檢查)"],
    ["NFR-2", "可重現", "所有亂數固定種子 (schedule、ICA、CV、置換)；參數全在 YAML"],
    ["NFR-3", "運算資源", "EEGMamba 純 PyTorch 版可在 Windows CPU 執行；32×4 tokens/片段，240 片段擷取約數秒"],
    ["NFR-4", "資料安全", "原始檔放 data/raw 不覆寫；受試者以 sub-XX 代號，不寫姓名"],
    ["NFR-5", "可驗證", "99_smoke_test 自動檢查 5 項；錄資料前必須 ALL PASS"],
], [1.4, 3.4, 11.8])

H("5.2 實驗規格書", 2)
T(["項目", "規格"], [
    ["實驗類型", "類橡膠手錯覺 (RHI-like) 同步視觸覺刺激，within-subject 狀態分類"],
    ["條件", "觀看的手：Own (看自己的手) / Other (自己手遮住、看協助者的手) / Print (自己手遮住、看彩色手部照片)；受刺激手：左、右各做 (共 6 種段落)。每輪 6 個 block，同一隻手的 3 個 block 連著做，先做哪隻手每輪輪替"],
    ["Block 時間軸", "setup (不計時) → 倒數 3 s → 戳點 60 s (press 3 s / release 3 s × 10) → 問卷 → 甩手 30 s → 靜止 30 s"],
    ["分析窗", "戳點開始後 20–60 s (前 20 s 為 induction 丟棄) → 10 個 4 s 片段；靜止期 5–30 s → 6 個 rest 片段"],
    ["輪數與順序", "5 輪；每輪三條件各一次，排列每輪不同 (6 種排列取 5 種，種子 = 2026 + 受試者編號)"],
    ["資料量 / 人", "6 類 × 50 片段 = 300 (+ 180 rest)"],
    ["時間 / 人", "約 30 × 2.5–3 分 ≈ 75–90 分鐘 (不含戴帽)；可在輪與輪之間讓受試者休息"],
    ["問卷 (1–7)", "Q1 擁有感：我感覺眼前看到的那隻手是我自己的手；Q2 觸覺轉移：觸碰位置就是我看到棒子碰到的地方；Q3 控制題：好像有不只一隻手"],
    ["混淆控制", "同一位實驗者、同節拍戳點；三種手擺同一位置與姿勢；燈光固定；受試者注視手不看螢幕；條件間甩手 + 靜止讓狀態重置"],
    ["受試者", "≥2 位 (含 1 位組員)，同意書；記錄慣用手、年齡、睡眠"],
], [3.0, 13.6])
P("Trigger 代碼表 (rhi_eeg/event_codes.py)：", bold_prefix=None)
T(["代碼", "事件", "說明"], [
    ["1 / 2", "TAP_PRESS / TAP_RELEASE", "每次按壓 / 放開；預設不送 (send_tap_triggers: false)，因 beep 與實際按壓差 >100 ms"],
    ["4", "PIEZO", "壓電偵測到實際接觸 (Arduino；本次未使用)"],
    ["11 / 12 / 13", "BLOCK_START 右手 × Own / Other / Print", "戳點開始前 0.1 s 送出；分析以此 marker + 0.1 s 為戳點起點"],
    ["21 / 22 / 23", "BLOCK_START 左手 × Own / Other / Print", "同上"],
    ["30", "BLOCK_END", "60 s 戳點結束"],
    ["40 / 50", "QUESTION / SHAKE", "問卷開始 / 甩手開始"],
    ["60 / 61", "REST_START / REST_END", "靜止期 (正向對照 rest 片段)"],
    ["100 / 101", "EXP_START / EXP_END", "無 block trigger 時的單點對齊錨點"],
    ["111–115", "ROUND_START", "110 + 輪次"],
], [2.4, 6.0, 8.2])
P("硬體：預設使用助教範例的平行埠 (psychopy.parallel, 位址 0x3FF8，實際位址到現場用裝置管理員確認)。"
  "若現場電腦無平行埠，可改 serial 後端 + Arduino：PC 送 1 byte → Arduino D2–D9 輸出 8-bit TTL 10 ms；"
  "壓電薄膜接 A0，超過閾值輸出代碼 4。接到放大器 trigger 輸入前務必與助教確認腳位與電壓。")

H("5.3 資料規格", 2)
T(["檔案", "內容 / 欄位"], [
    ["data/raw/sub-XX/sub-XX_task-rhi_eeg.<ext>", "CURRY 原始檔 (.cdt) 或匯出的 .edf/.bdf (須保留 trigger)"],
    ["sub-XX_task-rhi_events.csv", "subject, block, round, hand, viewed, event, code, t (實驗時鐘秒), wall_time"],
    ["sub-XX_task-rhi_ratings.csv", "subject, block, round, hand, viewed, item, rating, t"],
    ["sub-XX_task-rhi_schedule.json", "產生時間、完整實驗設定、條件順序"],
    ["derivatives/.../sub-XX_events_aligned.csv", "events.csv + eeg_time (EEG 時間軸秒)"],
    ["derivatives/.../sub-XX_blocks.csv", "block, round, hand, viewed, tap_on, block_end, rest_start, rest_end"],
    ["derivatives/.../sub-XX_prep_raw.fif", "前處理後連續 EEG：32 ch 固定順序、200 Hz、平均參考"],
    ["derivatives/.../sub-XX_segments.npz", "X: (N, 32, 800) float32 µV；ch_names。EEGMamba 輸入 = X.reshape(N,32,4,200)/100"],
    ["derivatives/.../sub-XX_segments.csv", "block, round, hand, viewed, kind (tap/rest), label, seg_idx, t_in_block, onset_s, ptp_uv, bad"],
    ["derivatives/.../sub-XX_tap-epo.fif", "press-locked epochs；只在 analysis.yaml 設 press_locked: true 時產生 (預設不產生)"],
    ["derivatives/.../sub-XX_emb_<region>.npz", "EEGMamba 特徵快取 A (N,200)、B (N,C×200)，附權重指紋；換權重自動重算"],
], [6.2, 10.4])

H("5.4 分析規格", 2)
T(["步驟", "參數 / 方法", "理由"], [
    ["通道", "config 固定 32 通道順序；名稱不分大小寫對應", "EEGMamba 無電極身分嵌入，空間資訊靠通道順序，所有受試者必須一致"],
    ["濾波", "60 Hz (含諧波) notch；0.3–75 Hz band-pass", "與 EEGMamba 預訓練一致；台灣市電 60 Hz"],
    ["重取樣", "200 Hz", "EEGMamba 每 patch = 1 s = 200 點"],
    ["壞通道", "log 標準差 robust z > 5 或平坦 → 內插；可 --bads 手動加", "避免單一通道主導特徵"],
    ["ICA", "20 成分，1 Hz 高通副本擬合；以 EOG (無則 Fp1/Fp2) 自動找眨眼成分；可 --ica-exclude 覆寫", "去除眼動；須人工看成分圖確認"],
    ["參考", "平均參考", "與預訓練資料處理相容"],
    ["片段剔除", "峰對峰 > 250 µV 標 bad (不進統計/分類)", "殘餘動作雜訊"],
    ["頻帶", "delta 1–4、theta 4–8、alpha/mu 8–13、beta 13–30、gamma 30–45 Hz (gamma 解讀需注意 EMG)", "RHI 文獻報告 alpha/beta 降低"],
    ["統計", "block 平均 → 單因子 F；標籤在輪內置換 2000 次；max-statistic FWER 校正", "N 小、非常態、需控制 32×5 次多重比較"],
    ["正向對照", "對側 C3 (右手) / C4 (左手) mu/beta：tap vs rest，配對 Wilcoxon (block 為單位)", "觸覺刺激應產生 ERD；失敗表示資料或流程有問題"],
    ["解碼", "log BP + shrinkage LDA，LORO；通道 / 頻帶 / 分區 / block 內位置", "找出可分辨的通道與時段；分區檢查視覺混淆"],
    ["分類 (FM)", "EEGMamba 凍結：A (200 維) + LR；B (6400 維) + LR / 線性 SVM / RBF SVM；分區子集 B + LR", "N 小 → 凍結 + 線性模型最穩；B 保留通道資訊"],
    ["基準", "BP + LDA、BP + 線性 SVM", "回答「預訓練表徵是否優於傳統特徵」"],
    ["微調 (選用)", "最後 2 層 + BatchNorm/線性 head，lr 1e-5 / 1e-3，10 epochs，類別加權 loss，只在訓練折內", "進度報告顯示 3 epoch 全微調無改善；列為延伸"],
    ["已知限制", "凍結特徵對振幅縮放近乎不變 (振幅 ×2 特徵只變 12%，換一段訊號變 45%)", "純頻帶功率差異 (ERD) 可能編碼不足；報告中應與 BP 對照討論"],
    ["評估", "LORO 5 折；內層 LORO 選 C；balanced accuracy、Cohen's κ、macro-F1、混淆矩陣", "避免同 block 片段洩漏"],
    ["顯著性", "最佳 BP 與最佳 EEGMamba 模型做 block 層級置換 (500 次)", "片段非獨立，不能用二項檢定"],
], [2.2, 7.6, 6.8])

H("5.5 測試與驗收規格", 2)
T(["ID", "測試", "指令", "通過標準"], [
    ["T1", "環境與權重", "py scripts/00_check_env.py", "ENVIRONMENT OK、權重 strict 載入"],
    ["T2", "實驗彩排", "py experiment/run_experiment.py --sub 99 --simulate", "30 blocks、300 個 tap_press 紀錄、exp_end"],
    ["T3", "已知效應找回", "99_smoke_test (sub-90)", "BP+LDA viewed > 0.6"],
    ["T4", "無效應不洩漏", "99_smoke_test (sub-91)", "BP+LDA viewed < 0.55"],
    ["T5", "正向對照", "99_smoke_test", "tap vs rest > 0.8；F 檢定有顯著通道"],
    ["T6", "Trigger 硬體", "python experiment/test_trigger.py --backend parallel", "CURRY 收到 14 個碼、順序正確"],
    ["T7", "真實資料對齊", "py scripts/01_inspect_raw.py --sub N", "method = triggers、殘差 < 20 ms"],
], [1.0, 3.2, 7.4, 5.0])
P("本次實作已在分析電腦 (Windows, Python 3.14, MNE 1.13) 上以模擬資料跑過 T2–T5；"
  "EEGMamba 權重尚未下載，故 EEGMamba 模型目前以隨機權重測試流程 (結果接近機率值屬預期)，下載後需重跑 T1 與 06。")

H("5.6 收資料當天 SOP 與紀錄表", 2)
N(["前一天：充電、列印紀錄表與同意書、準備隔板 / 協助者 / 手部照片面紙盒 / 戳棒；跑一次 --simulate。",
   "到場：開 CURRY，戴帽、上膠，阻抗依助教標準；記錄實際取樣率與通道名稱。",
   "test_trigger.py 確認 CURRY 收到所有測試碼。",
   "CURRY 開始錄製 → 執行 run_experiment.py --sub N → 按 space 開始。",
   "每個 block：依畫面佈置 → 受試者注視眼前的手、身體不動 → 實驗者依 beep 同步戳兩隻手 → 問卷口頭回答由實驗者輸入。",
   "異常 (咳嗽、移動、trigger 未亮) 記在紀錄表 (block 編號 + 時間)；嚴重時按 Esc，CURRY 保持錄製，之後用 --start-block 續跑。",
   "結束：停止錄製、存檔、匯出；把 EEG 檔與 data/raw/sub-XX 的 CSV 一起備份兩份。",
   "當天執行 01_inspect_raw.py，確認對齊無誤後再讓受試者離開 (必要時補錄)。"])
T(["欄位", "填寫"], [["受試者代號 / 日期 / 實驗者", ""], ["慣用手 / 年齡 / 睡眠時數", ""],
                    ["取樣率 / 參考電極 / 阻抗", ""], ["CURRY 檔名", ""], ["異常事件 (block, 時間, 描述)", ""],
                    ["壞通道 (現場觀察)", ""]], [6.0, 10.6])

H("5.7 風險與對策", 2)
T(["風險", "對策"], [
    ["三種手外觀不同 → 分類學到視覺差異而非擁有感", "分區解碼 (枕葉 vs 中央頂葉)、問卷驗證操弄、報告中明確限制；可討論加入非同步戳點控制"],
    ["片段相關造成準確率灌水", "LORO、block 層級置換；99_smoke_test 的無效應檢查"],
    ["Trigger 失效", "CSV 全程記錄 + EXP_START 錨點 / --offset 手動對齊"],
    ["CURRY 檔讀不進 MNE", "從 CURRY 匯出 EDF/BDF (保留 trigger 通道)，io.py 自動支援"],
    ["通道名稱與 config 不同", "01_inspect_raw 列出缺少的通道 → 修改 analysis.yaml"],
    ["預訓練領域落差 (臨床/睡眠 EEG)", "與 BP 基準比較並如實報告 null result"],
    ["時間 / 疲勞漂移", "每輪順序不同；輪內置換；兩人分開分析"],
], [6.0, 10.6])

# =====================================================================
H("6. 程式碼使用說明：什麼時候、執行什麼、它在做什麼")
P("所有指令都在 Final_Project/RHI_EEG_Project/ 資料夾內、以 PowerShell 執行。分析環境用一般 Python；"
  "實驗程式在實驗電腦的 PsychoPy 環境執行 (PsychoPy Standalone 或 conda 環境 python 3.10)。")
P("分析端一律用 py (Windows 的 Python 啟動器) 而不是 python：電腦上若裝了多個 Python (例如 MSYS2、Anaconda)，"
  "python 可能指到沒有安裝 MNE 的那一個，出現 ModuleNotFoundError。安裝套件也用 py -m pip，確保裝到同一個 Python。"
  "實驗電腦上的指令則用 PsychoPy 環境自己的 python。")

H("6.1 現在 (上機前)", 2)
CMD("第一次建立分析環境。", "py -m pip install -r requirements-analysis.txt",
    "安裝 numpy / scipy / pandas / matplotlib / MNE / scikit-learn / PyTorch / PyYAML / tabulate。")
CMD("環境裝好後一次。", "py scripts/00_download_weights.py",
    "從 Hugging Face (weighting666/EEGMamba) 下載官方預訓練權重到 models/pretrained_EEGMamba.pth；失敗時改用瀏覽器下載放到同一路徑。")
CMD("下載權重後、每次換電腦。", "py scripts/00_check_env.py",
    "列出套件版本與 GPU；以 strict 模式載入權重 (每個參數名稱都必須對上) 並做一次前向運算，確認輸出形狀 (1, 32, 4, 200)。")
CMD("修改實驗設定後、去器材教學前。", "py experiment/run_experiment.py --sub 99 --simulate --speed 30",
    "不需 PsychoPy：用終端機模擬整場實驗、時間加速 30 倍、問卷隨機作答。檢查 data/raw/sub-99/ 的 events.csv、ratings.csv、"
    "schedule.json 是否完整 (30 個 block_start、300 個 tap_press)。")
CMD("所有分析程式的總驗收 (改過程式後也要重跑)。", "py scripts/99_smoke_test.py",
    "依序：實驗彩排 3 個 block → 產生有效應 (sub-90) 與無效應 (sub-91) 的模擬受試者 → 跑完 02–07 → 自動判定 5 項 PASS/FAIL。"
    "約 10–15 分鐘 (ICA 最久)。")
CMD("想單獨看模擬資料或測試參數。", ["py scripts/01_make_synthetic.py --sub 90 --effect 1.0",
                                 "py scripts/run_pipeline.py --sub 90 --fast"],
    "--effect 0 產生無效應資料；--fast 減少置換次數 (僅供檢查，報告數字要用完整次數)。")

H("6.2 EEG 器材教學時段 (在實驗電腦)", 2)
CMD("CURRY 開始錄製後。", "python experiment/test_trigger.py --backend parallel --address 0x3FF8",
    "以 1 秒間隔送出 1, 2, 4, 11, 12, 13, 30, 40, 50, 60, 61, 100, 101, 64；對照 CURRY marker 是否全部出現且數值正確 "
    "(64 是助教範例碼)。若用 Arduino：--backend serial --port COM3。")
CMD("trigger 確認後，把設定改成正式後端。", "notepad config/experiment.yaml   (trigger: backend: parallel)",
    "之後 run_experiment.py 不加 --trigger 也會用平行埠。")
CMD("用組員當受試者做一次短試錄 (例如只跑 1 輪)。",
    "python experiment/run_experiment.py --sub 1 --trigger parallel",
    "跑 1–2 個 block 後按 Esc 中止，立即在分析電腦跑 01_inspect_raw 確認對齊；沒問題再正式開始 (可刪掉試錄 CSV 重來)。")

H("6.3 正式收資料", 2)
CMD("CURRY 已開始錄製、受試者就位。", "python experiment/run_experiment.py --sub 1",
    "顯示每個 block 的佈置說明 → 實驗者按 space → 倒數 → 60 s 戳點 (高音 = 按壓、低音 = 放開，畫面顯示 induction/analysis) → "
    "問卷 (實驗者按 1–7) → 甩手 30 s → 靜止 30 s。每個事件即時送 trigger 並寫入 CSV。")
CMD("中途當機或按了 Esc。", "python experiment/run_experiment.py --sub 1 --trigger parallel --start-block 7",
    "從第 7 個 block 繼續 (被中斷的 block 要整個重做，所以填中斷的那個 block 編號)；CSV 以附加模式寫入，條件順序與原本相同。"
    "CURRY 不要停止錄製，讓整場只有一個 EEG 檔。分析時會依每次啟動自動分段對齊 (每次啟動時鐘都從 0 開始)，"
    "被重做的 block 只保留最後一次。")

H("6.4 每位受試者錄完當天", 2)
CMD("把 CURRY 檔 (或匯出的 EDF/BDF) 複製到 data/raw/sub-01/ 後。", "py scripts/01_inspect_raw.py --sub 1",
    "印出取樣率、時長、通道名稱、缺少的 config 通道、EEG 中各 trigger 代碼的次數，並與 CSV 對齊 "
    "(線性擬合 offset 與時鐘漂移，列出最大殘差)。另存 raw 波形與 PSD 的 QC 圖到 results/sub-01/。")
CMD("通道名稱不符時。", "notepad config/analysis.yaml   (修改 channels / eog_channels)",
    "清單順序就是 EEGMamba 的輸入順序；所有受試者共用，定案後不要再改。")

H("6.5 資料分析", 2)
CMD("檢查通過後。", "py scripts/02_preprocess.py --sub 1",
    "對齊事件並寫出 events_aligned.csv、blocks.csv；notch → 0.3–75 Hz → 200 Hz → 壞通道偵測 → ICA (自動找眨眼成分) → 內插 → 平均參考；"
    "存 prep_raw.fif、ICA 成分圖、前處理後 PSD、preprocess_report.json。")
CMD("看完 ICA 成分圖後若要手動指定。", "py scripts/02_preprocess.py --sub 1 --ica-exclude 0 3 --bads T7",
    "排除第 0、3 個成分並把 T7 當壞通道內插；決定記入報告。")
CMD("前處理完成後。", "py scripts/03_epoch.py --sub 1",
    "每個 block 取戳點開始後 20–60 s 切 10 段 4 s、靜止期切 rest 段，輸出 segments.npz (N×32×800 µV) 與 segments.csv；"
    "印出每類片段數與 bad 數 (press-locked epochs 預設關閉)。")
CMD("切段完成後。", "py scripts/04_stats.py --sub 1",
    "統計分析：各條件頻帶功率地形圖與 F 圖 (黑點 = FWER 校正後顯著)、F 檢定 CSV、對側 C3/C4 mu/beta 的 tap vs rest、"
    "各條件 PSD、問卷長條圖與 Friedman 檢定；左右手各一組圖。")
CMD("統計完成後。", "py scripts/05_decoding.py --sub 1",
    "解碼分析：每個電極單獨分類的準確率地形圖、各頻帶與各腦區的準確率、20–60 s 內各時間位置的準確率；左右手各一組。")
CMD("解碼完成後。", "py scripts/06_classify.py --sub 1",
    "抽取 EEGMamba 凍結特徵 (首次會快取)，與 BP 基準一起以 LORO 巢狀 CV 分類三個任務 (viewed、tap_vs_rest、雙手時加 hand)；"
    "對最佳 BP 與最佳 EEGMamba 模型做 block 置換檢定；輸出 classify.json、classify_table.csv、長條圖與混淆矩陣。"
    "加 --finetune (或在 analysis.yaml 開啟 finetune.enabled)，會額外在每個訓練折微調最後兩層 (BatchNorm head、類別加權 loss)。特徵快取會記錄權重檔指紋，換權重後自動重算。")
CMD("所有受試者都做完。", "py scripts/07_summary.py --sub 1 2",
    "彙整成 results/summary_classification.csv / .md 與 summary_stats.csv，直接用於報告表格。")
CMD("一次跑完 02–07 (或改參數後從某步重跑)。", ["py scripts/run_pipeline.py --sub 1 2",
                                          "py scripts/run_pipeline.py --sub 1 2 --from 4"],
    "依序呼叫各步驟，任何一步失敗就停止。--from 4 表示沿用已有的前處理與切段，只重跑統計之後。")

# =====================================================================
H("7. 結果判讀順序")
N(["先看正向對照 (tap vs rest)：C3 mu/beta 應在戳點時下降、分類應明顯高於 50%。不成立 → 先回頭查資料品質與對齊。",
   "再看主問題 (viewed)：與 33.3% 機率值與置換 p 比較；同時比較 EEGMamba 與 BP。",
   "分區解碼：若只有枕葉能分、中央頂葉不能 → 較可能是視覺差異而非擁有感。",
   "問卷：Own > Other > Print 的擁有感是否成立 (操弄檢查)；與 EEG 結果互相對照。",
   "兩位受試者分開報告 (個案系列)，不做母群體推論。"])

H("8. 產出與報告章節對應")
T(["報告章節", "使用的產出"], [
    ["Methods：實驗設計", "5.2 節時間軸、條件照片、schedule.json"],
    ["Methods：分析流程圖", "2.2 節資料流 (重畫成流程圖)"],
    ["Methods：Foundation model", "EEGMamba (Wang et al., Neural Networks 2025)、官方權重、凍結特徵 Method A/B、選用微調"],
    ["Results：資料品質", "qc_psd_raw/prep、ica_components、segment_counts.csv、preprocess_report.json"],
    ["Results：統計", "topomaps_R/L.png、stats_F_R/L.csv、psd_conditions_R/L.png、ratings.png"],
    ["Results：解碼", "decoding_channels_R/L.png、decoding_time_R/L.png"],
    ["Results：分類", "classify_viewed_R/L.png、classify_tap_vs_rest_R/L.png、classify_hand.png、summary_classification.md"],
    ["Discussion", "第 7 節判讀順序、5.7 節風險 (視覺混淆、N=2、領域落差)"],
], [5.0, 11.6])

H("參考資料")
for ref in ["Wang J, et al. EEGMamba: An EEG foundation model with Mamba. Neural Networks 192 (2025) 107816.",
            "EEGMamba official code: github.com/wjq-learning/EEGMamba；weights: huggingface.co/weighting666/EEGMamba",
            "Botvinick M, Cohen J. Rubber hands 'feel' touch that eyes see. Nature 391 (1998) 756.",
            "Sciortino P, Kayser C. The rubber hand illusion is accompanied by a distributed reduction of alpha and beta power in the EEG. PLoS ONE (2022).",
            "Gramfort A, et al. MEG and EEG data analysis with MNE-Python. Front. Neurosci. 7 (2013) 267.",
            "Peirce J, et al. PsychoPy2: Experiments in behavior made easy. Behav. Res. Methods 51 (2019) 195–203."]:
    B([ref])

# footer page numbers
for s in doc.sections:
    p = s.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag)  # noqa: E702
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt  # noqa: E702
        r._r.append(e)

doc.save(OUT)
print("saved", OUT)
