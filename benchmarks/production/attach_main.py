#!/usr/bin/env python3
"""Add the frozen main captures to a completed public production report."""

import argparse
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "typography"))
from skparagraph_report import render_index


def attach(candidate, control, expected_revision):
    summary = json.loads((candidate / "capture-summary.json").read_text())
    baseline = json.loads((control / "capture-summary.json").read_text())
    if baseline["mirageRevision"] != expected_revision:
        raise ValueError("Control archive was not generated from the specified integrated main")
    if baseline["canonicalReportSha256"] != summary["canonicalReportSha256"]:
        raise ValueError("Historical reference changed between main and candidate")
    for fixture, entry in summary["paragraphReferences"].items():
        old = baseline["paragraphReferences"][fixture]
        if entry.get("pngSha256") != old.get("pngSha256") or entry.get("logSha256") != old.get("logSha256"):
            raise ValueError(f"Native reference or callbacks changed for {fixture}")
    base_mode = baseline["captures"]["a-default"]
    if base_mode["frozenExitCode"] != 0:
        raise ValueError("Integrated main failed its frozen reference check")
    shutil.copytree(control / "a-default", candidate / "latest-main")
    summary["captures"] = {"latest-main": base_mode, **summary["captures"]}
    summary["publicationControl"] = {
        "revision": expected_revision,
        "comparison": "Main captures from an independent run. Timing is not pooled across runners.",
    }
    render_index(candidate, summary)
    (candidate / "capture-summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("control", type=Path)
    parser.add_argument("expected_revision")
    args = parser.parse_args()
    attach(args.candidate.resolve(), args.control.resolve(), args.expected_revision)
