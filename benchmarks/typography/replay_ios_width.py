#!/usr/bin/env python3
"""Replay pinned iOS paragraph measurement policy on existing public callbacks."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import struct
import subprocess


def callback_events(data):
    rows = {}
    for line in data.decode().splitlines():
        _, marker, payload = line.partition("MIRAGE_PARAGRAPH ")
        if marker:
            event = json.JSONDecoder().raw_decode(payload)[0]
            rows.setdefault(event["id"], {})[event["kind"]] = event["value"]
    return rows


def f32(value):
    return struct.unpack("f", struct.pack("f", value))[0]


def pixel_ceil(dp, scale, epsilon=0.001):
    # Match the pinned upstream helper's Float epsilon, multiply, and divide.
    return f32(math.ceil(f32(f32(dp + f32(epsilon)) * scale)) / scale)


def replay(native, control, fixture):
    width = fixture["regionDp"]["width"]
    rows = []
    for case in fixture["cases"]:
        name = case["id"]
        original = native[name]
        captured = control[name]
        lines = captured["lines"]
        raw_height = sum(line["height"] for line in lines)
        if not math.isclose(raw_height, captured["layout"]["height"], abs_tol=0.001):
            raise ValueError(f"Callback heights do not reproduce C0 box height for {name}")
        wrapped = any(not line["text"].endswith("\n") for line in lines[:-1])
        raw_width_proxy = max(line["width"] for line in lines)
        auto_width = width if wrapped else raw_width_proxy
        rows.append({
            "case": name,
            "cohort": "holdout" if name.endswith("-holdout") else "primary",
            "visibleSoftWrap": wrapped,
            "nativeHeightDp": original["layout"]["height"],
            "observedControlHeightDp": captured["layout"]["height"],
            "predictedHeightDp": pixel_ceil(raw_height, 3),
            "predictedReferenceReleaseHeightDp": pixel_ceil(raw_height, 3, epsilon=0),
            "observedNativeAndControlWidthDp": [
                original["layout"]["width"], captured["layout"]["width"]
            ],
            "unclampedMeasuredWidthProxyDp": {
                "controlLogicalCeiling": math.ceil(raw_width_proxy),
                "proposedAutoPhysicalCeiling": min(width, pixel_ceil(auto_width, 3)),
                "proposedLongestLinePhysicalCeiling": min(width, pixel_ceil(raw_width_proxy, 3)),
            },
        })
    return rows


def git_blob(path):
    return subprocess.check_output(["git", "show", f"2abfd47:{path}"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path, help="Recorded prior hosted SkParagraph iOS callback log")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = {
        "nativeIos": git_blob("artifacts/typography/paragraph-native/ios.log"),
        "priorSkParagraph": args.control.read_bytes(),
        "fixture": git_blob("fixtures/typography/paragraph/cases.json"),
    }
    rows = replay(callback_events(source["nativeIos"]), callback_events(source["priorSkParagraph"]),
                  json.loads(source["fixture"]))
    primary = [row for row in rows if row["cohort"] == "primary"]
    report = {
        "schemaVersion": 1,
        "classification": "Counterfactual callback replay without a rebuilt candidate",
        "scale": 3,
        "sourceSha256": {name: hashlib.sha256(data).hexdigest() for name, data in source.items()},
        "nativeReactNative": "0.79.6",
        "controlArtifact": 15949279405,
        "limitations": [
            "Fixed-width Text nodes mask intrinsic width behavior in these captured specimens",
            "Callback width approximates the internal longest-line width",
            "The replay does not run Yoga or model changed wrapping, ink placement, or latency",
            "The frozen release ceiling has no epsilon, while the current pinned helper does",
        ],
        "primaryHeightMeanAbsoluteErrorDp": {
            name: statistics.mean(abs(row[key] - row["nativeHeightDp"]) for row in primary)
            for name, key in (("control", "observedControlHeightDp"), ("pinnedReplay", "predictedHeightDp"),
                               ("referenceReleaseReplay", "predictedReferenceReleaseHeightDp"))
        },
        "cases": rows,
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
