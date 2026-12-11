"""Condition order for one participant.

Hands are run in blocks (Phase 1: one hand for all rounds; Phase 2: the other hand).
Within each hand, every round presents all viewed-hand conditions once, in a different
permutation per round (as many distinct permutations as possible -> counterbalanced order,
so condition is not confounded with time / fatigue). Reproducible from the subject number.
"""
import itertools
import random


def make_schedule(subject, cfg):
    rng = random.Random(int(cfg["order_seed_base"]) + int(subject))
    views = list(cfg["viewed_hands"])
    perms = list(itertools.permutations(views))
    blocks, b = [], 0
    for hand in cfg["hands"]:
        rng.shuffle(perms)
        for r in range(cfg["n_rounds"]):
            order = perms[r % len(perms)]
            for v in order:
                b += 1
                blocks.append({"block": b, "round": r + 1, "hand": hand, "viewed": v})
    return blocks


if __name__ == "__main__":
    import sys
    from config import load_experiment  # noqa  (run from inside rhi_eeg/)
    for blk in make_schedule(int(sys.argv[1]) if len(sys.argv) > 1 else 1, load_experiment()):
        print(blk)
