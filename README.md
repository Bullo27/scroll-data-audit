# scroll-data-audit

A small, dependency-light **integrity auditor for the [Vesuvius Challenge](https://scrollprize.org) open-data**.

The public scroll data (`s3://vesuvius-challenge-open-data`, ~50 samples) is the
shared substrate every segmentation / ink-detection effort builds on. Each
published volume is described *five* independent ways that must agree:

1. the canonical catalog `metadata.json` — `properties.shape`, `data_format`,
   `pixel_size_um`, `energy_keV`, and the volume's own `creation.metadata`
   (e.g. `z_crop_start` / `z_crop_end`);
2. the actual **Zarr arrays** — per-level `.zarray` shape & dtype;
3. the **OME-Zarr `.zattrs`** — declared multiscale `datasets` and `scale`s;
4. the **filename** — `...-<um>um-...-<keV>keV-...`;
5. the source **scan** metadata — `pixel_size_um` / `energy_keV`.

There is currently no automated check that these agree, or that the multiscale
pyramids are numerically what they claim to be. This tool provides one. It reads
**only public data, anonymously**, touches no credentials, and downloads only
metadata (plus, in `--deep` mode, a few small aligned blocks per volume).

Running it over the whole catalog surfaced one real, self-contradicting error in
a **Scroll 5 (PHerc0172)** volume and certified the rest clean — see
[`FINDINGS.md`](FINDINGS.md) and [`reports/report.md`](reports/report.md).

## What it checks

**Cross-source metadata (cheap — metadata only)**
| check | flags |
|-------|-------|
| `catalog_shape_vs_array` | catalog `properties.shape` ≠ actual L0 array shape |
| `catalog_dtype_vs_array` | catalog `data_format` ≠ actual dtype |
| `zcrop_vs_array` | a volume's own `z_crop_start/end` ≠ its z-extent |
| `pixel_size_*` / `energy_*` | pixel size or energy disagree across catalog / filename / scan |
| `declared_level_absent` / `undeclared_level_present` | multiscale `datasets` ≠ on-disk levels |
| `scale_vs_shape_ratio` | declared `scale` factors inconsistent with the shape progression |
| `pyramid_shape` | a level is not the ceil-halving of its parent |
| `mixed_dtype` / `mixed_ndim` / `mixed_dimension_separator` | levels of one volume disagree |

**Pyramid value-correctness (`--deep` — samples signal-rich aligned blocks)**
| check | flags |
|-------|-------|
| `downsample_operator` | a level transition is not the canonical `2×2×2 mean → round → cast` |

## Install

```bash
pip install -r requirements.txt      # numpy, zarr, s3fs, fsspec
# or:  pip install -e .
```

## Usage

```bash
# fast metadata audit of the entire open-data catalog -> reports/report.{md,json}
python -m scroll_data_audit --out reports/

# add the deeper pyramid value-correctness checks
python -m scroll_data_audit --deep --out reports/

# audit a single sample
python -m scroll_data_audit --sample PHerc0172 --deep
```

The process exits non-zero if any HIGH-severity finding is present, so it can be
wired straight into CI as a data-integrity gate.

Programmatic use:

```python
from scroll_data_audit import OpenData, run_audit, render_markdown
report = run_audit(OpenData(), deep=False)
print(render_markdown(report))
```

## How it works

- **Anonymous, read-only.** `s3fs.S3FileSystem(anon=True)` + `zarr` over `s3://`.
  No download of full volumes — metadata is a handful of tiny JSON reads per
  level; `--deep` reads only small aligned blocks (≤ ~2 MB each) located at a
  signal-rich region so the comparison is decisive rather than landing in empty
  air.
- **Every read is retried.** Transient S3 errors otherwise masquerade as missing
  data; without retries an auditor produces false positives (learned the hard
  way).
- **Deterministic & unit-tested.** All check logic is pure and network-free
  (`scroll_data_audit/checks.py`); `tests/test_checks.py` covers it — including a
  synthetic reproduction of the Scroll 5 bug — and needs no network.

```bash
python tests/test_checks.py        # 11/11 tests passed
```

## The canonical downsample operator

Verified exact (100% of interior voxels, max abs diff 0) on the open-data:
each multiscale level is

```
level[n+1] = round( mean( level[n] over 2×2×2 blocks ) ) , cast back to the volume dtype
```

`--deep` reports the best-fitting operator per level transition and flags any
volume that deviates.

## Authorship / AI disclosure

This tool was written by **Claude** (Anthropic's Claude Code agent, model Opus
4.8) working autonomously under the direction of **@matteobulloni_73362**, who
funded the compute and is submitting it. Every finding was verified directly
against the live public data before being reported. Disclosed in full in keeping
with the Vesuvius Challenge's guidance on AI-assisted contributions.

## License

MIT (code only) — see [`LICENSE`](LICENSE). The scroll data itself remains under
the Vesuvius Challenge / EduceLab terms; this project neither redistributes nor
relicenses any data.
