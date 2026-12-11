# -*- coding: utf-8 -*-
"""RHI-like visuo-tactile EEG experiment (Group 3) -- experimenter-paced PsychoPy script.

One block = setup (untimed) -> 60-s synchronous tapping (3 s press / 3 s release, beep cues)
            -> ownership questionnaire -> 30-s shake hand -> 30-s rest still.
Blocks: hands (blocked) x rounds x viewed-hand conditions (order permuted per round).
Every event is sent as a trigger AND written immediately to a CSV log (crash-safe).

usage
  dry run, no PsychoPy, 30x faster:  python experiment/run_experiment.py --sub 1 --simulate --speed 30
  real experiment:                   python experiment/run_experiment.py --sub 1
  real, override trigger backend:    python experiment/run_experiment.py --sub 1 --trigger parallel
  resume after a crash at block 7:   python experiment/run_experiment.py --sub 1 --start-block 7
"""
import argparse
import csv
import datetime as dt
import json
import sys
import traceback
from pathlib import Path

# PsychoPy reads its own UTF-8 data files (e.g. translation JSON) with the default encoding; on a
# Traditional-Chinese Windows that is cp950, which crashes (UnicodeDecodeError) when the sound is created.
# Re-launch this script in Python UTF-8 mode so every open() defaults to UTF-8.
if sys.platform == "win32" and not sys.flags.utf8_mode and __name__ == "__main__":
    import subprocess
    sys.exit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from rhi_eeg import event_codes as EC          # noqa: E402
from rhi_eeg.config import load_experiment, sub_id  # noqa: E402
from rhi_eeg.schedule import make_schedule     # noqa: E402
from triggers import DummyTrigger, make_trigger  # noqa: E402

SETUP_TEXT = {
    "Own": "觀看【自己的手】：移開隔板，讓受試者直接看著自己被戳的手。",
    "Other": "觀看【別人的手】：用隔板遮住受試者的手，把協助者的手放在相同位置與姿勢。",
    "Print": "觀看【照片手】：用隔板遮住受試者的手，把彩色手部照片 (面紙盒) 放在相同位置。",
}
HAND_TEXT = {"R": "右手", "L": "左手"}
EVENT_FIELDS = ["subject", "block", "round", "hand", "viewed", "event", "code", "t", "wall_time"]
RATING_FIELDS = ["subject", "block", "round", "hand", "viewed", "item", "rating", "t"]


