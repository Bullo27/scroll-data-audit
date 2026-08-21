"""v4: geometry at the break — n-trajectory of each row's left component,
what its final stretch does, and what occupies n~0 and n~-5..-20 afterwards."""
import sys
sys.path.insert(0, "/home/bullo/vesuvius-work/venv/lib/python3.13/site-packages")
import numpy as np
from scipy import ndimage
SC = "/tmp/claude-1000/-home-bullo-CC-math-bounty-hunting/60ba6658-1a54-4eac-9ab2-500a75e44765/scratchpad"
N0 = 30

def comp_at(lab, sl):
    win = lab[N0-3:N0+4, sl]
    vals = win[win > 0]
    return None if vals.size == 0 else int(np.bincount(vals).argmax())

def traj(lab, c, s0, s1):
    ys, xs = np.where(lab == c)
    m = (xs >= s0) & (xs < s1)
    return None if not m.any() else float(np.median(ys[m] - N0))

for row in (678, 680, 682):
    pr = np.load(f"{SC}/v1549_row{row}_pr.npy") > 0
    closed = ndimage.binary_closing(pr, structure=np.ones((1, 9), bool))
    lab, _ = ndimage.label(closed, structure=np.ones((3, 3), np.uint8))
    S = pr.shape[1]
    A = comp_at(lab, np.s_[0:80])
    ys, xs = np.where(lab == A)
    endA = xs.max()
    print(f"\nrow {row}: left comp {A} extent [{xs.min()},{endA}] of {S}")
    print("  n-trajectory of left comp (median per s-band):")
    for s0 in range(0, endA + 1, 200):
        s1 = min(s0 + 200, endA + 1)
        print(f"    s {s0:4d}-{s1:4d}: n = {traj(lab, A, s0, s1)}")
    tail = traj(lab, A, max(0, endA - 120), endA + 1)
    print(f"  last-120px n of left comp: {tail}")
    # what sits at the row (|n|<=3) right after the break, and does anything continue at -20..-5?
    after0, after_lo = None, []
    for s0 in range(endA + 1, min(endA + 401, S), 100):
        s1 = min(s0 + 100, S)
        c0 = comp_at(lab, np.s_[s0:s1])
        win = lab[N0-20:N0-5, s0:s1]
        lows = set(int(v) for v in np.unique(win) if v > 0)
        after0 = after0 or c0
        after_lo.append((s0, s1, c0, sorted(lows)))
    for s0, s1, c0, lows in after_lo:
        print(f"  after-break s {s0}-{s1}: comp at row = {c0}; comps at n[-20,-5] = {lows}")
    # do any of the low comps CONNECT to A under a wider closing?
    closed2 = ndimage.binary_closing(pr, structure=np.ones((1, 25), bool))
    lab2, _ = ndimage.label(closed2, structure=np.ones((3, 3), np.uint8))
    A2 = comp_at(lab2, np.s_[0:80])
    ys2, xs2 = np.where(lab2 == A2)
    print(f"  with 25px closing: left comp extent [{xs2.min()},{xs2.max()}], "
          f"n at last quarter = {traj(lab2, A2, S - S//4, S)}, "
          f"same as comp at right end: {A2 == comp_at(lab2, np.s_[S-80:S])}")
