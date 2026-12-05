#!/usr/bin/env python3
"""Render the entire frozen suite through retained Fantom and write an offline report."""

import argparse
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys

from compare import lpips_scorer
from parity_delta import run as compare

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "ios": ("fidelity-suite", "iphone-16-pro.json"),
    "android": ("fidelity-android", "android-15-reference.json"),
}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def capture(output, platform, source, profile, scorer):
    previous = ROOT / "artifacts" / source / "captures" / "captures.json"
    captures = output / platform / "captures"
    result = subprocess.run([
        sys.executable, str(Path(__file__).with_name("suite.py")), str(captures),
        "--persistent", "--profile", str(ROOT / "profiles" / profile),
    ], cwd=ROOT, check=False)
    latest = json.loads((captures / "captures.json").read_text())
    baseline = json.loads(previous.read_text())
    current = {fixture["id"]: fixture for fixture in latest["fixtures"]}
    for fixture in baseline["fixtures"]:
        fresh = current[fixture["id"]]
        if fixture["regions"] != fresh["regions"]:
            raise ValueError(f"Changed regions for {platform}/{fixture['id']}")
        native = fixture["captures"][platform]
        for name in ([native["png"], *native.get("repeats", [])] if native["status"] == "captured" else []):
            shutil.copyfile(previous.parent / name, captures / name)
        fixture["captures"]["mirage"] = fresh["captures"]["mirage"]
    candidate = captures / "captures.json"
    write_json(candidate, baseline)
    report = output / platform / "comparison"
    density = json.loads((ROOT / "profiles" / profile).read_text())["pixelDensity"]
    compare(previous, candidate, platform, report, scorer, density)
    if scorer is None:
        inherit_lpips(report / "results.json", previous.parent.parent / "comparison/results.json", platform)
    return result.returncode, report


def inherit_lpips(path, stored, platform):
    report = json.loads(path.read_text())
    baseline = json.loads(stored.read_text())
    previous = {
        (item["fixture"], item.get("region")): item
        for item in baseline["comparisons"]
        if item["referenceSource"] == platform and item["renderer"] == "mirage" and item["status"] == "measured"
    }
    carried = 0
    for row in report["rows"]:
        if row["previous"]["status"] != "measured":
            continue
        earlier = previous.get((row["fixture"], row["region"]))
        if not earlier or earlier["lpips"]["status"] != "measured":
            continue
        if abs(earlier["ssim"] - row["previous"]["ssim"]) > 1e-10:
            raise ValueError("Stored LPIPS evidence does not match the frozen comparison")
        inherited = dict(earlier["lpips"], provenance="Frozen hosted CPU LPIPS")
        row["previous"]["lpips"] = inherited
        capture = report["captures"][row["fixture"]]
        if (row["updated"]["status"] == "measured" and
                capture["previous"]["pixelHash"] == capture["updated"]["pixelHash"]):
            row["updated"]["lpips"] = inherited
            row["lpipsDelta"] = 0
            carried += 1
    report["currentLpipsInheritedFromIdenticalPixels"] = carried
    write_json(path, report)


def make_html(output, paths, benchmark_directory=None):
    reports = {}
    for platform, path in paths.items():
        report = json.loads((path / "results.json").read_text())
        for row in report["rows"]:
            for key in ("comparison", "overlay"):
                if key in row:
                    row[key + "Image"] = base64.b64encode((path / row[key]).read_bytes()).decode()
        reports[platform] = report
    if benchmark_directory:
        reports["provenance"] = json.loads((benchmark_directory / "canonical-environment.json").read_text())
        reports["performance"] = []
        for filename in ("benchmark-results", "persistent-device", "fast-preview", "persistent-lifecycle", "persistent-pool"):
            data = json.loads((benchmark_directory / f"{filename}.json").read_text())
            for row in data["results"]:
                reports["performance"].append({
                    "scenario": row["scenario"]["name"],
                    "passed": row["passed"], "failed": row["failed"],
                    "latency": row["phasesMs"].get("session_host_to_png") or row.get("wallMs"),
                    "peakRssKiB": row.get("peakRssKiB"),
                    "throughput": row.get("successfulInvocationsPerSecond"),
                })
        reports["milestoneZero"] = [
            row for row in json.loads((benchmark_directory / "milestone-zero-comparison/results.json").read_text())["comparisons"]
            if row["referenceSource"] == "fantom" and row["renderer"] == "mirage"
        ]
    html = Path(__file__).with_name("integrated.html").read_text()
    payload = json.dumps(reports, separators=(",", ":")).replace("<", "\\u003c")
    (output / "report.html").write_text(html.replace("/* MIRAGE_REPORT_DATA */", payload, 1))


def verify_encoding_only(paths):
    for platform, path in paths.items():
        report = json.loads((path / "results.json").read_text())
        for name, capture in report["captures"].items():
            previous, updated = capture["previous"], capture["updated"]
            if (previous["status"] != "captured" or updated["status"] != "captured" or
                    previous["pixelHash"] != updated["pixelHash"] or
                    updated["determinism"]["identical"] is not True):
                raise ValueError(f"Decoded pixels or repeatability changed for {platform}/{name}")
        for row in report["rows"]:
            before, after = row["previous"], row["updated"]
            if before["status"] != after["status"] or before.get("geometry") != after.get("geometry"):
                raise ValueError(f"Coverage or reported geometry changed for {platform}/{row['region']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--benchmark-directory", type=Path)
    parser.add_argument("--lpips", action="store_true")
    parser.add_argument("--verify-encoding-only", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    scorer = lpips_scorer() if args.lpips else None
    runs = {platform: capture(output, platform, *source, scorer) for platform, source in SOURCES.items()}
    paths = {platform: report for platform, (_, report) in runs.items()}
    make_html(output, paths, args.benchmark_directory)
    if args.verify_encoding_only:
        verify_encoding_only(paths)
    return int(any(status for status, _ in runs.values()))


if __name__ == "__main__":
    raise SystemExit(main())
