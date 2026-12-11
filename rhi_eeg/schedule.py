"""Condition order for one participant.

Each round contains every (stimulated hand x viewed hand) condition once -- with two hands that is
6 blocks per round.  Inside a round the blocks of one hand are run together (the set-up is moved to
the other side only once per round), and which hand goes first alternates from round to round and
between participants, so neither hand nor condition is confounded with time / fatigue.
Within each hand the three viewed-hand conditions follow a different permutation in every round.
Reproducible from the subject number.
"""
import itertools
import random


def make_schedule(subject, cfg):
    rng = random.Random(int(cfg["order_seed_base"]) + int(subject))
    views = list(cfg["viewed_hands"])
    hands = list(cfg["hands"])
    perms = {}
    for hand in hands:                       # independent counterbalanced orders per hand
        p = list(itertools.permutations(views))
        rng.shuffle(p)
        perms[hand] = p
    blocks, b = [], 0
    for r in range(cfg["n_rounds"]):
        order_h = hands if (int(subject) + r) % 2 == 0 else hands[::-1]
        for hand in order_h:
            for v in perms[hand][r % len(perms[hand])]:
                b += 1
                blocks.append({"block": b, "round": r + 1, "hand": hand, "viewed": v})
    return blocks


if __name__ == "__main__":
    import sys
    from config import load_experiment  # noqa  (run from inside rhi_eeg/)
    for blk in make_schedule(int(sys.argv[1]) if len(sys.argv) > 1 else 1, load_experiment()):
        print(blk)
