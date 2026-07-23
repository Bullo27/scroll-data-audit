"""scroll-data-audit: integrity auditor for the Vesuvius Challenge open-data.

Public entry points::

    from scroll_data_audit import OpenData, run_audit
    report = run_audit(OpenData(), deep=False)
"""

from .checks import Finding, CANONICAL_DOWNSAMPLE  # noqa: F401
from .s3io import OpenData, BUCKET  # noqa: F401
from .audit import run_audit, iter_catalog_volumes, VolumeRef  # noqa: F401
from .report import render_markdown  # noqa: F401

__version__ = "0.1.0"
