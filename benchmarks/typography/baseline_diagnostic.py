#!/usr/bin/env python3
"""Evaluate the full-font-metrics baseline formula against recorded iOS lines."""

import argparse
import json
from pathlib import Path


def baseline(line):
    return line["y"] + line["ascender"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("callbacks", type=Path)
    args = parser.parse_args()
    raw = json.loads(args.callbacks.read_text())
    native = raw["ios"]["events"]
    fantom = raw["mirage"]["events"]
    metrics = {}
    for face in ("regular", "bold"):
        line = fantom[face]["lines"][0]
        ascent = 2 * line["ascender"] - line["height"]
        metrics[face] = {"ascentDp": ascent, "descentAndLeadingDp": line["height"] - ascent}
    rows = []
    for case, event in fantom.items():
        if case in {"arabic", "mixed-direction"}:
            continue
        before = event["lines"]
        reference = native[case]["lines"]
        if [line["text"] for line in before] != [line["text"] for line in reference]:
            raise ValueError(f"line strings changed in {case}; baseline indices are unpaired")
        half_descent = metrics["bold" if case == "bold" else "regular"]["descentAndLeadingDp"] / 2
        for index, (old, measured) in enumerate(zip(before, reference, strict=True)):
            candidate = baseline(old) - half_descent
            rows.append({
                "case": case, "index": index,
                "nativeDp": baseline(measured), "fantomDp": baseline(old), "formulaDp": candidate,
                "observedErrorDp": abs(baseline(old) - baseline(measured)),
                "formulaErrorDp": abs(candidate - baseline(measured)),
            })
    print(json.dumps({
        "status": "formula-only",
        "inputs": metrics,
        "observations": len(rows),
        "maxObservedErrorDp": max(row["observedErrorDp"] for row in rows),
        "maxFormulaErrorDp": max(row["formulaErrorDp"] for row in rows),
        "lines": rows,
    }, indent=2))


if __name__ == "__main__":
    main()
