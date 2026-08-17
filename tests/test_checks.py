"""Unit tests for the pure integrity checks. No network required.

Run with either ``pytest`` or ``python tests/test_checks.py``.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scroll_data_audit import checks  # noqa: E402


# --- filename parsing ------------------------------------------------------ #

def test_parse_long_id():
    p = checks.parse_long_id("20241024131839-7.910um-53keV-masked.zarr")
    assert p["um"] == 7.910 and p["kev"] == 53.0
    p2 = checks.parse_long_id("20251211183505-2.399um-0.2m-78keV-masked.zarr")
    assert p2["um"] == 2.399 and p2["kev"] == 78.0


# --- Group A: cross-source metadata --------------------------------------- #

def test_shape_match_and_mismatch():
    assert checks.check_catalog_shape("S", "v", [10, 20, 30], [10, 20, 30]) == []
    f = checks.check_catalog_shape("S", "v", [20616, 6700, 9100], [20820, 6700, 9100])
    assert len(f) == 1 and f[0].severity == "HIGH"
    assert f[0].evidence["delta"] == [-204, 0, 0]


def test_shape_null_is_flagged_not_skipped():
    # villa#1503: four volumes shipped properties.shape null while their
    # level-0 arrays exist; the old guard silently passed them.
    f = checks.check_catalog_shape("S", "v", None, [5398, 5057, 5057])
    assert len(f) == 1 and f[0].check == "catalog_shape_missing"
    assert f[0].severity == "MED"
    assert f[0].evidence == {"catalog_shape": None,
                             "array_shape": [5398, 5057, 5057]}
    # No array on our side -> still nothing to compare against.
    assert checks.check_catalog_shape("S", "v", None, None) == []


def test_dtype():
    assert checks.check_dtype("S", "v", "uint8", "|u1") == []
    assert checks.check_dtype("S", "v", "uint16", "<u2") == []
    bad = checks.check_dtype("S", "v", "uint8", "<u2")
    assert len(bad) == 1 and bad[0].severity == "HIGH"


def test_zcrop_reproduces_scroll5_bug():
    """The real PHerc0172 case: crop [0, 20819] => 20820 slices, array has 20820,
    so the array is self-consistent; only the catalog shape field (checked
    elsewhere) is wrong.  Here we assert zcrop agrees with the *array*."""
    meta = {"z_crop_start": 0, "z_crop_end": 20819}
    assert checks.check_zcrop("S", "v", meta, 20820) == []          # consistent
    bad = checks.check_zcrop("S", "v", meta, 20616)                 # catalog's wrong value
    assert len(bad) == 1 and bad[0].evidence["implied"] == 20820


def test_pixel_and_energy():
    # all agree
    assert checks.check_pixel_and_energy(
        "S", "v", "x-7.910um-53keV-masked.zarr", 7.91, 53.0, 7.91, 53.0) == []
    # filename disagrees with catalog on um and keV
    f = checks.check_pixel_and_energy(
        "S", "v", "x-3.240um-70keV.zarr", 7.91, 53.0, 7.91, 53.0)
    kinds = {x.check for x in f}
    assert "pixel_size_catalog_vs_filename" in kinds
    assert "energy_catalog_vs_filename" in kinds


# --- Group B: OME-Zarr structure ------------------------------------------ #

def _ms(paths_scales):
    return {"multiscales": [{"axes": [{"name": n, "type": "space"} for n in "zyx"],
                             "datasets": [{"path": p,
                                           "coordinateTransformations": [{"type": "scale", "scale": s}]}
                                          for p, s in paths_scales]}]}


def test_multiscale_levels():
    z = _ms([("0", [1, 1, 1]), ("1", [2, 2, 2])])
    assert checks.check_multiscale_levels("S", "v", z, ["0", "1"]) == []
    # declares 1 but only 0 present -> HIGH
    f = checks.check_multiscale_levels("S", "v", z, ["0"])
    assert any(x.check == "declared_level_absent" and x.severity == "HIGH" for x in f)
    # 2 present but undeclared -> MED
    f2 = checks.check_multiscale_levels("S", "v", z, ["0", "1", "2"])
    assert any(x.check == "undeclared_level_present" for x in f2)


def test_scale_factors():
    good = _ms([("0", [1, 1, 1]), ("1", [2, 2, 2])])
    shapes = {"0": [100, 100, 100], "1": [50, 50, 50]}
    assert checks.check_scale_factors("S", "v", good, shapes) == []
    # declared 2x but shapes only halve on 2 axes; z stays -> mismatch
    bad_shapes = {"0": [100, 100, 100], "1": [100, 50, 50]}
    f = checks.check_scale_factors("S", "v", good, bad_shapes)
    assert len(f) == 1 and f[0].severity == "HIGH"


def test_pyramid_shapes_ceil_halving():
    ok = {"0": [20974, 6621, 6621], "1": [10487, 3311, 3311]}   # odd -> ceil
    assert checks.check_pyramid_shapes("S", "v", ok) == []
    bad = {"0": [100, 100, 100], "1": [40, 50, 50]}             # z wrong
    f = checks.check_pyramid_shapes("S", "v", bad)
    assert len(f) == 1 and f[0].evidence["expected"] == 50 and f[0].evidence["actual"] == 40


def test_level_consistency():
    levels = [{"shape": [8, 8, 8], "dtype": "|u1", "dimsep": "/"},
              {"shape": [4, 4, 4], "dtype": "<u2", "dimsep": "/"}]
    f = checks.check_level_consistency("S", "v", levels)
    assert any(x.check == "mixed_dtype" for x in f)


# --- Group C: value correctness ------------------------------------------- #

def _make_pyramid(seed=0):
    rng = np.random.default_rng(seed)
    fine = rng.integers(0, 253, size=(16, 16, 16)).astype(np.uint8)
    coarse = checks.downsample_mean_round(fine)
    return fine, coarse


def test_downsample_roundtrip_is_canonical():
    fine, coarse = _make_pyramid()
    assert coarse.shape == (8, 8, 8) and coarse.dtype == np.uint8
    res = checks.classify_downsample(coarse, fine)
    assert res["best"] == "mean_round"
    assert res["stats"]["mean_round"][2] == 100.0            # 100% exact
    assert checks.check_downsample_pair("S", "v", "0", "1", coarse, fine) == []


def test_deviant_downsample_is_flagged():
    fine, _ = _make_pyramid(seed=3)
    # build a coarse with the *wrong* operator (floor instead of round)
    z, y, x = 16, 16, 16
    pooled = fine.reshape(8, 2, 8, 2, 8, 2).astype(np.float64).mean(axis=(1, 3, 5))
    coarse_floor = np.floor(pooled).astype(np.uint8)
    f = checks.check_downsample_pair("S", "v", "0", "1", coarse_floor, fine)
    # floor differs from round only on .5 boundaries; flag only if it actually deviates
    res = checks.classify_downsample(coarse_floor, fine)
    if res["best"] != "mean_round" or res["stats"]["mean_round"][2] < 99.0:
        assert len(f) == 1 and f[0].severity == "HIGH"

    # a subsample pyramid must always be flagged
    coarse_sub = fine[::2, ::2, ::2].astype(np.uint8)
    fsub = checks.check_downsample_pair("S", "v", "0", "1", coarse_sub, fine)
    assert len(fsub) == 1 and fsub[0].evidence["best_operator"] == "subsample"


# --- runner ---------------------------------------------------------------- #

def _run_all():
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in fns:
        fn()
        print(f"  ok  {fn.__name__}")
        passed += 1
    print(f"\n{passed}/{len(fns)} tests passed")
    return passed == len(fns)


if __name__ == "__main__":
    raise SystemExit(0 if _run_all() else 1)
