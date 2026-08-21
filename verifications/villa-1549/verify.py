#!/usr/bin/env python3
"""Independent verification of villa#1549: does row 680 of 20260701183124-w010-027
(PHercParis4) leave its sheet in cols ~912-975 while rows 678/682 stay on theirs?

Own implementation from the issue's recipe: walk each row's polyline (1-vx steps),
sample masked CT + recto prediction at level 2 along the in-plane normal
n in [-30, +30], then track the predicted band nearest n=0 along the walk.
All data streamed anonymously; nothing from sheet-topo-bench is used.
"""
import io, json, sys, time, urllib.request
sys.path.insert(0, "/home/bullo/vesuvius-work/venv/lib/python3.13/site-packages")
import numpy as np
import tifffile

S3 = "https://vesuvius-challenge-open-data.s3.amazonaws.com"
SEG = "PHercParis4/segments/20260701183124-w010-027/mesh/intermediate/tifxyz_original"
CT_URL = "s3://vesuvius-challenge-open-data/PHercParis4/volumes/20260411134726-2.400um-0.2m-78keV-masked.zarr"
PRED_URL = ("s3://vesuvius-challenge-open-data/PHercParis4/representations/predictions/surfaces/"
            "20260411134726-surface-20260413141734-surface-recto-2um-ps256-L0-th0.45.zarr")

def get(key, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(f"{S3}/{key}", timeout=180) as r:
                return r.read()
        except OSError as e:
            print(f"  retry {i+1} {key.rsplit('/',1)[-1]}: {e}", flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError(key)

# --- 1. trace grid ---
x, y, z = (tifffile.imread(io.BytesIO(get(f"{SEG}/{ax}.tif"))).astype(np.float64)
           for ax in ("x", "y", "z"))
print(f"tifxyz grid: {x.shape}", flush=True)
ROWS, COLS = (678, 680, 682), (912, 975)          # cols inclusive window of the walk
box = {}
sub = np.s_[678:683, 936:952]                      # their flagged cells (inclusive)
for name, arr in (("x", x), ("y", y), ("z", z)):
    v = arr[sub]; v = v[v != -1]
    box[name] = (v.min(), v.max())
print("claimed voxel box  x 4784-4896, y 4578-4937, z 16357-16501")
print(f"measured box cells x {box['x'][0]:.0f}-{box['x'][1]:.0f}, "
      f"y {box['y'][0]:.0f}-{box['y'][1]:.0f}, z {box['z'][0]:.0f}-{box['z'][1]:.0f}",
      flush=True)

# --- 2. stream the needed CT/prediction region (level 2) once ---
import zarr
ct = zarr.open(CT_URL, mode="r", storage_options={"anon": True})["2"]
pred = zarr.open(PRED_URL, mode="r", storage_options={"anon": True})["2"]
print(f"CT level2 {ct.shape} {ct.dtype}; pred level2 {pred.shape} {pred.dtype}", flush=True)

# bounding region over the three walks with margin for +-30 normal sampling
pts_all = []
for r in ROWS:
    for c in range(COLS[0], COLS[1] + 1):
        if x[r, c] != -1:
            pts_all.append((z[r, c], y[r, c], x[r, c]))
pts_all = np.array(pts_all)
lo = np.maximum(pts_all.min(0) - 40, 0).astype(int)
hi = (pts_all.max(0) + 41).astype(int)
print(f"stream region z {lo[0]}:{hi[0]}  y {lo[1]}:{hi[1]}  x {lo[2]}:{hi[2]}", flush=True)
t0 = time.time()
CT = np.asarray(ct[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]])
PR = np.asarray(pred[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]])
print(f"streamed CT {CT.shape} + pred {PR.shape} in {time.time()-t0:.0f}s "
      f"({(CT.nbytes+PR.nbytes)/1e6:.0f} MB in RAM)", flush=True)

def sample(vol, p):   # p = (z,y,x) float, nearest voxel, region-local
    iz, iy, ix = int(round(p[0])) - lo[0], int(round(p[1])) - lo[1], int(round(p[2])) - lo[2]
    if 0 <= iz < vol.shape[0] and 0 <= iy < vol.shape[1] and 0 <= ix < vol.shape[2]:
        return float(vol[iz, iy, ix])
    return np.nan

