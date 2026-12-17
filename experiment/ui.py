"""Display / keyboard / sound for the experimenter screen.

PsychoPyUI  the real experiment (window on the experimenter's monitor; the participant
            looks at the viewed hand, not at the screen).
ConsoleUI   no PsychoPy needed: prints to the terminal and runs `speed` times faster.
            Used for dry runs (`--simulate`) to check the schedule, timing and CSV log.

Both expose: now(), show(text), wait_until(t, text_fn), wait_key(keys), beep(freq),
rating(question, lo, hi) -> int, or None if skipped (S key), close().  Escape aborts (raises KeyboardInterrupt).
"""
import time


class ConsoleUI:
    def __init__(self, speed=20.0, auto_rating=None):
        self.speed = float(speed)
        self.t0 = time.perf_counter()
        self.auto_rating = auto_rating

    def now(self):                       # experiment time in *nominal* seconds
        return (time.perf_counter() - self.t0) * self.speed

    def show(self, text):
        print("  | " + text.replace("\n", "\n  | "))

    def wait_until(self, t, text_fn=None):
        while self.now() < t:
            time.sleep(0.001)

    def wait_key(self, keys=("space",), text=None):
        if text:
            self.show(text)
        return keys[0]

    def beep(self, freq, dur=0.05):
        pass

    def prepare_beeps(self, freqs):
        return True

    def rating(self, question, lo, hi):
        import random
        v = self.auto_rating if self.auto_rating is not None else random.randint(lo, hi)
        print(f"  ? {question} -> {v}")
        return v

    def close(self):
        pass


class PsychoPyUI:
    def __init__(self, size=(1280, 800), fullscreen=False, beep_dur=0.05):
        from psychopy import core, event, logging, visual, sound
        logging.console.setLevel(logging.ERROR)   # hide harmless font / monitor-spec warnings
        self.core, self.event, self.visual, self.sound = core, event, visual, sound
        self.win = visual.Window(size=size, fullscr=fullscreen, color="black", units="norm")
        self.text = visual.TextStim(self.win, text="", height=0.07, wrapWidth=1.8, color="white",
                                    font="Microsoft JhengHei")
        self.clock = core.Clock()
        self.beeps = {}
        self.beep_dur = beep_dur

    def now(self):
        return self.clock.getTime()

    def _check_escape(self):
        if self.event.getKeys(keyList=["escape"]):
            raise KeyboardInterrupt("escape pressed")

    def show(self, text):
        self.text.text = text
        self.text.draw()
        self.win.flip()

    def wait_until(self, t, text_fn=None):
        last = None
        while self.now() < t:
            self._check_escape()
            if text_fn is not None:
                s = text_fn()
                if s != last:                     # redraw only when the countdown text changes
                    self.show(s)
                    last = s
            self.core.wait(0.001, hogCPUperiod=0.001)

    def wait_key(self, keys=("space",), text=None):
        if text:
            self.show(text)
        self.event.clearEvents()
        k = self.event.waitKeys(keyList=list(keys) + ["escape"])[0]
        if k == "escape":
            raise KeyboardInterrupt("escape pressed")
        return k

    def prepare_beeps(self, freqs):
        """Create the beep sounds up front, so an audio problem shows before the first block.
        If audio fails, warn and continue silently (the screen still shows PRESS / RELEASE)."""
        for f in freqs:
            try:
                self.beeps[f] = self.sound.Sound(value=f, secs=self.beep_dur)
            except Exception as e:                       # noqa: BLE001
                self.sound_ok = False
                print(f"!! Sound unavailable ({type(e).__name__}: {e}).\n"
                      "   Continuing WITHOUT beeps: follow the PRESS / RELEASE text on screen.", flush=True)
                return False
        return True

    def beep(self, freq, dur=None):
        if not getattr(self, "sound_ok", True):
            return
        s = self.beeps.get(freq)
        if s is None:
            try:
                s = self.beeps[freq] = self.sound.Sound(value=freq, secs=dur or self.beep_dur)
            except Exception as e:                       # noqa: BLE001
                self.sound_ok = False
                print(f"!! Sound failed ({type(e).__name__}); continuing without beeps.", flush=True)
                return
        s.play()

    def rating(self, question, lo, hi):
        keys = [str(i) for i in range(lo, hi + 1)] + [f"num_{i}" for i in range(lo, hi + 1)] + ["s"]
        k = self.wait_key(keys, text=f"{question}\n\n請受試者口頭回答 {lo} (完全不同意) ~ {hi} (完全同意)\n"
                                     f"實驗者按數字鍵輸入，或按 S 跳過本次問卷")
        if k == "s":
            return None
        return int(k.replace("num_", ""))

    def close(self):
        self.win.close()
        self.core.quit()
