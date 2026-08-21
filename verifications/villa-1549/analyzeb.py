"""v2 band analysis on saved (n x s) matrices: no-jump tracking + takeover check + PNGs."""
import json, sys
sys.path.insert(0, "/home/bullo/vesuvius-work/venv/lib/python3.13/site-packages")
import numpy as np
SC = "/tmp/claude-1000/-home-bullo-CC-math-bounty-hunting/60ba6658-1a54-4eac-9ab2-500a75e44765/scratchpad"
N0 = 30

def runs(col):
    out, st = [], None
    for i, v in enumerate(col):
        if v and st is None: st = i
        if (not v or i == len(col) - 1) and st is not None:
            en = i + 1 if (v and i == len(col) - 1) else i
            out.append((st, en)); st = None
    return out

def track(binm):
    """Chain the band that starts nearest n=0 by run-overlap only; gaps carry, never jump."""
    S = binm.shape[1]
    centers = np.full(S, np.nan)
    j0 = next(j for j in range(S) if binm[:, j].any())
    cur = min(runs(binm[:, j0]), key=lambda r: abs((r[0]+r[1])/2 - N0))
    centers[j0] = (cur[0]+cur[1])/2 - N0
    for j in range(j0+1, S):
        rs = runs(binm[:, j])
        ov = [(min(cur[1], r[1]) - max(cur[0], r[0]), r) for r in rs]
        ovp = [t for t in ov if t[0] > 0]
        if ovp:
            cur = max(ovp)[1]
            centers[j] = (cur[0]+cur[1])/2 - N0
        # else: gap — keep cur interval, centers stays NaN this column
    return centers

res = {}
for row in (678, 680, 682):
    pr = np.load(f"{SC}/v1549_row{row}_pr.npy")
    binm = pr > 0
    c = track(binm)
    ok = ~np.isnan(c)
    S = binm.shape[1]
    q = S // 4
    start_med = np.nanmedian(c[:q]); end_med = np.nanmedian(c[-q:])
    # takeover: columns where a run covers n=0 AND tracked band center < -8
    cover0 = binm[N0-1:N0+2, :].any(axis=0)
    dep = ok & (c < -8)
    takeover = cover0 & dep
    first_dep = int(np.argmax(dep)) if dep.any() else None
    n_take = int(takeover.sum())
    res[row] = dict(start=float(start_med), end=float(end_med),
                    tracked_frac=float(ok.mean()),
                    departed_cols=int(dep.sum()), first_departed_s=first_dep,
                    takeover_cols=n_take)
    print(f"row {row}: band start {start_med:+.1f} -> end {end_med:+.1f} vx | tracked {100*ok.mean():.0f}%"
          f" | cols with band<-8vx: {int(dep.sum())} | takeover cols (band<-8 AND new band on row): {n_take}")

# PNGs: CT grayscale with predicted band overlay (red) + row line
try:
    from PIL import Image
    for row in (678, 680, 682):
        ct = np.load(f"{SC}/v1549_row{row}_ct.npy"); pr = np.load(f"{SC}/v1549_row{row}_pr.npy")
        g = np.nan_to_num(ct); g = (255*(g - g.min())/max(1e-9, g.max()-g.min())).astype(np.uint8)
        rgb = np.stack([g, g, g], -1)
        rgb[pr > 0] = (rgb[pr > 0] * 0.4 + np.array([153, 30, 30]) * 0.6).astype(np.uint8)
        rgb[N0-0:N0+1, :] = [255, 0, 255]      # row line n=0
        im = Image.fromarray(rgb).resize((rgb.shape[1], rgb.shape[0]*6), Image.NEAREST)
        im.save(f"{SC}/v1549_row{row}.png")
    print("PNGs saved")
except ImportError:
    print("PIL missing, no PNGs")
json.dump(res, open(f"{SC}/v1549_results2.json", "w"), indent=1)
