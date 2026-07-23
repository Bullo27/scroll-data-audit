"""Command-line interface for scroll-data-audit.

Examples
--------
    # fast metadata audit of the whole open-data catalog
    python -m scroll_data_audit --out reports/

    # include the deeper pyramid value-correctness checks
    python -m scroll_data_audit --deep --out reports/

    # audit a single sample
    python -m scroll_data_audit --sample PHerc0172 --deep
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from .audit import run_audit
from .report import render_markdown
from .s3io import OpenData


def _progress(i, n, ref, findings):
    flag = "" if not findings else "  <<< " + ", ".join(sorted({f.severity for f in findings}))
    print(f"[{i:3d}/{n}] {ref.sample:16s} {ref.long_id[:44]:44s} "
          f"{len(findings)} finding(s){flag}", file=sys.stderr, flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="scroll-data-audit", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", action="append", default=None,
                    help="restrict to sample id(s), e.g. PHerc0172 (repeatable)")
    ap.add_argument("--deep", action="store_true",
                    help="also verify pyramid value-correctness (slower)")
    ap.add_argument("--out", default=None, help="directory to write report.md/report.json")
    ap.add_argument("--quiet", action="store_true", help="suppress per-volume progress")
    args = ap.parse_args(argv)

    od = OpenData()
    report = run_audit(od, samples=args.sample, deep=args.deep,
                       progress=None if args.quiet else _progress)

    print(f"\n{report['n_findings']} finding(s), {report.get('n_high', 0)} HIGH, "
          f"over {report['n_volumes']} volumes in {report['elapsed_s']}s", file=sys.stderr)

    md = render_markdown(report)
    if args.out:
        os.makedirs(args.out, exist_ok=True)
        with open(os.path.join(args.out, "report.md"), "w") as fh:
            fh.write(md)
        with open(os.path.join(args.out, "report.json"), "w") as fh:
            json.dump(report, fh, indent=1)
        print(f"wrote {args.out}/report.md and report.json", file=sys.stderr)
    else:
        print(md)
    return 1 if report.get("n_high", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