def analyze(row):
    # polyline of valid cells in the window
    cs = [c for c in range(COLS[0], COLS[1] + 1) if x[row, c] != -1]
    P = np.array([(z[row, c], y[row, c], x[row, c]) for c in cs])
    # resample to ~1-vx arc steps (3D arc length)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    L = s[-1]
    si = np.arange(0, L, 1.0)
    Q = np.stack([np.interp(si, s, P[:, k]) for k in range(3)], axis=1)
    # tangent in xy-plane -> in-plane normal (perp in xy), z kept
    T = np.gradient(Q, axis=0)
    txy = T[:, [1, 2]]                       # (dy, dx)
    nrm = np.linalg.norm(txy, axis=1, keepdims=True); nrm[nrm == 0] = 1
    txy /= nrm
    nvec = np.stack([-txy[:, 1], txy[:, 0]], axis=1)   # perp: (dy,dx) -> (-dx, dy)... in (y,x) order: n=(-tx, ty)? keep consistent below
    # offsets: point + k * (0, n_y, n_x)
    Ks = np.arange(-30, 31)
    ctm = np.zeros((len(Ks), len(si))); prm = np.zeros((len(Ks), len(si)))
    for j, q in enumerate(Q):
        ny_, nx_ = nvec[j]
        for i, k in enumerate(Ks):
            p = (q[0], q[1] + k * ny_, q[2] + k * nx_)
            ctm[i, j] = sample(CT, p)
            prm[i, j] = sample(PR, p)
    return si, ctm, prm

def band_track(prm, si):
    """Track the predicted band nearest n=0 from the start; report drift + takeover."""
    n0 = 30                                   # index of n=0
    binm = prm > 0
    centers = np.full(len(si), np.nan)
    # initial band: run containing/nearest 0 in first column where any band exists
    j0 = next((j for j in range(len(si)) if binm[:, j].any()), None)
    if j0 is None:
        return centers, None, None
    def runs(col):
        out, st = [], None
        for i, v in enumerate(col):
            if v and st is None: st = i
            if (not v or i == len(col) - 1) and st is not None:
                en = i if not v else i + 1
                out.append((st, en)); st = None
        return out
    rs = runs(binm[:, j0])
    cur = min(rs, key=lambda r: abs((r[0] + r[1]) / 2 - n0))
    centers[j0] = (cur[0] + cur[1]) / 2 - n0
    for j in range(j0 + 1, len(si)):
        rs = runs(binm[:, j])
        if not rs:
            continue
        ov = [(min(cur[1], r[1]) - max(cur[0], r[0]), r) for r in rs]
        ovp = [t for t in ov if t[0] > 0]
        cur = max(ovp)[1] if ovp else min(rs, key=lambda r: abs((r[0]+r[1])/2 - n0 - centers[~np.isnan(centers)][-1]))
        centers[j] = (cur[0] + cur[1]) / 2 - n0
    # on-row presence + longest bare stretch (|n|<=2)
    near0 = binm[n0-2:n0+3, :].any(axis=0)
    bare, cnt = 0, 0
    for v in near0:
        cnt = 0 if v else cnt + 1
        bare = max(bare, cnt)
    return centers, near0, bare

results = {}
for row in ROWS:
    si, ctm, prm = analyze(row)
    centers, near0, bare = band_track(prm, si)
    val = centers[~np.isnan(centers)]
    res = {
        "walk_len": len(si),
        "onrow_frac": float(near0.mean()) if near0 is not None else None,
        "longest_bare_vx": bare,
        "band_center_start": float(np.nanmedian(centers[:20])),
        "band_center_min": float(np.nanmin(centers)),
        "band_center_end": float(np.nanmedian(centers[-20:])),
        "band_center_p05": float(np.nanpercentile(centers, 5)),
    }
    results[row] = res
    print(f"\nrow {row}: walk {res['walk_len']} vx | on-row pred presence "
          f"{100*res['onrow_frac']:.1f}% | longest bare stretch {res['longest_bare_vx']} vx")
    print(f"   tracked band center: start {res['band_center_start']:+.1f} "
          f"min {res['band_center_min']:+.1f} end {res['band_center_end']:+.1f} vx", flush=True)
    np.save(f"/tmp/claude-1000/-home-bullo-CC-math-bounty-hunting/60ba6658-1a54-4eac-9ab2-500a75e44765/scratchpad/v1549_row{row}_ct.npy", ctm)
    np.save(f"/tmp/claude-1000/-home-bullo-CC-math-bounty-hunting/60ba6658-1a54-4eac-9ab2-500a75e44765/scratchpad/v1549_row{row}_pr.npy", prm)

print("\nVERDICT hints: crossing predicts row 680 tracked band drifts to ~-10..-15 and"
      " a large bare stretch; rows 678/682 stay within ~+-3.", flush=True)
json.dump({str(k): v for k, v in results.items()},
          open("/tmp/claude-1000/-home-bullo-CC-math-bounty-hunting/60ba6658-1a54-4eac-9ab2-500a75e44765/scratchpad/v1549_results.json", "w"), indent=1)
