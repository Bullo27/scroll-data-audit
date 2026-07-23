"""Orchestrate the open-data integrity audit.

Walks every volume described by the canonical catalog, reconciles it against the
actual Zarr arrays, and (optionally, ``deep=True``) verifies multiscale value
correctness by sampling signal-rich aligned blocks.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from . import checks
from .checks import Finding
from .s3io import OpenData


@dataclass
class VolumeRef:
    sample: str
    volume_id: str
    long_id: str
    s3_path: str
    props: Dict[str, Any] = field(default_factory=dict)
    creation_meta: Dict[str, Any] = field(default_factory=dict)
    scan_um: Optional[float] = None
    scan_kev: Optional[float] = None


def _scan_props(sample_entry: Dict[str, Any], scan_id: Optional[str]) -> Tuple[Optional[float], Optional[float]]:
    scans = sample_entry.get("scans", {}) or {}
    scan = scans.get(scan_id, {}) if scan_id else {}
    p = (scan or {}).get("properties", {}) or {}
    return p.get("pixel_size_um"), p.get("energy_keV")


def iter_catalog_volumes(catalog: Dict[str, Any]) -> List[VolumeRef]:
    """Flatten ``catalog['samples']`` into a list of :class:`VolumeRef`."""
    refs: List[VolumeRef] = []
    for sid, entry in catalog.get("samples", {}).items():
        vols = entry.get("volumes", {}) or {}
        if isinstance(vols, list):
            vols = {v.get("id", str(i)): v for i, v in enumerate(vols)}
        for vid, v in vols.items():
            long_id = v.get("long_id") or ""
            name = long_id if long_id.endswith(".zarr") else long_id + ".zarr"
            df = v.get("derived_from")
            scan_id = df.get("id") if isinstance(df, dict) else None
            um, kev = _scan_props(entry, scan_id)
            refs.append(VolumeRef(
                sample=sid, volume_id=str(vid), long_id=long_id,
                s3_path=f"{sid}/volumes/{name}",
                props=v.get("properties", {}) or {},
                creation_meta=(v.get("creation", {}) or {}).get("metadata", {}) or {},
                scan_um=um, scan_kev=kev,
            ))
    return refs


# --------------------------------------------------------------------------- #
# metadata audit (cheap -- one .zarray + .zattrs per level)
# --------------------------------------------------------------------------- #


def audit_volume_metadata(od: OpenData, ref: VolumeRef) -> Tuple[List[Finding], Dict[str, Any]]:
    """Run all metadata checks for one volume. Returns (findings, info)."""
    info: Dict[str, Any] = {"s3_path": ref.s3_path, "in_bucket": False, "n_levels": 0}
    level_names = od.level_names(ref.s3_path) if od.exists(ref.s3_path) else []
    if not level_names:
        info["status"] = "not_in_open_bucket"
        return [], info
    info["in_bucket"] = True

    levels: List[Dict[str, Any]] = []
    level_shapes: Dict[str, Any] = {}
    for L in level_names:
        m = od.array_meta(ref.s3_path, L)
        if m is None:
            continue
        m["name"] = L
        levels.append(m)
        if m.get("shape"):
            level_shapes[L] = m["shape"]
    info["n_levels"] = len(levels)
    if not levels:
        info["status"] = "no_readable_levels"
        return [], info
    zattrs = od.zattrs(ref.s3_path)
    l0 = levels[0]
    l0_shape = l0.get("shape")
    info["l0_shape"] = list(l0_shape) if l0_shape else None
    info["dtype"] = l0.get("dtype")

    f: List[Finding] = []
    f += checks.check_catalog_shape(ref.sample, ref.long_id, ref.props.get("shape"), l0_shape)
    f += checks.check_dtype(ref.sample, ref.long_id, ref.props.get("data_format"), l0.get("dtype"))
    f += checks.check_zcrop(ref.sample, ref.long_id, ref.creation_meta,
                            l0_shape[0] if l0_shape else None)
    f += checks.check_pixel_and_energy(
        ref.sample, ref.long_id, ref.long_id,
        ref.props.get("pixel_size_um"), ref.props.get("energy_keV"),
        ref.scan_um, ref.scan_kev)
    f += checks.check_multiscale_levels(ref.sample, ref.long_id, zattrs, level_names)
    f += checks.check_scale_factors(ref.sample, ref.long_id, zattrs, level_shapes)
    f += checks.check_pyramid_shapes(ref.sample, ref.long_id, level_shapes)
    f += checks.check_level_consistency(ref.sample, ref.long_id, levels)
    info["status"] = "audited"
    return f, info


# --------------------------------------------------------------------------- #
# value audit (deeper -- sampled blocks)
# --------------------------------------------------------------------------- #


def _find_signal_center(arr, probe: int = 48, grid: int = 4) -> Tuple[float, float, float]:
    """Locate a signal-rich region via a coarse grid of small lazy reads."""
    shp = arr.shape
    best = (-1.0, (0.5, 0.5, 0.5))
    for iz in range(grid):
        for iy in range(grid):
            for ix in range(grid):
                cs = [int((i + 0.5) / grid * s) for i, s in zip((iz, iy, ix), shp)]
                o = [min(max(c - probe // 2, 0), max(s - probe, 0)) for c, s in zip(cs, shp)]
                b = [min(probe, s) for s in shp]
                try:
                    blk = np.asarray(arr[o[0]:o[0] + b[0], o[1]:o[1] + b[1], o[2]:o[2] + b[2]])
                except Exception:
                    continue
                d = float((blk > 0).mean())
                if d > best[0]:
                    best = (d, tuple((oo + bb / 2) / ss for oo, bb, ss in zip(o, b, shp)))
    return best[1]


def audit_volume_values(od: OpenData, ref: VolumeRef, block: int = 64) -> Tuple[List[Finding], List[Dict[str, Any]]]:
    """Verify every level transition's downsample operator on a sampled block."""
    level_names = od.level_names(ref.s3_path)
    if len(level_names) < 2:
        return [], []
    arrays = [od.level_array(ref.s3_path, L) for L in level_names]
    if any(a.ndim != 3 for a in arrays):
        return [], []
    center = _find_signal_center(arrays[-1])
    findings: List[Finding] = []
    pairs: List[Dict[str, Any]] = []
    for a in range(len(arrays) - 1):
        fine, coarse = arrays[a], arrays[a + 1]
        cs = coarse.shape
        b = [min(block, cs[0]), min(block, cs[1]), min(block, cs[2])]
        o = [min(max(int(center[ax] * cs[ax]) - b[ax] // 2, 0), cs[ax] - b[ax]) for ax in range(3)]
        fo = [2 * x for x in o]
        fb = [min(2 * b[ax], fine.shape[ax] - fo[ax]) for ax in range(3)]
        b = [fb[ax] // 2 for ax in range(3)]
        if min(b) <= 0:
            continue
        cblk = np.asarray(coarse[o[0]:o[0] + b[0], o[1]:o[1] + b[1], o[2]:o[2] + b[2]])
        fblk = np.asarray(fine[fo[0]:fo[0] + 2 * b[0], fo[1]:fo[1] + 2 * b[1], fo[2]:fo[2] + 2 * b[2]])
        res = checks.classify_downsample(cblk, fblk)
        pairs.append({"from": level_names[a], "to": level_names[a + 1],
                      "best": res["best"], "signal_pct": round(res["signal_pct"], 1),
                      "mean_round": res["stats"]["mean_round"]})
        findings += checks.check_downsample_pair(
            ref.sample, ref.long_id, level_names[a], level_names[a + 1], cblk, fblk)
    return findings, pairs


# --------------------------------------------------------------------------- #
# top-level runner
# --------------------------------------------------------------------------- #


def run_audit(od: OpenData, samples: Optional[List[str]] = None,
              deep: bool = False, progress=None) -> Dict[str, Any]:
    catalog = od.load_catalog()
    refs = iter_catalog_volumes(catalog)
    if samples:
        want = set(samples)
        refs = [r for r in refs if r.sample in want]
    t0 = time.time()
    report: Dict[str, Any] = {
        "bucket": od.bucket,
        "n_samples": len({r.sample for r in refs}),
        "n_volumes": len(refs),
        "deep": deep,
        "volumes": [],
        "findings": [],
    }
    for i, ref in enumerate(refs):
        meta_findings, info = audit_volume_metadata(od, ref)
        vol_rec = {"sample": ref.sample, "volume": ref.long_id, **info,
                   "n_findings": len(meta_findings)}
        all_f = list(meta_findings)
        if deep and info.get("in_bucket"):
            try:
                vf, pairs = audit_volume_values(od, ref)
                all_f += vf
                vol_rec["value_pairs"] = pairs
                vol_rec["n_findings"] = len(all_f)
            except Exception as exc:  # never let one volume abort the sweep
                vol_rec["value_error"] = str(exc)[:120]
        report["volumes"].append(vol_rec)
        report["findings"].extend(f.as_dict() for f in all_f)
        if progress:
            progress(i + 1, len(refs), ref, all_f)
    report["elapsed_s"] = round(time.time() - t0, 1)
    order = {"HIGH": 0, "MED": 1, "LOW": 2, "INFO": 3}
    report["findings"].sort(key=lambda d: order.get(d["severity"], 9))
    report["n_findings"] = len(report["findings"])
    report["n_high"] = sum(1 for d in report["findings"] if d["severity"] == "HIGH")
    return report
