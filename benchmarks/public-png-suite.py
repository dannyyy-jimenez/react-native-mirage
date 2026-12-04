# SPDX-License-Identifier: MIT
"""Benchmark both PNG encoders on the pinned public fidelity sheets."""

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

from PIL import Image

SUITE_REVISION = "85e4f7b7e5a1458bb21e0373809d2d48d1a6a06b"
PATCH = "scripts/patches/fantom-native-png-experiment.patch"
SETTINGS = {"baseline": {}, "fast": {"MIRAGE_PNG_LEVEL": "1", "MIRAGE_PNG_FILTER": "none"}}
PHASES = ["session_host_to_png", "native_png_encoding", "native_cpu_rasterization"]


def pinned_file(repository, name):
    return subprocess.check_output(["git", "-C", str(repository), "show", f"{SUITE_REVISION}:{name}"])


def stage_suite(repository, staging):
    fixture_source = "fixtures/fidelity"
    profile = staging / "profile.json"
    profile.write_bytes(pinned_file(repository, "profiles/iphone-16-pro.json"))
    suite_data = pinned_file(repository, f"{fixture_source}/suite.json")
    suite = json.loads(suite_data)
    helper = staging / "benchmarks/fidelity/suite.py"
    helper.parent.mkdir(parents=True)
    helper.write_bytes(pinned_file(repository, "benchmarks/fidelity/suite.py"))
    definitions = runpy.run_path(str(helper))
    regions_by_sheet = {}
    destinations = {}
    phone = json.loads(profile.read_text())
    for index, sheet in enumerate(suite):
        label = sheet["id"]
        directory = staging / label
        directory.mkdir()
        for filename in ("Sheet.js", "asset.js"):
            (directory / filename).write_bytes(pinned_file(repository, f"{fixture_source}/{filename}"))
        (directory / "suite.json").write_bytes(suite_data)
        (directory / "index.js").write_text(
            "import * as React from 'react';\n"
            "import Sheet from './Sheet';\n"
            f"export default function Screen() {{ return <Sheet pageIndex={{{index}}} />; }}\n"
        )
        destinations[label] = directory
        regions_by_sheet[label] = [
            region for region in definitions["make_regions"](sheet["cases"], 3, phone)
            if region["kind"] == "content"
        ]
    if len(destinations) != 3 or len({case["id"] for cases in regions_by_sheet.values() for case in cases}) != 30:
        raise ValueError("Expected 30 distinct public case regions across three sheets")
    return profile, destinations, regions_by_sheet, definitions["UNSUPPORTED"]


def settings(profile, mode):
    return {
        "MIRAGE_DEVICE_PROFILE": str(profile), "MIRAGE_RENDER_MODE": "device", "MIRAGE_PIXEL_DENSITY": "3",
        "MIRAGE_PREVIEW_ENCODING": "baseline", "MIRAGE_NATIVE_TIMING": "1", "MIRAGE_RSS_INTERVAL": "10",
        **SETTINGS[mode],
    }


def run_matrix(output, profile, sheets, staging):
    scenarios = []
    for sheet, fixture in sheets.items():
        for mode in SETTINGS:
            env = [f"{key}={value}" for key, value in settings(profile, mode).items()]
            scenarios.append({
                "name": f"{sheet} at 3x ({mode})", "sheet": sheet, "encoder": mode,
                "argv": ["env", "-u", "MIRAGE_PNG_LEVEL", "-u", "MIRAGE_PNG_FILTER", *env,
                         "node", "benchmarks/session.cjs", "{output}", str(fixture), "35", "release"],
                "samples": 3, "concurrency": 1, "timeoutMs": 180000,
                "expectedOutput": "png", "expectedPngSize": [1206, 2622],
                "cacheState": "warm",
                "cacheDetails": "Three new sessions with one warmup and 35 timed persistent captures each; Metro and OS caches persist.",
                "buildConfiguration": "Verified Fantom Release native PNG experiment (Ubuntu Clang 14.0.0).",
                "requiredPhases": PHASES,
            })
    config = staging / "matrix.json"
    config.write_text(json.dumps({"scenarios": scenarios}) + "\n")
    report = output / "results.json"
    subprocess.run(["node", "benchmarks/run.mjs", str(config), str(report)], check=True)
    return json.loads(report.read_text())


