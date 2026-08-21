"""v5: strict n=0 bare-run + dark-CT run per row, to compare with their 98/84 vx."""
import sys
sys.path.insert(0, "/home/bullo/vesuvius-work/venv/lib/python3.13/site-packages")
import numpy as np
SC = "/tmp/claude-1000/-home-bullo-CC-math-bounty-hunting/60ba6658-1a54-4eac-9ab2-500a75e44765/scratchpad"
N0 = 30

def longest_run(mask):
    best = cnt = 0; where = None
    for i, v in enumerate(mask):
        cnt = cnt + 1 if v else 0
        if cnt > best: best, where = cnt, i - cnt + 1
    return best, where

for row in (678, 680, 682):
    pr = np.load(f"{SC}/v1549_row{row}_pr.npy")
    ct = np.load(f"{SC}/v1549_row{row}_ct.npy")
    line_pr = pr[N0, :] > 0
    bare, at = longest_run(~line_pr)
    med = np.nanmedian(ct[N0, :])
    for frac in (0.5, 0.6, 0.7):
        dark, dat = longest_run(np.nan_to_num(ct[N0, :]) < frac * med)
        if frac == 0.6:
            print(f"row {row}: strict-n0 bare pred run = {bare} vx (starts s={at}) | "
                  f"dark-CT run (<{frac:.0%} of median {med:.0f}) = {dark} vx (s={dat})")
        else:
            print(f"          (dark thr {frac:.0%}: {longest_run(np.nan_to_num(ct[N0,:]) < frac*med)[0]} vx)")
    # also: fraction of walk with pred within |n|<=1 (their pointwise 93/81/77 candidates)
    for w in (0, 1, 2):
        f = (pr[N0-w:N0+w+1, :] > 0).any(axis=0).mean()
        print(f"          pred presence |n|<={w}: {100*f:.1f}%")
