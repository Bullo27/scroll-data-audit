"""Anonymous, read-only access to the Vesuvius Challenge open-data bucket.

Nothing here needs credentials -- the ``vesuvius-challenge-open-data`` bucket is
public.  All reads are retried because occasional transient S3 errors otherwise
masquerade as "missing" data (a lesson learned the hard way while building this).
"""

from __future__ import annotations

import gzip
import json
import time
from typing import Any, Dict, List, Optional

import numpy as np

BUCKET = "vesuvius-challenge-open-data"


class OpenData:
    """Thin retrying wrapper over ``s3fs`` + ``zarr`` for the public bucket."""

    def __init__(self, bucket: str = BUCKET, anon: bool = True, retries: int = 5):
        import s3fs  # imported lazily so ``checks`` stays import-light for tests

        self.bucket = bucket
        self.anon = anon
        self.retries = retries
        self.fs = s3fs.S3FileSystem(anon=anon)
        self._zarr_cache: Dict[str, Any] = {}

    # -- low level ---------------------------------------------------------- #

    def _retry(self, fn, *a, **k):
        last = None
        for i in range(self.retries):
            try:
                return fn(*a, **k)
            except FileNotFoundError:
                return None
            except Exception as exc:  # transient S3 hiccup
                last = exc
                time.sleep(0.6 * (i + 1))
        raise last  # type: ignore[misc]

    def cat_json(self, path: str) -> Optional[Any]:
        raw = self._retry(self.fs.cat_file, f"{self.bucket}/{path}")
        if raw is None:
            return None
        if raw[:2] == b"\x1f\x8b":  # gzip magic
            raw = gzip.decompress(raw)
        return json.loads(raw)

    def exists(self, path: str) -> bool:
        return bool(self._retry(self.fs.exists, f"{self.bucket}/{path}"))

    def ls(self, path: str) -> List[str]:
        entries = self._retry(self.fs.ls, f"{self.bucket}/{path}", detail=False) or []
        return [e.rstrip("/").split("/")[-1] for e in entries]

    # -- catalog ------------------------------------------------------------ #

    def load_catalog(self) -> Dict[str, Any]:
        """Load the canonical root ``metadata.json`` (gzip-encoded)."""
        cat = self.cat_json("metadata.json")
        if cat is None:
            raise RuntimeError("could not load root metadata.json")
        return cat

    # -- zarr --------------------------------------------------------------- #

    def open_group(self, zarr_path: str):
        import zarr

        if zarr_path not in self._zarr_cache:
            self._zarr_cache[zarr_path] = zarr.open(
                f"s3://{self.bucket}/{zarr_path}", mode="r",
                storage_options={"anon": self.anon},
            )
        return self._zarr_cache[zarr_path]

    def level_names(self, zarr_path: str) -> List[str]:
        grp = self.open_group(zarr_path)
        names = [str(k) for k in grp.keys() if str(k).isdigit()]
        return sorted(names, key=int)

    def zattrs(self, zarr_path: str) -> Dict[str, Any]:
        grp = self.open_group(zarr_path)
        return dict(grp.attrs)

    def array_meta(self, zarr_path: str, level: str) -> Optional[Dict[str, Any]]:
        """Read one level's ``.zarray`` (v2) or ``zarr.json`` (v3) header only."""
        za = self.cat_json(f"{zarr_path}/{level}/.zarray")
        if za is not None:
            return {"shape": za.get("shape"), "chunks": za.get("chunks"),
                    "dtype": za.get("dtype"),
                    "dimsep": za.get("dimension_separator", "."),
                    "fill": za.get("fill_value")}
        zj = self.cat_json(f"{zarr_path}/{level}/zarr.json")
        if zj is not None and zj.get("node_type") == "array":
            cg = (zj.get("chunk_grid") or {}).get("configuration", {}).get("chunk_shape")
            return {"shape": zj.get("shape"), "chunks": cg,
                    "dtype": str(zj.get("data_type")), "dimsep": None,
                    "fill": zj.get("fill_value")}
        return None

    def read_block(self, zarr_path: str, level: str,
                   offset, size) -> np.ndarray:
        """Lazily read a sub-block of one level (only the covering chunks)."""
        arr = self.open_group(zarr_path)[str(level)]
        sl = tuple(slice(o, o + s) for o, s in zip(offset, size))
        return np.asarray(arr[sl])

    def level_array(self, zarr_path: str, level: str):
        return self.open_group(zarr_path)[str(level)]
