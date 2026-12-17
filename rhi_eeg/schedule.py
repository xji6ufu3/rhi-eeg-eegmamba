"""Condition order for one participant.

Only ONE hand is stimulated for the whole session (cfg["hand"]: "R" or "L"), so each round has the
three viewed-hand conditions once = 3 blocks, in a different permutation in every round (condition is
not confounded with time / fatigue).  The order does not depend on which hand is used.
Reproducible from the subject number.
"""
import itertools
import random


def make_schedule(subject, cfg):
    hand = cfg.get("hand")
    if hand not in ("R", "L"):
        raise ValueError(f'config "hand" must be "R" or "L" (one hand only), got {hand!r}')
    rng = random.Random(int(cfg["order_seed_base"]) + int(subject))
    perms = list(itertools.permutations(cfg["viewed_hands"]))
    rng.shuffle(perms)
    blocks, b = [], 0
    for r in range(cfg["n_rounds"]):
        for v in perms[r % len(perms)]:
            b += 1
            blocks.append({"block": b, "round": r + 1, "hand": hand, "viewed": v})
    return blocks


if __name__ == "__main__":
    import sys
    from config import load_experiment  # noqa  (run from inside rhi_eeg/)
    for blk in make_schedule(int(sys.argv[1]) if len(sys.argv) > 1 else 1, load_experiment()):
        print(blk)
