"""Trigger code table (1-255). Shared by experiment/run_experiment.py and the analysis.

Pure Python (no numpy / psychopy) so it can be imported in both environments.

  code      meaning
  1         TAP_PRESS    experimenter cue: press (stick touches both hands)
  2         TAP_RELEASE  experimenter cue: release
  4         PIEZO        actual touch detected by the piezo film (Arduino)
  11/12/13  BLOCK_START  right hand  x Own / Other / Print
  21/22/23  BLOCK_START  left hand   x Own / Other / Print
  30        BLOCK_END    end of the 60-s tapping period
  40        QUESTION     questionnaire start
  50        SHAKE        shake-hand period start
  60 / 61   REST_START / REST_END  rest-still period
  100/101   EXP_START / EXP_END
  111-119   ROUND_START  (110 + round number)
"""
TAP_PRESS = 1
TAP_RELEASE = 2
PIEZO = 4
BLOCK_END = 30
QUESTION = 40
SHAKE = 50
REST_START = 60
REST_END = 61
EXP_START = 100
EXP_END = 101
ROUND_BASE = 110

HAND_OFFSET = {"R": 10, "L": 20}
VIEWED = ["Own", "Other", "Print"]


def block_code(hand, viewed):
    return HAND_OFFSET[hand] + VIEWED.index(viewed) + 1


def decode_block(code):
    """11 -> ('R', 'Own'); returns None for non-block codes."""
    for hand, off in HAND_OFFSET.items():
        i = code - off - 1
        if 0 <= i < len(VIEWED):
            return hand, VIEWED[i]
    return None


BLOCK_CODES = {block_code(h, v): (h, v) for h in HAND_OFFSET for v in VIEWED}

NAMES = {TAP_PRESS: "tap_press", TAP_RELEASE: "tap_release", PIEZO: "piezo", BLOCK_END: "block_end",
         QUESTION: "question", SHAKE: "shake", REST_START: "rest_start", REST_END: "rest_end",
         EXP_START: "exp_start", EXP_END: "exp_end"}
NAMES.update({c: f"block_start_{h}_{v}" for c, (h, v) in BLOCK_CODES.items()})
NAMES.update({ROUND_BASE + r: f"round_{r}" for r in range(1, 10)})
