# SPDX-License-Identifier: MIT
"""Capture and compare default Fantom, the platform policy, and SkParagraph."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np

from report import platform_report
from compare import load_pixels, ssim, visual_comparison

MODES = {
    "a-default": {"MIRAGE_TEST_TEXT_POLICY": "0", "MIRAGE_TEST_SKPARAGRAPH": "0"},
    "b-policy": {"MIRAGE_TEST_TEXT_POLICY": "1", "MIRAGE_TEST_SKPARAGRAPH": "0"},
    "c-skparagraph": {"MIRAGE_TEST_TEXT_POLICY": "0", "MIRAGE_TEST_SKPARAGRAPH": "1"},
}
PROFILES = {
    "ios": "profiles/iphone-16-pro.json", "android": "profiles/android-15-reference.json",
}
PARAGRAPH = Path("fixtures/typography/paragraph")
PARAGRAPH_NATIVE = Path("artifacts/typography/paragraph")
CANONICAL = Path("artifacts/canonical/b594dcee")
FROZEN_M0 = Path("artifacts/iphone-16-pro.png")
WORKLOADS = {
    "device": ("device", "ios"),
    "same-font-ios": ("fixtures/typography", "ios"),
    "same-font-android": ("fixtures/typography", "android"),
    "custom-weights": ("fixtures/typography/custom-weights", "ios"),
    "paragraph-ios": (str(PARAGRAPH), "ios"),
    "paragraph-android": (str(PARAGRAPH), "android"),
}


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def messages(path, prefix):
    if path.is_file():
        for line in path.read_text().splitlines():
            if prefix in line:
                yield json.JSONDecoder().raw_decode(line.partition(prefix)[2])[0]


def settings(mode, workload=None, fonts=None):
    env = {
        "MIRAGE_PREVIEW_ENCODING": "fast", "MIRAGE_RENDER_MODE": "device",
        "MIRAGE_NATIVE_TIMING": "1", "MIRAGE_TEST_EXACT_FONT_WEIGHT": "0",
        **MODES[mode],
    }
    if workload:
        env.update({
            "MIRAGE_DEVICE_PROFILE": str(Path(PROFILES[WORKLOADS[workload][1]]).resolve()),
            "MIRAGE_PIXEL_DENSITY": "3",
            "MIRAGE_FLUSH_NATIVE_EVENTS": "0" if workload == "device" else "1",
        })
    if fonts and workload in fonts:
        env["MIRAGE_FONT_MANIFEST"] = str(fonts[workload])
    if workload == "custom-weights":
        env["MIRAGE_TEST_EXACT_FONT_WEIGHT"] = "1"
    return env


def command(argv, log, env, *, input=None, stdout=None):
    environment = {k: v for k, v in os.environ.items() if k not in (
        "MIRAGE_DEVICE_PROFILE", "MIRAGE_FONT_MANIFEST", "MIRAGE_PNG_LEVEL",
        "MIRAGE_PNG_FILTER", "MIRAGE_TEST_CENTER_FULL_FONT_METRICS", "MIRAGE_TEST_TEXT_PLATFORM",
        "MIRAGE_TEST_TEXT_SCALE", "MIRAGE_FLUSH_NATIVE_EVENTS",
    )}
    environment.update(env)
    with log.open("w") as stream:
        result = subprocess.run(argv, env=environment, text=True, input=input,
                                stdout=stdout if stdout is not None else stream,
                                stderr=stream, check=False)
    return result.returncode


def capture(target, mode, case, fonts):
    target.mkdir(parents=True)
    log = target / "capture.log"
    responses = target / "session.jsonl"
    with responses.open("w") as out:
        status = command(["scripts/render.sh", "--session", str(target), WORKLOADS[case][0]],
                         log, settings(mode, case, fonts),
                         input='{"id":"first"}\n{"id":"repeat"}\n', stdout=out)
    fallback = list(messages(log, "MIRAGE_SKPARAGRAPH "))
    row = {"diagnostics": fallback}
    png, repeated = target / "first.png", target / "repeat.png"
    if status or not png.is_file() or not repeated.is_file():
        return {**row, "status": "failed", "exitCode": status}
    ready, *captures = [json.loads(line) for line in responses.read_text().splitlines()]
    if ready["type"] != "ready" or [r["type"] for r in captures] != ["rendered", "rendered"]:
        return {**row, "status": "failed", "reason": "Incomplete persistent protocol responses."}
    encoder = ready.get("pngEncoding", {})
    if encoder.get("level") != 1 or encoder.get("filter") != "none":
        return {**row, "status": "failed", "reason": "Expected fast PNG encoding.", "encoder": encoder}
    image = load_pixels(png)
    a, b = digest(png), digest(repeated)
    return {**row, "status": "captured", "pngSha256": a, "repeatPngSha256": b,
            "encodedRepeatIdentical": a == b, "decodedRgbaSha256": sha256(image.tobytes()).hexdigest(),
            "pixelSize": list(image.shape[1::-1]), "encoder": encoder}


def image_metrics(reference, candidate):
    if reference.shape != candidate.shape:
        return {"status": "unmeasured", "reason": "Reference and render dimensions differ."}
    changed = np.any(reference != candidate, axis=2)
    return {"status": "measured", "ssim": ssim(reference, candidate),
            "changedPixelFraction": float(changed.mean())}


def metrics_against(candidate, native, output, name):
    if not native.is_file():
        return {"status": "unmeasured", "reason": "Native reference PNG unavailable."}
    score = image_metrics(load_pixels(native, normalize_srgb=True), load_pixels(candidate))
    score["referenceSha256"] = digest(native)
    if score["status"] == "measured":
        pair, heat, _ = visual_comparison(load_pixels(native, normalize_srgb=True), load_pixels(candidate), output, name)
        score.update({"sideBySide": pair, "heatmap": heat})
    return score


def events(path):
    grouped = {}
    for row in messages(path, "MIRAGE_PARAGRAPH "):
        grouped.setdefault(row["id"], {})[row["kind"]] = row["value"]
    return grouped


def geometry(record):
    lines = record.get("lines")
    return {
        "layout": record.get("layout"),
        "lineBreaks": None if lines is None else [line.get("text") for line in lines],
        "relativeBaselinesDp": None if lines is None else [
            line["y"] + line["ascender"] if "y" in line and "ascender" in line else None for line in lines
        ],
    }


def paragraph_reference(output, platform, mode):
    native = PARAGRAPH_NATIVE / f"{platform}.png"
    overall = metrics_against(output / "first.png", native, output, "native")
    document = json.loads((PARAGRAPH / "cases.json").read_text())
    offset = document["regionDp"]
    metadata = events(output / "capture.log")
    native_log = native.with_suffix(".log")
    expected = events(native_log)
    linux_pixels = load_pixels(output / "first.png")
    native_pixels = load_pixels(native, normalize_srgb=True) if overall["status"] == "measured" else None
    rows = []
    scripts = {"arabic-shaping", "hebrew", "mixed-french-arabic", "mixed-holdout"}
    for case in document["cases"]:
        x, y = 3 * (case["x"] + offset["x"]), 3 * (case["y"] + offset["y"])
        width, height = 3 * offset["width"], 3 * offset["height"]
        name = case["id"]
        before, after = geometry(expected.get(name, {})), geometry(metadata.get(name, {}))
        if native_pixels is None:
            comparison = {"status": "unmeasured", "reason": overall["reason"]}
        elif mode != "c-skparagraph" and name in scripts:
            comparison = {"status": "unsupported", "reason": "Fantom lacks general bidi and shaping for this case."}
        else:
            box = np.s_[y:y+height, x:x+width]
            comparison = image_metrics(native_pixels[box], linux_pixels[box])
        rows.append({"case": name, "rectPx": [x, y, width, height], "comparison": comparison,
                     "nativeGeometry": before, "mirageGeometry": after,
                     "lineBreaksEqual": None if before["lineBreaks"] is None or after["lineBreaks"] is None
                     else before["lineBreaks"] == after["lineBreaks"]})
    return {"reference": overall, "referenceLogSha256": digest(native_log) if native_log.is_file() else None,
            "cases": rows}


def timings(out, fonts):
    reference = json.loads(Path("benchmarks/persistent-device.json").read_text())
    base = next(row for row in reference["scenarios"]
                if "MIRAGE_PIXEL_DENSITY=3" in row["argv"] and row["argv"][-1] == "release")
    scenarios = []
    for workload in ("device", "custom-weights", "paragraph-ios", "paragraph-android"):
        for mode in MODES:
            argv = base["argv"].copy()
            argv[argv.index("{output}") + 1] = WORKLOADS[workload][0]
            environment = {**settings(mode, workload, fonts), "MIRAGE_SESSION_PHASES": "1", "MIRAGE_RSS_INTERVAL": "10"}
            # Remove baseline argv values that would override profile-specific values.
            argv = [entry for entry in argv[3:] if entry.split("=", 1)[0] not in environment]
            options = [f"{key}={value}" for key, value in environment.items()]
            scenarios.append({
                **base, "name": f"{workload} 3x {mode}", "workload": workload, "mode": mode,
                "argv": ["env", "-u", "MIRAGE_PNG_LEVEL", "-u", "MIRAGE_PNG_FILTER", *options, *argv],
                "buildConfiguration": "Same SkParagraph-capable Release artifact for all variants; paired fast previews.",
            })
    config = out / "timing-config.json"
    write(config, {"scenarios": scenarios})
    result = out / "timing-results.json"
    status = command(["node", "benchmarks/run.mjs", str(config), str(result)], out / "timing.log", {})
    if result.is_file():
        raw = json.loads(result.read_text())
        phases = ("session_host_to_png", "session_frame_round_trip", "sync_render_and_mount",
                  "native_cpu_rasterization", "native_png_encoding", "png_encode_and_write")
        rows = []
        for row in raw["results"]:
            summary = {key: row[key] for key in ("attempted", "passed", "failed", "peakRssKiB")}
            summary["workload"] = row["scenario"]["workload"]
            summary["mode"] = row["scenario"]["mode"]
            summary["phasesMs"] = {phase: row["phasesMs"].get(phase) for phase in phases}
            summary["encodedPngHashes"] = sorted({
                sample["pngSha256"] for sample in row["samples"] if sample["pngSha256"] is not None
            })
            rows.append(summary)
        write(out / "timing-summary.json", {"hardware": raw["hardware"], "rows": rows})
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("lato_manifest", type=Path)
    parser.add_argument("paragraph_manifest", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    fonts = {"custom-weights": args.lato_manifest.resolve(),
             "paragraph-ios": args.paragraph_manifest.resolve(),
             "paragraph-android": args.paragraph_manifest.resolve()}
    for name, manifest in set((name.split("-")[0], path) for name, path in fonts.items()):
        shutil.copyfile(manifest, output / f"{name}-font-manifest.json")
    summary = {
        "schemaVersion": 1, "modes": MODES, "encoding": "fast", "shapeTime": "unmeasured",
        "shapingCache": "unmeasured", "canonicalMergerRuntime": "b594dcee7147fc1c8d4dd6c85f3877bcac2904ef",
        "mirageRevision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "frozenMilestone0Revision": "b4e36efc19a6c5447d506617102dcbc78d112cb2",
        "frozenMilestone0DeviceSha256": digest(FROZEN_M0),
        "canonicalReportSha256": digest(CANONICAL / "report.html"),
        "canonicalFastSummarySha256": digest(CANONICAL / "fast-preview-summary.json"), "captures": {},
    }
    failed = False
    for mode in MODES:
        directory = output / mode
        directory.mkdir()
        captures = {}
        for workload in WORKLOADS:
            result = capture(directory / workload, mode, workload, fonts)
            captures[workload] = result
            failed |= not result.get("encodedRepeatIdentical", False)
        summary["captures"][mode] = captures
        active = any(
            event.get("status") == "active" for row in captures.values() for event in row["diagnostics"]
        )
        captures["skparagraphActive"] = active
        failed |= active != (mode == "c-skparagraph")
        frozen = [sys.executable, "benchmarks/fidelity/integrated.py", str(directory / "frozen")]
        if mode == "a-default":
            frozen.append("--verify-encoding-only")
        captures["frozenExitCode"] = command(frozen, directory / "frozen.log", settings(mode))
        failed |= captures["frozenExitCode"] != 0
        if captures["device"]["status"] == "captured":
            device = directory / "device"
            captures["device"]["milestone0"] = metrics_against(device / "first.png", FROZEN_M0, device, "milestone-zero")

        same_font = directory / "same-font-inputs"
        same_font.mkdir()
        for platform in PROFILES:
            for suffix in ("png", "log"):
                reference = Path(f"artifacts/typography/{platform}.{suffix}")
                if reference.is_file():
                    shutil.copyfile(reference, same_font / reference.name)
            case = f"same-font-{platform}"
            if captures[case]["status"] == "captured":
                for part, suffix in (("first.png", "png"), ("capture.log", "log")):
                    shutil.copyfile(directory / case / part, same_font / f"mirage-{platform}.{suffix}")
            platform_report(same_font, platform, directory / "same-font-native")
            case = f"paragraph-{platform}"
            if captures[case]["status"] == "captured":
                write(directory / case / "native-comparison.json", paragraph_reference(directory / case, platform, mode))
        write(output / "capture-summary.json", summary)
    summary["timingExitCode"] = timings(output, fonts)
    failed |= summary["timingExitCode"] != 0
    write(output / "capture-summary.json", summary)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
