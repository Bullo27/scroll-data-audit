"""v3: component-identity test. Same sheet under the row at both ends of the walk?"""
import json, sys
sys.path.insert(0, "/home/bullo/vesuvius-work/venv/lib/python3.13/site-packages")
import numpy as np
from scipy import ndimage
SC = "/tmp/claude-1000/-home-bullo-CC-math-bounty-hunting/60ba6658-1a54-4eac-9ab2-500a75e44765/scratchpad"
N0 = 30

def comp_at(lab, sl, n_lo=-3, n_hi=3):
    """Most frequent nonzero label within |n|<=3 over column slice sl."""
    win = lab[N0+n_lo:N0+n_hi+1, sl]
    vals = win[win > 0]
    return None if vals.size == 0 else int(np.bincount(vals).argmax())

out = {}
for row in (678, 680, 682):
    pr = np.load(f"{SC}/v1549_row{row}_pr.npy") > 0
    # close gaps along s only (bridge speckle up to ~9 px) — not across n
    closed = ndimage.binary_closing(pr, structure=np.ones((1, 9), bool))
    lab, n = ndimage.label(closed, structure=np.ones((3, 3), np.uint8))
    S = pr.shape[1]
    q = S // 4
    A = comp_at(lab, np.s_[0:80])          # band under the row at the left end
    B = comp_at(lab, np.s_[S-80:S])        # band under the row at the right end
    same = (A is not None and A == B)
    detail = {"components_total": int(n), "left_comp": A, "right_comp": B, "same": bool(same)}
    for name, c in (("left", A), ("right", B)):
        if c is None: continue
        ys, xs = np.where(lab == c)
        nc = ys - N0
        # where does this sheet sit at the far end of the walk?
        lastq = xs >= S - q; firstq = xs < q
        detail[f"{name}_comp_n_at_right"] = float(np.median(nc[lastq])) if lastq.any() else None
        detail[f"{name}_comp_n_at_left"] = float(np.median(nc[firstq])) if firstq.any() else None
        detail[f"{name}_comp_s_extent"] = [int(xs.min()), int(xs.max())]
    out[row] = detail
    print(f"row {row}: comps={n} left={A} right={B} SAME={same}")
    for k, v in detail.items():
        if k.startswith(("left_", "right_")):
            print(f"    {k} = {v}")
json.dump(out, open(f"{SC}/v1549_results3.json", "w"), indent=1)
