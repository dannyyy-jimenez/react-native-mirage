#!/usr/bin/env python3
"""Compile exact typography callback data and native image comparisons."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fidelity"))
from compare import run

CASES = ("wrap", "line-height", "regular", "bold", "ligatures", "combining-marks",
         "arabic", "mixed-direction", "long-word", "no-font-padding")
UNSUPPORTED = {"arabic", "mixed-direction"}


def collect(log):
    events = {}
    profile = None
    for line in log.read_text().splitlines():
        if "MIRAGE_TYPE_PROFILE " in line:
            profile = json.JSONDecoder().raw_decode(line.partition("MIRAGE_TYPE_PROFILE ")[2])[0]
        elif "MIRAGE_TYPE " in line:
            record = json.JSONDecoder().raw_decode(line.partition("MIRAGE_TYPE ")[2])[0]
            events.setdefault(record["caseId"], {})[record["event"]] = record["payload"]
    return events, profile


def annotations(events):
    geometry = {"boundsDp": {}, "baselineDp": {}, "lines": {}}
    for index, case in enumerate(CASES):
        record = events.get(case, {})
        bounds = record.get("bounds")
        lines = record.get("lines", [])
        if "lines" in record:
            geometry["lines"][case] = [line["text"] for line in lines]
        if bounds:
            x = (20, 215)[index % 2] + bounds["x"]
            y = 116 + (index // 2) * 142 + bounds["y"]
            geometry["boundsDp"][case] = [x, y, x + bounds["width"], y + bounds["height"]]
            for line_id, line in enumerate(lines):
                geometry["baselineDp"][f"{case}/{line_id}"] = y + line["y"] + line["ascender"]
    return geometry


def regions():
    return [
        {"id": case, "kind": "content",
         "rectPx": [3 * value for value in (
             (20, 215)[index % 2], 116 + (index // 2) * 142, 167, 97,
         )]}
        for index, case in enumerate(CASES)
    ]


def dump(path, content):
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n")


def platform_report(captures, platform, output, scorer=None):
    sources = {"mirage": f"mirage-{platform}", platform: platform}
    target = output / platform
    target.mkdir(parents=True, exist_ok=True)
    provenance = {}
    measurements = {}
    for source, basename in sources.items():
        image, log = (captures / f"{basename}.{suffix}" for suffix in ("png", "log"))
        if not image.is_file():
            measurements[source] = {"status": "unmeasured", "reason": "Capture PNG unavailable."}
            continue
        events, profile = collect(log) if log.is_file() else ({}, None)
        measurements[source] = {
            "status": "captured", "png": os.path.relpath(image, target), "geometry": annotations(events),
        }
        if source == "mirage":
            measurements[source]["regions"] = {
                case: {"status": "unsupported", "reason": "General script shaping and bidi are unsupported."}
                for case in CASES if case in UNSUPPORTED
            }
        provenance[source] = {"profile": profile, "events": events}

    source_path = target / "captures.json"
    dump(source_path, {
        "schemaVersion": 1,
        "fixtures": [{"id": "same-font", "regions": regions(), "captures": measurements}],
    })
    run(source_path, target, scorer)
    dump(target / "text-callbacks.json", provenance)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    for platform in ("ios", "android"):
        platform_report(args.captures, platform, args.report)


if __name__ == "__main__":
    main()
