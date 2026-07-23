"""Render an audit report as human-readable Markdown."""

from __future__ import annotations

import json
from typing import Any, Dict

_SEV_ICON = {"HIGH": "🔴", "MED": "🟠", "LOW": "🟡", "INFO": "🔵"}


def render_markdown(report: Dict[str, Any]) -> str:
    lines = []
    a = lines.append
    a("# Vesuvius open-data integrity report\n")
    a(f"- bucket: `{report['bucket']}`")
    a(f"- samples: **{report['n_samples']}**, volumes audited: **{report['n_volumes']}**")
    a(f"- deep value-check: **{'yes' if report.get('deep') else 'no'}**")
    a(f"- findings: **{report['n_findings']}** ({report.get('n_high', 0)} HIGH)")
    a(f"- elapsed: {report.get('elapsed_s', '?')} s\n")

    in_bucket = [v for v in report["volumes"] if v.get("in_bucket")]
    not_in = [v for v in report["volumes"] if not v.get("in_bucket")]
    a(f"{len(in_bucket)} volumes present in the open bucket; "
      f"{len(not_in)} catalog volumes not found there.\n")

    a("## Findings\n")
    if not report["findings"]:
        a("_No inconsistencies detected — clean bill of health._\n")
    else:
        a("| sev | check | sample | volume | detail |")
        a("|-----|-------|--------|--------|--------|")
        for d in report["findings"]:
            icon = _SEV_ICON.get(d["severity"], "")
            msg = d["message"].replace("|", "\\|")
            a(f"| {icon} {d['severity']} | `{d['check']}` | {d['sample']} | "
              f"`{d['volume']}` | {msg} |")
        a("")
        a("### Evidence\n")
        for d in report["findings"]:
            a(f"**{d['severity']} · {d['check']} · {d['sample']}/{d['volume']}**  ")
            a(f"{d['message']}  ")
            a("```json")
            a(json.dumps(d["evidence"], indent=2))
            a("```\n")

    a("## Per-volume coverage\n")
    a("| sample | volume | in bucket | levels | L0 shape | dtype | findings |")
    a("|--------|--------|-----------|--------|----------|-------|----------|")
    for v in report["volumes"]:
        a(f"| {v['sample']} | `{v['volume']}` | {'✓' if v.get('in_bucket') else '—'} | "
          f"{v.get('n_levels', 0)} | {v.get('l0_shape', '')} | {v.get('dtype', '')} | "
          f"{v.get('n_findings', 0)} |")
    a("")
    return "\n".join(lines)
