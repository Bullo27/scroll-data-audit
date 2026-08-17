"""Pure integrity checks for the Vesuvius open-data.

Every function here is deterministic and network-free: it takes already-fetched
metadata / small arrays and returns a list of :class:`Finding`.  This keeps the
audit logic fully unit-testable without touching S3 (see ``tests/``).

The checks reconcile the *five independent descriptions* every published volume
carries, which must agree:

    1. the canonical catalog ``metadata.json`` (``properties.shape`` / ``data_format``
       / ``pixel_size_um`` / ``energy_keV`` and the volume's own ``creation.metadata``),
    2. the actual Zarr arrays (``.zarray`` shape / dtype per level),
    3. the OME-Zarr ``.zattrs`` multiscales metadata (declared datasets + scales),
    4. the filename (``...-<um>um-...-<keV>keV-...``),
    5. the source scan metadata (``pixel_size_um`` / ``energy_keV``).

Any disagreement is a real, reproducible defect.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

# --------------------------------------------------------------------------- #
# Finding model
# --------------------------------------------------------------------------- #

SEVERITIES = ("HIGH", "MED", "LOW", "INFO")


@dataclass
class Finding:
    """A single audit result."""

    severity: str
    check: str
    sample: str
    volume: str
    message: str
    evidence: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"bad severity {self.severity!r}")

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


# --------------------------------------------------------------------------- #
# Constants derived empirically from the published data
# --------------------------------------------------------------------------- #

#: canonical multiscale downsample operator, verified exact on the open-data
CANONICAL_DOWNSAMPLE = "2x2x2 block mean -> np.round (half-to-even) -> cast to dtype"

#: catalog ``data_format`` string -> acceptable numpy dtype strings
_DTYPE_ALIASES: Dict[str, Tuple[str, ...]] = {
    "uint8": ("|u1", "uint8"),
    "int8": ("|i1", "int8"),
    "uint16": ("<u2", ">u2", "|u2", "uint16"),
    "int16": ("<i2", ">i2", "int16"),
    "uint32": ("<u4", ">u4", "uint32"),
    "float16": ("<f2", ">f2", "float16"),
    "float32": ("<f4", ">f4", "float32"),
    "float64": ("<f8", ">f8", "float64"),
}

_FN_UM = re.compile(r"([0-9]+(?:\.[0-9]+)?)um")
_FN_KEV = re.compile(r"([0-9]+(?:\.[0-9]+)?)keV")


def parse_long_id(long_id: str) -> Dict[str, Optional[float]]:
    """Extract ``pixel_size_um`` and ``energy_keV`` encoded in a volume filename."""
    um = _FN_UM.search(long_id or "")
    kev = _FN_KEV.search(long_id or "")
    return {
        "um": float(um.group(1)) if um else None,
        "kev": float(kev.group(1)) if kev else None,
    }


def _close(a: Optional[float], b: Optional[float], tol: float) -> bool:
    return a is not None and b is not None and abs(float(a) - float(b)) <= tol


# --------------------------------------------------------------------------- #
# Group A -- cross-source metadata consistency
# --------------------------------------------------------------------------- #


def check_catalog_shape(
    sample: str, volume: str, catalog_shape: Optional[Sequence[int]],
    l0_shape: Optional[Sequence[int]],
) -> List[Finding]:
    """Catalog ``properties.shape`` must equal the actual level-0 array shape.

    A null/absent catalog shape while the level-0 array exists is itself a
    defect, not a skip: the extent is plainly knowable (the array is right
    there), and consumers resolving extents from the catalog get ``None``.
    Four such volumes shipped by 2026-08 (villa#1503) and this check's old
    ``if not catalog_shape`` guard silently passed all four. Reported as MED
    (an absence), distinct from the HIGH contradiction case below.
    """
    if not l0_shape:
        return []
    if not catalog_shape:
        return [Finding(
            "MED", "catalog_shape_missing", sample, volume,
            f"catalog properties.shape is null/absent but the level-0 array "
            f"exists with shape {list(l0_shape)}",
            {"catalog_shape": None, "array_shape": list(l0_shape)},
        )]
    if list(catalog_shape) != list(l0_shape):
        return [Finding(
            "HIGH", "catalog_shape_vs_array", sample, volume,
            f"catalog properties.shape {list(catalog_shape)} != actual L0 array "
            f"shape {list(l0_shape)}",
            {"catalog_shape": list(catalog_shape), "array_shape": list(l0_shape),
             "delta": [int(a) - int(b) for a, b in zip(catalog_shape, l0_shape)]},
        )]
    return []


def check_dtype(
    sample: str, volume: str, catalog_format: Optional[str],
    l0_dtype: Optional[str],
) -> List[Finding]:
    """Catalog ``data_format`` must match the actual array dtype."""
    if not catalog_format or not l0_dtype:
        return []
    allowed = _DTYPE_ALIASES.get(str(catalog_format).lower())
    if allowed is None:
        return [Finding(
            "LOW", "dtype_unknown_format", sample, volume,
            f"catalog data_format {catalog_format!r} not recognised (array dtype "
            f"{l0_dtype!r})", {"catalog_format": catalog_format, "array_dtype": l0_dtype},
        )]
    if str(l0_dtype) not in allowed:
        return [Finding(
            "HIGH", "catalog_dtype_vs_array", sample, volume,
            f"catalog data_format {catalog_format!r} != actual dtype {l0_dtype!r}",
            {"catalog_format": catalog_format, "array_dtype": l0_dtype},
        )]
    return []


def check_zcrop(
    sample: str, volume: str, creation_metadata: Optional[Dict[str, Any]],
    l0_z: Optional[int],
) -> List[Finding]:
    """A volume's own ``z_crop_start/z_crop_end`` must match its z-extent.

    ``z_crop_end`` is *inclusive*, so the exported z-extent is
    ``z_crop_end - z_crop_start + 1``.  This is the strongest possible evidence
    because it is internal to the catalog entry itself.
    """
    if not creation_metadata or l0_z is None:
        return []
    zs = creation_metadata.get("z_crop_start")
    ze = creation_metadata.get("z_crop_end")
    if zs is None or ze is None:
        return []
    expected = int(ze) - int(zs) + 1
    if expected != int(l0_z):
        return [Finding(
            "HIGH", "zcrop_vs_array", sample, volume,
            f"z_crop range [{zs}, {ze}] implies {expected} slices but actual L0 "
            f"z-extent is {l0_z}",
            {"z_crop_start": zs, "z_crop_end": ze, "implied": expected,
             "array_z": int(l0_z)},
        )]
    return []


def check_pixel_and_energy(
    sample: str, volume: str, long_id: str,
    catalog_um: Optional[float], catalog_kev: Optional[float],
    scan_um: Optional[float], scan_kev: Optional[float],
) -> List[Finding]:
    """Pixel size / energy must agree across catalog, filename and source scan."""
    out: List[Finding] = []
    fn = parse_long_id(long_id)
    if catalog_um is not None and fn["um"] is not None and not _close(catalog_um, fn["um"], 0.01):
        out.append(Finding(
            "MED", "pixel_size_catalog_vs_filename", sample, volume,
            f"catalog pixel_size_um {catalog_um} != filename {fn['um']}um",
            {"catalog_um": catalog_um, "filename_um": fn["um"]}))
    if catalog_um is not None and scan_um is not None and not _close(catalog_um, scan_um, 0.01):
        out.append(Finding(
            "MED", "pixel_size_volume_vs_scan", sample, volume,
            f"volume pixel_size_um {catalog_um} != source-scan {scan_um}",
            {"volume_um": catalog_um, "scan_um": scan_um}))
    if catalog_kev is not None and fn["kev"] is not None and not _close(catalog_kev, fn["kev"], 0.5):
        out.append(Finding(
            "MED", "energy_catalog_vs_filename", sample, volume,
            f"catalog energy_keV {catalog_kev} != filename {fn['kev']}keV",
            {"catalog_kev": catalog_kev, "filename_kev": fn["kev"]}))
    if catalog_kev is not None and scan_kev is not None and not _close(catalog_kev, scan_kev, 0.5):
        out.append(Finding(
            "MED", "energy_volume_vs_scan", sample, volume,
            f"volume energy_keV {catalog_kev} != source-scan {scan_kev}",
            {"volume_kev": catalog_kev, "scan_kev": scan_kev}))
    return out


# --------------------------------------------------------------------------- #
# Group B -- OME-Zarr internal structure
# --------------------------------------------------------------------------- #


def _multiscale0(zattrs: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    ms = (zattrs or {}).get("multiscales")
    if not ms:
        return None
    return ms[0] if isinstance(ms, list) else ms


def check_multiscale_levels(
    sample: str, volume: str, zattrs: Optional[Dict[str, Any]],
    present_levels: Sequence[str],
) -> List[Finding]:
    """Declared multiscale datasets and on-disk level arrays must match."""
    ms0 = _multiscale0(zattrs)
    if ms0 is None:
        if len(present_levels) > 1:
            return [Finding(
                "MED", "missing_multiscales", sample, volume,
                f"{len(present_levels)} level arrays present but no 'multiscales' "
                "metadata (bare pyramid)", {"levels": list(present_levels)})]
        return []
    declared = [str(d.get("path")) for d in ms0.get("datasets", [])]
    present = [str(p) for p in present_levels]
    out: List[Finding] = []
    for d in declared:
        if d not in present:
            out.append(Finding(
                "HIGH", "declared_level_absent", sample, volume,
                f"multiscales declares dataset {d!r} but no such level array is present",
                {"declared": declared, "present": present}))
    for p in present:
        if p not in declared:
            out.append(Finding(
                "MED", "undeclared_level_present", sample, volume,
                f"level {p!r} present on disk but not declared in multiscales",
                {"declared": declared, "present": present}))
    return out


def _scale_of(ds: Dict[str, Any]) -> Optional[Sequence[float]]:
    for t in ds.get("coordinateTransformations", []) or []:
        if t.get("type") == "scale":
            return t.get("scale")
    return None


def check_scale_factors(
    sample: str, volume: str, zattrs: Optional[Dict[str, Any]],
    level_shapes: Dict[str, Sequence[int]],
) -> List[Finding]:
    """Declared scale factors must be consistent with the actual shape progression.

    For each consecutive declared level, the ratio of scales gives the downsample
    factor ``r``; the child level's shape must then equal ``prev/r`` up to
    integer rounding (floor/ceil/round -- the generator may pick any).  This
    catches e.g. "declared 2x downsample but the axis size did not change" while
    staying robust to ceil-rounding on small dimensions.
    """
    ms0 = _multiscale0(zattrs)
    if ms0 is None:
        return []
    out: List[Finding] = []
    prev = None
    for ds in ms0.get("datasets", []):
        p = str(ds.get("path"))
        shape = level_shapes.get(p)
        scale = _scale_of(ds)
        if shape is None or scale is None:
            prev = None
            continue
        if prev is not None:
            pp, pshape, pscale = prev
            for ax in range(min(len(shape), len(scale), len(pshape), len(pscale))):
                if not pscale[ax] or not pshape[ax]:
                    continue
                r = scale[ax] / pscale[ax]            # declared downsample factor
                if abs(r - 1.0) < 1e-6:
                    continue                          # nothing declared to change here
                expected = {math.floor(pshape[ax] / r), math.ceil(pshape[ax] / r),
                            int(round(pshape[ax] / r))}
                if shape[ax] not in expected:
                    out.append(Finding(
                        "HIGH", "scale_vs_shape_ratio", sample, volume,
                        f"levels {pp}->{p} axis {ax}: declared scale ratio {r:g} implies "
                        f"~{math.ceil(pshape[ax] / r)} but level {p} has {shape[ax]}",
                        {"from": pp, "to": p, "axis": ax, "scale_ratio": r,
                         "expected": sorted(expected), "actual": shape[ax]}))
                    break
        prev = (p, shape, scale)
    return out


def check_pyramid_shapes(
    sample: str, volume: str, level_shapes: Dict[str, Sequence[int]],
) -> List[Finding]:
    """Each level must be the ceil-halving of the previous (factor-2 pyramid)."""
    keys = sorted((k for k in level_shapes if str(k).isdigit()), key=int)
    out: List[Finding] = []
    for a, b in zip(keys, keys[1:]):
        sa, sb = level_shapes[a], level_shapes[b]
        if len(sa) != len(sb):
            out.append(Finding(
                "HIGH", "pyramid_ndim", sample, volume,
                f"levels {a}->{b} differ in ndim: {list(sa)} vs {list(sb)}",
                {"from_shape": list(sa), "to_shape": list(sb)}))
            continue
        for ax in range(len(sa)):
            expected = math.ceil(sa[ax] / 2)
            if sb[ax] != expected:
                out.append(Finding(
                    "MED", "pyramid_shape", sample, volume,
                    f"levels {a}->{b} axis {ax}: expected ceil({sa[ax]}/2)={expected} "
                    f"but level {b} has {sb[ax]}",
                    {"from": a, "to": b, "axis": ax,
                     "expected": expected, "actual": sb[ax]}))
                break
    return out


def check_level_consistency(
    sample: str, volume: str, levels: Sequence[Dict[str, Any]],
) -> List[Finding]:
    """dtype / ndim / dimension_separator must be consistent across levels."""
    out: List[Finding] = []
    dtypes = {str(l.get("dtype")) for l in levels if l.get("dtype") is not None}
    ndims = {len(l["shape"]) for l in levels if l.get("shape")}
    seps = {l.get("dimsep") for l in levels if l.get("dimsep") is not None}
    if len(dtypes) > 1:
        out.append(Finding("MED", "mixed_dtype", sample, volume,
                           f"levels use mixed dtypes {sorted(dtypes)}", {"dtypes": sorted(dtypes)}))
    if len(ndims) > 1:
        out.append(Finding("HIGH", "mixed_ndim", sample, volume,
                           f"levels use mixed ndim {sorted(ndims)}", {"ndims": sorted(ndims)}))
    if len(seps) > 1:
        out.append(Finding("LOW", "mixed_dimension_separator", sample, volume,
                           f"levels use mixed dimension_separator {sorted(seps)}",
                           {"separators": sorted(seps)}))
    return out


# --------------------------------------------------------------------------- #
# Group C -- pyramid value-correctness
# --------------------------------------------------------------------------- #


def downsample_mean_round(fine: np.ndarray) -> np.ndarray:
    """Canonical open-data downsample: 2x2x2 block mean, rounded, same dtype.

    Trims each axis to an even length first (matching how the interior is
    generated); edge voxels at odd boundaries are handled by the generator's
    partial-block averaging and are excluded from strict comparison.
    """
    if fine.ndim != 3:
        raise ValueError("expected a 3-D block")
    z, y, x = (s // 2 * 2 for s in fine.shape)
    core = fine[:z, :y, :x].astype(np.float64)
    gz, gy, gx = z // 2, y // 2, x // 2
    pooled = core.reshape(gz, 2, gy, 2, gx, 2).mean(axis=(1, 3, 5))
    out = np.round(pooled)
    return out.astype(fine.dtype)


def classify_downsample(coarse: np.ndarray, fine: np.ndarray) -> Dict[str, Any]:
    """Identify which operator maps ``fine`` -> ``coarse`` on the shared interior.

    Returns the best-fitting operator plus per-operator (max_abs_diff,
    mean_abs_diff, percent_exact) so a caller can flag deviations from the
    canonical ``mean_round``.
    """
    z, y, x = (s // 2 * 2 for s in fine.shape)
    gz, gy, gx = z // 2, y // 2, x // 2
    gz, gy, gx = min(gz, coarse.shape[0]), min(gy, coarse.shape[1]), min(gx, coarse.shape[2])
    fpool = fine[:2 * gz, :2 * gy, :2 * gx].astype(np.float64).reshape(gz, 2, gy, 2, gx, 2)
    target = coarse[:gz, :gy, :gx].astype(np.float64)
    mean_ds = fpool.mean(axis=(1, 3, 5))
    candidates = {
        "mean_round": np.round(mean_ds),
        "mean_floor": np.floor(mean_ds),
        "mean_exact": mean_ds,
        "subsample": fine[:2 * gz:2, :2 * gy:2, :2 * gx:2][:gz, :gy, :gx].astype(np.float64),
        "max": fpool.max(axis=(1, 3, 5)),
    }
    stats: Dict[str, Tuple[float, float, float]] = {}
    for name, cand in candidates.items():
        d = np.abs(cand[:gz, :gy, :gx] - target)
        stats[name] = (float(d.max()), float(d.mean()), float(100.0 * np.mean(d < 1e-9)))
    best = min(stats, key=lambda k: stats[k][1])
    return {
        "best": best,
        "stats": stats,
        "signal_pct": float(100.0 * np.mean(target > 0)),
        "grid": [gz, gy, gx],
    }


def check_downsample_pair(
    sample: str, volume: str, from_level: str, to_level: str,
    coarse: np.ndarray, fine: np.ndarray, min_signal: float = 1.0,
) -> List[Finding]:
    """Flag a level transition whose operator is not canonical ``mean_round``."""
    res = classify_downsample(coarse, fine)
    if res["signal_pct"] < min_signal:
        return []  # an (almost) empty block can't discriminate operators
    mx, mn, exact = res["stats"]["mean_round"]
    canonical = res["best"] == "mean_round" and mx <= 1.0 and exact >= 99.0
    if canonical:
        return []
    return [Finding(
        "HIGH", "downsample_operator", sample, volume,
        f"level {from_level}->{to_level} does not match canonical downsample: best "
        f"operator {res['best']!r}, mean_round exact only {exact:.1f}% "
        f"(max abs diff {mx:g})",
        {"from": from_level, "to": to_level, "best_operator": res["best"],
         "mean_round_pct_exact": round(exact, 2), "mean_round_max_diff": mx,
         "signal_pct": round(res["signal_pct"], 1)})]
