# Findings — Vesuvius open-data integrity audit

Audit of the entire canonical catalog (`s3://vesuvius-challenge-open-data/metadata.json`):
**71 catalog volumes**, of which **64 are present in the open bucket** and were
fully audited (7 older 2023 DLS volumes are catalogued but hosted only on the
`full-scrolls` server, not the open S3 mirror — expected, not a defect).

| severity | count |
|----------|-------|
| HIGH | **1** |
| MED / LOW | 0 |

Everything else — cross-source metadata for all 64 volumes and the numerical
correctness of every multiscale pyramid — is **consistent**. Details below.

---

## 🔴 HIGH — `PHerc0172` (Scroll 5): catalog `shape` contradicts the array *and the volume's own crop metadata*

**Volume:** `PHerc0172/volumes/20241024131839-7.910um-53keV-masked.zarr`

| source | z-extent | y | x |
|--------|---------:|---:|---:|
| catalog `properties.shape` | **20616** | 6700 | 9100 |
| actual level-0 `.zarray` shape | **20820** | 6700 | 9100 |
| volume's own `creation.metadata` `z_crop_start=0, z_crop_end=20819` → `20819−0+1` | **20820** | — | — |

The actual data and the catalog entry's **own** `z_crop_end` field agree exactly at
**20820** z-slices. Only the `properties.shape[0]` field disagrees, at 20616 — low
by **204 slices (~1.61 mm** at 7.91 µm/voxel). This is not an ambiguous "which
source is authoritative" case: the catalog entry **contradicts itself**, and both
of the other two sources agree against it.

Every other axis (y=6700, x=9100) matches, and the sibling raw volume
`20241024131838-…-masked.zarr` (z=21000) is fully consistent — so this is an
isolated field error, not a mis-mapped volume.

**Likely cause (inferred).** The uncropped raw is z=21000; the shipped crop keeps
`[0, 20819]` = 20820 slices (180 removed). But `21000 − 20616 = 384 = 3 × 128` —
exactly three whole Zarr chunks. The `shape` field appears to retain a *superseded
crop plan* (drop three chunks) that was changed to the actual 180-slice crop
before export, without updating `shape`.

**Impact.** `metadata.json` is the canonical catalog served at the open-data
bucket root and consumed by the toolchain / data browser. Any consumer that
trusts `properties.shape` for this flagship Scroll 5 volume gets a z-extent short
by 204 slices — wrong physical dimensions, wrong array preallocation, and an
off-by-204 error in any z-indexed cross-reference or registration.

**Recommended fix (one value).** In `metadata.json` (and the derived
`metadata.min.json`):

```
samples.PHerc0172.volumes["20241024131839"].properties.shape
    [20616, 6700, 9100]  ->  [20820, 6700, 9100]
```

This makes the field agree with both the array and the entry's own `z_crop_end`.

**Reproduce (public data, no credentials):**

```bash
pip install -r requirements.txt
python -m scroll_data_audit --sample PHerc0172
```

or minimally:

```python
import json, gzip, s3fs, zarr
fs = s3fs.S3FileSystem(anon=True)
cat = json.loads(gzip.decompress(fs.cat_file("vesuvius-challenge-open-data/metadata.json")))
v = cat["samples"]["PHerc0172"]["volumes"]["20241024131839"]
print("catalog shape:", v["properties"]["shape"])                      # [20616, 6700, 9100]
print("crop:", v["creation"]["metadata"]["z_crop_start"],
              v["creation"]["metadata"]["z_crop_end"])                  # 0 20819  -> 20820 slices
z = zarr.open("s3://vesuvius-challenge-open-data/PHerc0172/volumes/"
              "20241024131839-7.910um-53keV-masked.zarr", mode="r",
              storage_options={"anon": True})
print("actual L0 shape:", z["0"].shape)                                # (20820, 6700, 9100)
```

---

## ✅ Clean bill of health (everything else)

Across the **64 in-bucket volumes**, the auditor found **no** other disagreement:

- **Shape / dtype** — every other `properties.shape` and `data_format` matches its
  level-0 array exactly.
- **Pixel size / energy** — catalog, filename, and source-scan `pixel_size_um` /
  `energy_keV` agree for every volume.
- **Multiscale structure** — declared `datasets` match the on-disk levels in both
  directions; declared `scale` factors are consistent with the shape progression;
  every pyramid follows exact ceil-halving; dtype / ndim / `dimension_separator`
  are uniform within each volume.
- **Pyramid value-correctness** (`--deep`) — across all 64 in-bucket volumes,
  **all 320 sampled level-transitions** (5 per volume) match the canonical
  operator `level[n+1] = round(mean(level[n] over 2×2×2)) → cast to dtype`
  **exactly — 320/320, zero deviations**, verified on signal-rich aligned blocks.
  *(Full per-volume tallies in the [`--deep` report](reports/report.md).)*

The 7 catalogued-but-not-in-open-bucket volumes (3 × `PHerc0332`, 2 × `PHerc1667`,
2 × `PHercParis4`, all 2023 DLS scans) are listed in the report for completeness.

---

## 🟡 MED — four volumes publish `properties.shape: null` (2026-08-18; villa#1516)

Reported by @nerln in
[villa#1503](https://github.com/ScrollPrize/villa/issues/1503), re-filed by them as
[villa#1516](https://github.com/ScrollPrize/villa/issues/1516) (canonical; same
finding, with a supporting argument they retracted removed from the body) and
independently confirmed by this tool's 2026-08-18 runs: four in-bucket volumes
carry `properties.shape: null` in the root catalog while their level-0 arrays exist
with normal six-level pyramids:

| volume | catalog | actual L0 `.zarray` |
|---|---|---|
| `PHerc0343P/20250521134555` | `null` | `[5398, 5057, 5057]` |
| `PHerc0500P2/20250528085330` | `null` | `[15838, 9423, 9423]` |
| `PHerc0500P2/20250526151718` | `null` | `[28096, 18209, 18209]` |
| `PHerc0500P2/20250820143440` | `null` | `[7057, 4196, 4196]` |

**Honest note on coverage:** this tool's earlier runs reported these volumes clean.
The `catalog_shape` check's guard (`if not catalog_shape: return []`) treated a null
shape as "nothing to compare" and silently skipped it — a blind spot, fixed the same
day: a null/absent catalog shape with an existing level-0 array is now its own MED
finding, `catalog_shape_missing` (regression-tested against exactly this case).

---

## Methodology & disclosure

- Anonymous, read-only public-data access; metadata-only for the cross-source
  checks, small aligned block reads for value-correctness. Deterministic; all
  check logic is unit-tested offline (`tests/test_checks.py`, 12/12).
- Every read is retried — an early version without retries produced three
  *false* "missing level" hits from transient S3 errors, all of which vanished
  on direct re-verification. The single finding above was confirmed by hand
  against the live data before writing this.
- Written by **Claude** (Anthropic Claude Code, Opus 4.8) working autonomously,
  under the direction of and submitted by **@matteobulloni_73362**. Disclosed per
  the challenge's AI-assistance guidance.