def replay(output, fixture, profile, mode):
    environment = os.environ.copy()
    for key in ("MIRAGE_PNG_LEVEL", "MIRAGE_PNG_FILTER"):
        environment.pop(key, None)
    environment.update(settings(profile, mode))
    environment["MIRAGE_FANTOM_TESTER_DIR"] = os.environ["MIRAGE_FANTOM_RELEASE_DIR"]
    subprocess.run(
        ["scripts/render.sh", "--session", str(output), str(fixture)],
        input='{"id":"first"}\n{"id":"repeat"}\n', text=True,
        env=environment, stdout=subprocess.DEVNULL, check=True,
    )
    first, repeat = (output / f"{capture}.png" for capture in ("first", "repeat"))
    digest = sha256(first.read_bytes()).hexdigest()
    if sha256(repeat.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Repeated PNG bytes differ under {mode}")
    with Image.open(first) as image:
        if image.format != "PNG" or image.size != (1206, 2622):
            raise ValueError(f"Unexpected sheet format or size under {mode}")
        pixels = image.convert("RGBA")
    return pixels, digest, first.stat().st_size


def percentiles(values):
    ordered = sorted(values)
    return {f"p{x}": ordered[math.ceil(x * len(ordered) / 100) - 1] for x in (50, 95, 99)}


def compare(output, profile, sheets, regions, unsupported, report):
    results = {(row["scenario"]["sheet"], row["scenario"]["encoder"]): row for row in report["results"]}
    proof = []
    for sheet, fixture in sheets.items():
        metrics = {}
        captures = {}
        for mode in SETTINGS:
            row = results[sheet, mode]
            if row["passed"] != row["attempted"] or row["passed"] != 3:
                raise ValueError(f"Incomplete sessions for {sheet} {mode}")
            for phase in PHASES:
                if row["phasesMs"][phase]["count"] != 105:
                    raise ValueError(f"Incomplete phase {phase} on {sheet} {mode}")

            pixels, digest, size = replay(output / "png" / sheet / mode, fixture, profile, mode)
            if {sample["pngSha256"] for sample in row["samples"]} != {digest}:
                raise ValueError(f"Replay and measured encodes differ for {sheet} {mode}")
            rss = {}
            for metric in ("tester_rss_kib", "metro_host_rss_kib"):
                observations = [
                    gauge["value"] for sample in row["samples"] for gauge in sample["gauges"]
                    if gauge["metric"] == metric and gauge["afterRequest"] > 0
                ]
                if len(observations) != 12:
                    raise ValueError(f"Incomplete resident memory for {sheet} {mode} {metric}")
                rss[metric] = {"count": len(observations), **percentiles(observations)}
            metrics[mode] = {
                "pngBytes": size, "pngSha256": digest, "encodedRepeatsMatch": True,
                "decodedRgbaSha256": sha256(pixels.tobytes()).hexdigest(),
                "warmHostLatencyMs": row["phasesMs"]["session_host_to_png"],
                "nativePngEncodingMs": row["phasesMs"]["native_png_encoding"],
                "peakInvocationRssKiB": row["peakRssKiB"], "steadyRssKiB": rss,
            }
            captures[mode] = pixels

        if captures["baseline"].tobytes() != captures["fast"].tobytes():
            raise ValueError(f"Decoded sheet pixels differ for {sheet}")
        if metrics["baseline"]["pngSha256"] == metrics["fast"]["pngSha256"]:
            raise ValueError(f"Encoders produced identical PNG bytes for {sheet}; encoder mode unverified")
        cases = []
        for region in regions[sheet]:
            case = region["id"]
            left, top, width, height = region["rectPx"]
            right, bottom = left + width, top + height
            if not (0 <= left < right <= 1206 and 0 <= top < bottom <= 2622):
                raise ValueError(f"Invalid region bounds for {case}")
            box = (left, top, right, bottom)
            default = captures["baseline"].crop(box).tobytes()
            fast = captures["fast"].crop(box).tobytes()
            if default != fast:
                raise ValueError(f"Decoded region differs for {case}")
            cases.append({
                "case": case, "rectPx": region["rectPx"], "decodedPixelsEqual": True,
                "decodedRgbaSha256": sha256(default).hexdigest(),
                "rendererSupport": "unsupported" if case in unsupported else "represented",
                **({"limitation": unsupported[case]} if case in unsupported else {}),
            })
        proof.append({"sheet": sheet, "decodedPixelsEqual": True, "encoders": metrics, "cases": cases})
    return proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite_repository", type=Path, help="checkout with the pinned public suite commit")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    metadata = Path(os.environ["MIRAGE_FANTOM_RELEASE_DIR"]) / "build-metadata.txt"
    patch_digest = sha256(Path(PATCH).read_bytes()).hexdigest()
    if f"native_png_patch_sha256={patch_digest}\n" not in metadata.read_text():
        raise ValueError("Expected the verified native PNG experiment runtime")
    with tempfile.TemporaryDirectory(prefix="mirage-public-png-suite-") as root:
        profile, sheets, regions, unsupported = stage_suite(args.suite_repository, Path(root))
        report = run_matrix(output, profile, sheets, Path(root))
        proof = compare(output, profile, sheets, regions, unsupported, report)
    result = {
        "schemaVersion": 1, "publicSuiteRevision": SUITE_REVISION, "nativePatchSha256": patch_digest,
        "startedAt": report["startedAt"], "hardware": report["hardware"], "nodeVersion": report["nodeVersion"],
        "caseCount": sum(len(row["cases"]) for row in proof),
        "timedRequests": sum(row["phasesMs"]["session_host_to_png"]["count"] for row in report["results"]),
        "sheets": proof,
    }
    (output / "suite-proof.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