class Logger:
    """Append-mode CSV writers; each row is flushed at once so a crash loses nothing."""

    def __init__(self, out_dir, sid):
        out_dir.mkdir(parents=True, exist_ok=True)
        self.files = {}
        self.w = {}
        for name, fields in (("events", EVENT_FIELDS), ("ratings", RATING_FIELDS)):
            p = out_dir / f"{sid}_task-rhi_{name}.csv"
            new = not p.exists()
            f = open(p, "a", newline="", encoding="utf-8-sig")
            w = csv.DictWriter(f, fieldnames=fields)
            if new:
                w.writeheader()
            self.files[name], self.w[name] = f, w
        self.paths = {k: v.name for k, v in self.files.items()}

    def write(self, name, row):
        self.w[name].writerow(row)
        self.files[name].flush()

    def close(self):
        for f in self.files.values():
            f.close()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sub", required=True, help="participant number, e.g. 1")
    ap.add_argument("--config", default=None)
    ap.add_argument("--simulate", action="store_true", help="console UI, no PsychoPy, fast")
    ap.add_argument("--speed", type=float, default=30.0, help="speed-up factor in --simulate")
    ap.add_argument("--trigger", default=None, choices=["dummy", "parallel", "serial"])
    ap.add_argument("--start-block", type=int, default=1, help="resume from this block number")
    ap.add_argument("--out", default=None, help="output dir (default: config output_dir/sub-XX)")
    a = ap.parse_args(argv)

    cfg = load_experiment(a.config)
    sid = sub_id(a.sub)
    out_dir = Path(a.out) if a.out else ROOT / cfg["output_dir"] / sid
    sched = make_schedule(int(str(a.sub).replace("sub-", "")), cfg)
    (out_dir).mkdir(parents=True, exist_ok=True)
    json.dump({"subject": sid, "created": dt.datetime.now().isoformat(), "config": cfg, "schedule": sched},
              open(out_dir / f"{sid}_task-rhi_schedule.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    T = cfg["timing"]
    if a.simulate:
        from ui import ConsoleUI
        ui = ConsoleUI(speed=a.speed)
        trig = DummyTrigger(verbose=False)
    else:
        from ui import PsychoPyUI
        ui = PsychoPyUI(tuple(cfg["screen"]["size"]), cfg["screen"]["fullscreen"], cfg["metronome"]["beep_dur"])
        if cfg["metronome"]["beep"]:
            ui.prepare_beeps([cfg["metronome"]["beep_freq_press"], cfg["metronome"]["beep_freq_release"]])
        try:
            trig = make_trigger(cfg, a.trigger)
        except Exception:
            traceback.print_exc()
            print("\n!! Could not open the trigger port (see above). Check the address/driver, or test with "
                  "--trigger dummy.", file=sys.stderr)
            sys.stderr.flush()
            ui.close()
            return
    print(f"{sid}: {len(sched)} blocks, start at block {a.start_block}, trigger = {type(trig).__name__}, "
          f"log -> {out_dir}", flush=True)
    log = Logger(out_dir, sid)

    def event(name, code, blk=None):
        t = ui.now()
        if code is not None:
            trig.send(code)
        b = blk or {}
        log.write("events", {"subject": sid, "block": b.get("block", ""), "round": b.get("round", ""),
                             "hand": b.get("hand", ""), "viewed": b.get("viewed", ""), "event": name,
                             "code": "" if code is None else code, "t": f"{t:.4f}",
                             "wall_time": dt.datetime.now().isoformat(timespec="milliseconds")})
        return t

    beep = cfg["metronome"]["beep"]
    n_cycles = int(T["tapping"] // (T["press"] + T["release"]))
    blocks = [b for b in sched if b["block"] >= a.start_block]
    try:
        ui.wait_key(text=f"{sid}  共 {len(sched)} blocks，從 block {a.start_block} 開始\n"
                         f"Trigger: {type(trig).__name__}\n\n確認 CURRY 已開始錄製後，按 space 開始")
        event("exp_start", EC.EXP_START)
        last_round = None
        for blk in blocks:
            if (blk["hand"], blk["round"]) != last_round:
                event("round_start", EC.ROUND_BASE + blk["round"], blk)
                last_round = (blk["hand"], blk["round"])
            # ---- setup (untimed)
            ui.wait_key(text=f"Block {blk['block']}/{len(sched)}   第 {blk['round']} 輪   受刺激：{HAND_TEXT[blk['hand']]}\n\n"
                             f"{SETUP_TEXT[blk['viewed']]}\n\n請受試者注視眼前的手、保持不動。\n佈置完成後按 space")
            t = ui.now()
            for k in (3, 2, 1):
                ui.wait_until(t + 3 - k, lambda k=k: f"即將開始  {k}")
            # ---- tapping
            t_on = event("block_start", EC.block_code(blk["hand"], blk["viewed"]), blk) + 0.1

            def status(phase):
                el = ui.now() - t_on
                part = "induction (不分析)" if el < 20 else "analysis"
                return f"{phase}\n\n{el:5.1f} / {T['tapping']} s   [{part}]\n{blk['viewed']} - {HAND_TEXT[blk['hand']]}"

            for c in range(n_cycles):
                tp = t_on + c * (T["press"] + T["release"])
                ui.wait_until(tp, lambda: status("○ 放開 RELEASE"))
                if beep:
                    ui.beep(cfg["metronome"]["beep_freq_press"])
                event("tap_press", EC.TAP_PRESS if cfg["trigger"]["send_tap_triggers"] else None, blk)
                ui.wait_until(tp + T["press"], lambda: status("● 按壓 PRESS"))
                if beep:
                    ui.beep(cfg["metronome"]["beep_freq_release"])
                event("tap_release", EC.TAP_RELEASE if cfg["trigger"]["send_tap_triggers"] else None, blk)
            ui.wait_until(t_on + T["tapping"], lambda: status("○ 放開 RELEASE"))
            event("block_end", EC.BLOCK_END, blk)
            # ---- questionnaire
            event("question", EC.QUESTION, blk)
            q = cfg["questionnaire"]
            for item in q["items"]:
                v = ui.rating(item["text"], q["scale_min"], q["scale_max"])
                log.write("ratings", {"subject": sid, "block": blk["block"], "round": blk["round"], "hand": blk["hand"],
                                      "viewed": blk["viewed"], "item": item["id"], "rating": v, "t": f"{ui.now():.3f}"})
            # ---- shake + rest
            ts = event("shake", EC.SHAKE, blk)
            ui.wait_until(ts + T["shake"], lambda: f"請受試者甩手\n\n{ts + T['shake'] - ui.now():4.0f} s")
            tr = event("rest_start", EC.REST_START, blk)
            ui.wait_until(tr + T["rest"], lambda: f"請受試者手平放、靜止不動、放鬆\n\n{tr + T['rest'] - ui.now():4.0f} s")
            event("rest_end", EC.REST_END, blk)
        event("exp_end", EC.EXP_END)
        ui.wait_key(text="實驗結束！請停止 CURRY 錄製並存檔。\n按 space 關閉")
    except KeyboardInterrupt:
        event("aborted", None)
        print(f"Aborted. Resume with --start-block <block that was interrupted>. Log: {out_dir}")
    except Exception:
        # print BEFORE the UI closes: PsychoPy's core.quit() exits the interpreter and would hide the traceback
        print("\n!! The experiment stopped because of an error:\n", file=sys.stderr)
        traceback.print_exc()
        sys.stderr.flush()
        try:
            event("error", None)
        except Exception:
            pass
    finally:
        log.close()
        trig.close()
        print("events log:", log.paths["events"])
        ui.close()


if __name__ == "__main__":
    main()
