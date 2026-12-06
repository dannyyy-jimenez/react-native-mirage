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
from compare import load_pixels, lpips_scorer, ssim, visual_comparison
from custom_weights import CASES as LATO_CASES, callback_rows as lato_callbacks, crop as lato_crop
from skparagraph_report import render_index

MODES = {
    "a-default": {"MIRAGE_TEST_TEXT_POLICY": "0", "MIRAGE_TEST_SKPARAGRAPH": "0"},
    "b-policy": {"MIRAGE_TEST_TEXT_POLICY": "1", "MIRAGE_TEST_SKPARAGRAPH": "0"},
    "c-skparagraph": {"MIRAGE_TEST_TEXT_POLICY": "0", "MIRAGE_TEST_SKPARAGRAPH": "1"},
}
RESEARCH_VARIANTS = {
    "android-padding": {"MIRAGE_TEST_SKPARAGRAPH_ANDROID_PADDING": "1"},
    "font-leading": {"MIRAGE_TEST_SKPARAGRAPH_NO_FONT_LEADING": "1"},
    "ios-width": {"MIRAGE_TEST_SKPARAGRAPH_IOS_WIDTH": "1"},
    "hybrid": {"MIRAGE_TEST_SKPARAGRAPH_ROUTE": "complex"},
    "registered-font-route": {"MIRAGE_TEST_SKPARAGRAPH_ROUTE": "complex-or-explicit-font"},
    "integrated": {
        "MIRAGE_TEST_SKPARAGRAPH_ANDROID_PADDING": "1",
        "MIRAGE_TEST_SKPARAGRAPH_NO_FONT_LEADING": "1",
        "MIRAGE_TEST_SKPARAGRAPH_ROUTE": "complex-or-explicit-font",
    },
}
RESEARCH_DIAGNOSTICS = {
    "android-padding": {"android-first-last-font-padding"},
    "font-leading": {"font-ascent-descent-height"},
    "ios-width": {"ios-width-policy"},
    "hybrid": {"legacy-simple-text"},
    "registered-font-route": {"explicit-registered-font", "legacy-simple-text"},
    "integrated": {"explicit-registered-font", "legacy-simple-text",
                   "android-first-last-font-padding", "font-ascent-descent-height"},
}
RESEARCH_FLAG_DEFAULTS = {
    name: "0" for flags in RESEARCH_VARIANTS.values() for name in flags
}


def comparison_class(mode):
    if mode in ("a-default", "c-skparagraph"):
        return "control"
    if mode in ("integrated", "production"):
        return "acceptance-candidate"
    return "exploratory"


def uses_paragraph(mode):
    return MODES[mode]["MIRAGE_TEST_SKPARAGRAPH"] == "1"


PROFILES = {
    "ios": "profiles/iphone-16-pro.json", "android": "profiles/android-15-reference.json",
}
PARAGRAPH = Path("fixtures/typography/paragraph")
PARAGRAPH_NATIVE = Path(os.environ.get("MIRAGE_PARAGRAPH_REFERENCE_ROOT", "artifacts/typography/paragraph-native"))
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
                try:
                    value, _ = json.JSONDecoder().raw_decode(line.partition(prefix)[2].lstrip())
                except json.JSONDecodeError:
                    # Metro can repeat source in a stack trace or code frame.
                    continue
                if isinstance(value, dict):
                    yield value


def settings(mode, workload=None, fonts=None):
    env = {
        "MIRAGE_PREVIEW_ENCODING": "fast", "MIRAGE_RENDER_MODE": "device",
        "MIRAGE_NATIVE_TIMING": "1", "MIRAGE_TEST_EXACT_FONT_WEIGHT": "0", "MIRAGE_TEST_SKPARAGRAPH_TRACE": "0",
        "MIRAGE_TEST_IMAGE_PIXEL_COVERAGE": "0",
        "MIRAGE_TEST_GROUP_ROUNDED_CLIP": "0",
        **RESEARCH_FLAG_DEFAULTS,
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
    if workload == "custom-weights" and mode == "b-policy":
        env["MIRAGE_TEST_EXACT_FONT_WEIGHT"] = "1"
    return env


def command(argv, log, env, *, input=None, stdout=None, timeout=None):
    environment = {k: v for k, v in os.environ.items() if k not in (
        "MIRAGE_DEVICE_PROFILE", "MIRAGE_FONT_MANIFEST", "MIRAGE_PNG_LEVEL",
        "MIRAGE_PNG_FILTER", "MIRAGE_TEST_CENTER_FULL_FONT_METRICS", "MIRAGE_TEST_TEXT_PLATFORM",
        "MIRAGE_TEST_TEXT_SCALE", "MIRAGE_FLUSH_NATIVE_EVENTS",
    )}
    environment.update(env)
    with log.open("w") as stream:
        try:
            result = subprocess.run(argv, env=environment, text=True, input=input, timeout=timeout,
                                    stdout=stdout if stdout is not None else stream, stderr=stream, check=False)
        except subprocess.TimeoutExpired:
            stream.write(f"Capture wrapper did not exit within {timeout} seconds.\n")
            return 124
    return result.returncode


def capture(target, mode, case, fonts, *, trace=False):
    target.mkdir(parents=True)
    log = target / "capture.log"
    responses = target / "session.jsonl"
    environment = settings(mode, case, fonts)
    # Leave time for the existing native session timeout to stop its process group and clean up.
    environment["MIRAGE_TIMEOUT"] = "90s"
    if trace:
        environment.update(MIRAGE_TEST_SKPARAGRAPH_TRACE="1", MIRAGE_NATIVE_TIMING="0")
    with responses.open("w") as out:
        status = command(["scripts/render.sh", "--session", str(target), WORKLOADS[case][0]],
                         log, environment,
                         input='{"id":"first"}\n{"id":"repeat"}\n', stdout=out, timeout=110)
    fallback = list(messages(log, "MIRAGE_SKPARAGRAPH "))
    row = {"diagnostics": fallback, "configuration": {
        "environment": environment,
        "profileSha256": digest(Path(environment["MIRAGE_DEVICE_PROFILE"])),
        "fontManifestSha256": digest(Path(environment["MIRAGE_FONT_MANIFEST"])) if "MIRAGE_FONT_MANIFEST" in environment else None,
    }}
    png, repeated = target / "first.png", target / "repeat.png"
    if status or not png.is_file() or not repeated.is_file():
        return {**row, "status": "failed", "exitCode": status,
                "reason": "Session timeout. See capture.log and session.jsonl." if status == 124
                else "Session failed or did not publish both PNGs. See capture.log and session.jsonl."}
    try:
        ready, *captures = [json.loads(line) for line in responses.read_text().splitlines() if line.strip()]
    except ValueError as error:
        return {**row, "status": "failed", "reason": f"Missing or invalid persistent response: {error}"}
    if ready.get("type") != "ready" or [r.get("type") for r in captures] != ["rendered", "rendered"]:
        return {**row, "status": "failed", "reason": "Incomplete persistent protocol responses."}
    encoder = ready.get("pngEncoding", {})
    if encoder.get("level") != 1 or encoder.get("filter") != "none":
        return {**row, "status": "failed", "reason": "Expected fast PNG encoding.", "encoder": encoder}
    image = load_pixels(png)
    a, b = digest(png), digest(repeated)
    return {**row, "status": "captured", "pngSha256": a, "repeatPngSha256": b,
            "encodedRepeatIdentical": a == b, "decodedRgbaSha256": sha256(image.tobytes()).hexdigest(),
            "pixelSize": list(image.shape[1::-1]), "encoder": encoder}


def image_metrics(reference, candidate, scorer=None):
    if reference.shape != candidate.shape:
        return {"status": "unmeasured", "reason": "Reference and render dimensions differ."}
    changed = np.any(reference != candidate, axis=2)
    lpips = {"status": "unmeasured", "reason": "CPU LPIPS disabled for this comparison."}
    if scorer and min(reference.shape[:2]) >= 32:
        lpips = {"status": "measured", "value": scorer(reference, candidate)}
    elif scorer:
        lpips = {"status": "unmeasured", "reason": "LPIPS needs both dimensions at least 32 pixels."}
    return {"status": "measured", "ssim": ssim(reference, candidate),
            "changedPixelFraction": float(changed.mean()), "lpips": lpips}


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
        if row.get("kind") in {"layout", "lines"} and isinstance(row.get("id"), str) and "value" in row:
            grouped.setdefault(row["id"], {})[row["kind"]] = row["value"]
    return grouped


def geometry(record):
    lines = record.get("lines")
    return {
        "layout": record.get("layout"),
        "lineCount": None if lines is None else len(lines),
        "lineBreaks": None if lines is None else [line.get("text") for line in lines],
        "relativeBaselinesDp": None if lines is None else [
            line["y"] + line["ascender"] if "y" in line and "ascender" in line else None for line in lines
        ],
    }


def compare_geometry(reference, candidate):
    before, after = reference["lineBreaks"], candidate["lineBreaks"]
    measured = before is not None and after is not None and all(isinstance(line, str) for line in [*before, *after])
    result = {
        "lineBreaksEqual": before == after if measured else None,
        "lineCountDelta": candidate["lineCount"] - reference["lineCount"]
        if candidate["lineCount"] is not None and reference["lineCount"] is not None else None,
        "baselineDeviation": {"status": "unmeasured", "reason": "Missing line metrics or unmatched text line breaks."},
    }
    if measured and before and before == after:
        prior, current = reference["relativeBaselinesDp"], candidate["relativeBaselinesDp"]
        if all(value is not None for value in [*prior, *current]):
            deltas = [b - a for a, b in zip(prior, current)]
            result["baselineDeviation"] = {"status": "measured", "signedDp": deltas,
                                            "maxAbsoluteDp": max(map(abs, deltas))}
    return result


def ink_bounds(pixels):
    y, x = np.nonzero(np.any(pixels[:, :, :3] < 245, axis=2))
    if len(x) == 0:
        return None
    return [float(edge) / 3 for edge in (x.min(), y.min(), x.max() + 1, y.max() + 1)]


def ink_comparison(reference, candidate):
    before, after = ink_bounds(reference), ink_bounds(candidate)
    result = {"nativeBoundsDp": before, "mirageBoundsDp": after}
    if before is None or after is None:
        return {**result, "status": "unmeasured", "reason": "At least one crop has no ink under the fixed threshold."}
    return {**result, "status": "measured", "signedEdgeDeltaDp": [b - a for a, b in zip(before, after)]}


def stage_paragraph_reference(output, platform, font_manifest):
    alternate = os.environ.get("MIRAGE_PARAGRAPH_ANDROID_REFERENCE_ROOT")
    root = Path(alternate) if platform == "android" and alternate else PARAGRAPH_NATIVE
    png, log = root / f"{platform}.png", root / f"{platform}.log"
    if not png.is_file() or not log.is_file():
        return {"status": "unmeasured", "reason": "Original native PNG or callback log unavailable."}
    metadata_paths = [root / f"{platform}-provenance.json", root / f"{platform}-capture-metadata.json"]
    metadata_path = next((path for path in metadata_paths if path.is_file()), None)
    if metadata_path is None:
        return {"status": "unmeasured", "reason": "Native capture provenance unavailable."}
    metadata = json.loads(metadata_path.read_text())
    fingerprint = digest(png)
    capture_metadata = metadata.get("capture", metadata)
    if capture_metadata.get("pngSha256") != fingerprint:
        return {"status": "unmeasured", "reason": "Native PNG SHA-256 does not match its provenance."}
    if capture_metadata.get("callbacksSha256", digest(log)) != digest(log):
        return {"status": "unmeasured", "reason": "Native callback SHA-256 does not match its provenance."}
    source_pins = metadata.get("sourceSha256", {})
    sources = (PARAGRAPH / "index.js", PARAGRAPH / "cases.json", Path("reference/typography/paragraph/App.js"))
    if any(source_pins[str(path)] != digest(path) for path in sources if str(path) in source_pins):
        return {"status": "unmeasured", "reason": "Native capture used different fixture source bytes."}
    profile = next(messages(log, "MIRAGE_PARAGRAPH_PROFILE "), {})
    staged_fonts = json.loads(font_manifest.read_text())["fonts"]
    captured_font_hashes = metadata.get("fontFilesSha256", {})
    if captured_font_hashes and any(captured_font_hashes.get(item["path"]) != item["sha256"] for item in staged_fonts):
        return {"status": "unmeasured", "reason": "Native and Linux font SHA-256 pins differ."}
    if (profile.get("platform") != platform or profile.get("density") != 3 or profile.get("fontScale") != 1
            or profile.get("fabric") is not True or set(profile.get("fonts", [])) != {item["family"] for item in staged_fonts}):
        return {"status": "unmeasured", "reason": "Native platform, density, Fabric or font profile differs."}
    if load_pixels(png).shape[:2] != (2622, 1206):
        return {"status": "unmeasured", "reason": "Native framebuffer dimensions differ from 1206×2622."}
    native_fonts = root / "font-manifest.json"
    if native_fonts.is_file():
        manifest = json.loads(native_fonts.read_text())
        pins = lambda entries: {(entry["family"], entry["sha256"]) for entry in entries}
        if pins(manifest["fonts"]) != pins(staged_fonts):
            return {"status": "unmeasured", "reason": "Native and Linux font SHA-256 pins differ."}
    target = output / "native"
    shutil.copyfile(png, target / f"paragraph-{platform}.png")
    shutil.copyfile(log, target / f"paragraph-{platform}.log")
    shutil.copyfile(metadata_path, target / f"paragraph-{platform}-provenance.json")
    return {"status": "captured", "pngSha256": fingerprint, "logSha256": digest(log), "profile": profile,
            "fixtureSourceShaVerified": all(str(path) in source_pins for path in sources)}


def paragraph_reference(output, platform, mode, native, scorer=None):
    native_png = native / f"paragraph-{platform}.png"
    overall = metrics_against(output / "first.png", native_png, output, "native")
    overall["scope"] = "full-frame diagnostic, including system chrome"
    document = json.loads((PARAGRAPH / "cases.json").read_text())
    offset = document["regionDp"]
    metadata = events(output / "capture.log")
    native_log = native_png.with_suffix(".log")
    expected = events(native_log)
    linux_pixels = load_pixels(output / "first.png")
    native_pixels = load_pixels(native_png, normalize_srgb=True) if overall["status"] == "measured" else None
    rows = []
    scripts = {"arabic-shaping", "hebrew", "mixed-french-arabic", "mixed-holdout"}
    for case in document["cases"]:
        x, y = 3 * (case["x"] + offset["x"]), 3 * (case["y"] + offset["y"])
        width, height = 3 * offset["width"], 3 * offset["height"]
        name = case["id"]
        before, after = geometry(expected.get(name, {})), geometry(metadata.get(name, {}))
        ink = {"status": "unmeasured", "reason": "Matched native crop unavailable."}
        if native_pixels is None:
            comparison = {"status": "unmeasured", "reason": overall["reason"]}
        else:
            box = np.s_[y:y+height, x:x+width]
            comparison = image_metrics(native_pixels[box], linux_pixels[box], scorer)
            pair, heat, _ = visual_comparison(native_pixels[box], linux_pixels[box], output, f"{name}-native")
            comparison.update({"sideBySide": pair, "heatmap": heat})
            ink = ink_comparison(native_pixels[box], linux_pixels[box])
        unsupported = not uses_paragraph(mode) and name in scripts
        rows.append({"case": name, "cohort": "holdout" if name.endswith("-holdout") else "primary",
                     "rectPx": [x, y, width, height], "comparison": comparison,
                     "rendererCoverage": "unsupported" if unsupported
                     else "experimental" if uses_paragraph(mode) else "baseline",
                     "coverageReason": "General shaping and bidi are unsupported in this mode." if unsupported else None,
                     "ink": ink,
                     "nativeGeometry": before, "mirageGeometry": after,
                     **compare_geometry(before, after)})
    return {"reference": overall, "referenceLogSha256": digest(native_log) if native_log.is_file() else None,
            "inkBoundsConvention": "Any RGB channel <245 in the fixed white crop. Left, top, exclusive right and bottom edges are relative to the crop and divided by 3 to report dp.",
            "cases": rows}


def custom_weight_reference(output, mode, native, scorer=None):
    native_png = native / "custom-weights.png"
    native_log = native_png.with_suffix(".log")
    overall = metrics_against(output / "first.png", native_png, output, "native")
    overall["scope"] = "Full-frame diagnostic. The native frame includes a direct-face column."
    candidate = load_pixels(output / "first.png")
    reference = load_pixels(native_png, normalize_srgb=True) if overall["status"] == "measured" else None
    before = lato_callbacks(native_log) if native_log.is_file() else {}
    after = lato_callbacks(output / "capture.log")
    rows = []
    for index, case in enumerate(LATO_CASES):
        family_key, direct_key = f"family-{case}", f"direct-{case}"
        family_geometry = geometry(before.get(family_key, {}))
        direct_geometry = geometry(before.get(direct_key, {}))
        mirage_geometry = geometry(after.get(family_key, {}))
        comparison = {"status": "unmeasured", "reason": overall.get("reason", "Matched native family crop unavailable.")}
        direct = {"status": "unmeasured", "reason": overall.get("reason", "Native direct-face crop unavailable.")}
        controls = {"status": "unmeasured", "reason": overall.get("reason", "Native reference unavailable.")}
        if reference is not None:
            crop = lato_crop(candidate, index)
            family = lato_crop(reference, index)
            exact = lato_crop(reference, index, left=20)
            comparison = image_metrics(family, crop, scorer)
            direct = image_metrics(exact, crop, scorer)
            controls = image_metrics(exact, family, scorer)
            for tag, expected, score in (("family", family, comparison), ("direct", exact, direct)):
                pair, heat, _ = visual_comparison(expected, crop, output, f"{case}-{tag}")
                score.update({"sideBySide": pair, "heatmap": heat})
        rows.append({
            "case": case, "cohort": "primary", "rendererCoverage": "experimental" if uses_paragraph(mode) else "baseline",
            "comparison": comparison, "nativeGeometry": family_geometry, "mirageGeometry": mirage_geometry,
            "exactFaceControl": {"comparison": direct, "nativeGeometry": direct_geometry,
                                 "nativeDirectVsFamily": controls,
                                 **compare_geometry(direct_geometry, mirage_geometry)},
            **compare_geometry(family_geometry, mirage_geometry),
        })
    return {"reference": overall, "referenceLogSha256": digest(native_log) if native_log.is_file() else None,
            "cropScope": "Compare the matching family column and the native direct-face column for each selected row.",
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
            argv = argv[1:]
            if argv[:2] == ["-u", "MIRAGE_DEVICE_PROFILE"]:
                argv = argv[2:]
            argv = [entry for entry in argv if entry.split("=", 1)[0] not in environment]
            options = [f"{key}={value}" for key, value in environment.items()]
            scenarios.append({
                **base, "name": f"{workload} 3x {mode}", "workload": workload, "mode": mode,
                "comparisonClass": comparison_class(mode),
                "argv": ["env", "-u", "MIRAGE_PNG_LEVEL", "-u", "MIRAGE_PNG_FILTER", *options, *argv],
                "controlledEnvironment": environment,
                "buildConfiguration": "Same SkParagraph-capable Release artifact for all variants; paired fast previews.",
            })
    config = out / "timing-config.json"
    write(config, {"scenarios": scenarios})
    result = out / "timing-results.json"
    status = command(["node", "benchmarks/run.mjs", str(config), str(result)], out / "timing.log", {})
    if result.is_file():
        raw = json.loads(result.read_text())
        phases = ("session_host_to_png", "session_frame_round_trip", "sync_render_and_mount", "native_skparagraph_layout",
                  "native_cpu_rasterization", "native_png_encoding", "png_encode_and_write",
                  "session_host_startup", "session_first_host_to_png", "session_retained_batch")
        rows = []
        for row in raw["results"]:
            summary = {key: row[key] for key in ("attempted", "passed", "failed", "peakRssKiB")}
            summary["workload"] = row["scenario"]["workload"]
            summary["mode"] = row["scenario"]["mode"]
            summary["comparisonClass"] = row["scenario"]["comparisonClass"]
            summary["phasesMs"] = {phase: row["phasesMs"].get(phase) for phase in phases}
            warm = [phase["durationMs"] for sample in row["samples"] if sample["status"] == "passed"
                    for phase in sample["phases"] if phase["phase"] == "session_retained_batch"]
            measured = (summary["phasesMs"].get("session_host_to_png") or {}).get("count", 0)
            summary["retainedRequestsPerSecond"] = measured * 1000 / sum(warm) if sum(warm) > 0 else None
            summary["encodedPngHashes"] = sorted({
                sample["pngSha256"] for sample in row["samples"] if sample["pngSha256"] is not None
            })
            for metric in ("tester_rss_kib", "metro_host_rss_kib"):
                per_process = []
                for sample in row["samples"]:
                    ordered = sorted((gauge for gauge in sample.get("gauges", []) if gauge["metric"] == metric),
                                     key=lambda gauge: gauge["afterRequest"])
                    if not ordered:
                        per_process.append({"invocation": sample["index"], "count": 0, "status": "unmeasured"})
                        continue
                    first, last = ordered[0], ordered[-1]
                    per_process.append({
                        "invocation": sample["index"], "count": len(ordered),
                        "status": "measured" if len(ordered) > 1 else "insufficient-samples",
                        "firstAfterRequest": first["afterRequest"], "lastAfterRequest": last["afterRequest"],
                        "firstKiB": first["value"], "lastKiB": last["value"],
                        "firstToLastDeltaKiB": last["value"] - first["value"] if len(ordered) > 1 else None,
                        "maxKiB": max(gauge["value"] for gauge in ordered),
                    })
                summary[metric] = {
                    "perProcess": per_process,
                    "maxKiB": max((sample["maxKiB"] for sample in per_process if "maxKiB" in sample), default=None),
                    "largestFirstToLastDeltaKiB": max((sample["firstToLastDeltaKiB"] for sample in per_process
                                                     if sample["status"] == "measured"), default=None),
                }
            rows.append(summary)
        write(out / "timing-summary.json", {
            "hardware": raw["hardware"], "rows": rows,
            "scope": "SkParagraph's line-layout span can overlap CPU paint for paint-side layout.",
            "pureShapingLatency": {"status": "unmeasured", "reason": "The layout span includes shaping and line layout."},
        })
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("lato_manifest", type=Path)
    parser.add_argument("paragraph_manifest", type=Path)
    parser.add_argument("--lpips", action="store_true")
    parser.add_argument("--production", action="store_true", help="Run the cumulative production candidate.")
    parser.add_argument("--research", action="store_true", help="Run the registered same-binary research modes.")
    args = parser.parse_args()
    if args.research:
        MODES.update({name: {**MODES["c-skparagraph"], **flags} for name, flags in RESEARCH_VARIANTS.items()})
        WORKLOADS["ios-width-control"] = ("fixtures/typography/ios-width", "ios")
    if args.production:
        MODES["integrated"] = {**MODES["c-skparagraph"], **RESEARCH_VARIANTS["integrated"]}
        MODES["production"] = {**MODES["integrated"], "MIRAGE_TEST_IMAGE_PIXEL_COVERAGE": "1"}
    scorer = lpips_scorer() if args.lpips else None
    output = args.output.resolve()
    fonts = {"custom-weights": args.lato_manifest.resolve(),
             "paragraph-ios": args.paragraph_manifest.resolve(),
             "paragraph-android": args.paragraph_manifest.resolve()}
    for name, manifest in set((name.split("-")[0], path) for name, path in fonts.items()):
        shutil.copyfile(manifest, output / f"{name}-font-manifest.json")
    native = output / "native"
    native.mkdir()
    references = {
        f"paragraph-{platform}": stage_paragraph_reference(output, platform, args.paragraph_manifest)
        for platform in PROFILES
    }
    for name, path in {
        "device": Path("artifacts/iphone-16-pro-native-ios27.png"), "milestone-zero-device": FROZEN_M0,
        "same-font-ios": Path("artifacts/typography/ios.png"),
        "same-font-android": Path("artifacts/typography/android.png"),
        "custom-weights": Path("artifacts/typography/custom-weights/ios.png"),
    }.items():
        if path.is_file():
            shutil.copyfile(path, native / f"{name}.png")
    lato_native_log = Path("artifacts/typography/custom-weights/ios.log")
    if lato_native_log.is_file():
        shutil.copyfile(lato_native_log, native / "custom-weights.log")
    summary = {
        "schemaVersion": 1, "modes": MODES,
        "comparisonClasses": {mode: comparison_class(mode) for mode in MODES}, "encoding": "fast", "shapeTime": "unmeasured",
        "shapingCache": {"status": "unmeasured"}, "canonicalMergerRuntime": "b594dcee7147fc1c8d4dd6c85f3877bcac2904ef",
        "mirageRevision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "frozenMilestone0Revision": "b4e36efc19a6c5447d506617102dcbc78d112cb2",
        "frozenMilestone0DeviceSha256": digest(FROZEN_M0),
        "canonicalReportSha256": digest(CANONICAL / "report.html"),
        "canonicalFastSummarySha256": digest(CANONICAL / "fast-preview-summary.json"), "captures": {},
        "paragraphReferences": references,
        "lpips": {"enabled": args.lpips, "scope": "Frozen native regions, same-font comparisons, and measured paragraph crops."},
    }
    failed = False
    for mode in MODES:
        print(f"Capturing {mode} ({comparison_class(mode)})", flush=True)
        directory = output / mode
        directory.mkdir()
        captures = {}
        for workload in WORKLOADS:
            if workload == "ios-width-control" and mode not in ("c-skparagraph", "ios-width"):
                continue
            result = capture(directory / workload, mode, workload, fonts)
            if workload == "ios-width-control":
                callbacks = list(messages(directory / workload / "capture.log", "MIRAGE_IOS_WIDTH "))
                result["callbacks"] = callbacks
                result["nativeReference"] = {"status": "unmeasured", "reason": "No matched native width-control capture."}
                failed |= not callbacks
            captures[workload] = result
            failed |= not result.get("encodedRepeatIdentical", False)
        summary["captures"][mode] = captures
        active = any(
            event.get("status") == "active" for row in captures.values() for event in row["diagnostics"]
        )
        captures["skparagraphActive"] = active
        failed |= active != uses_paragraph(mode)
        required = RESEARCH_DIAGNOSTICS.get(mode)
        if required is not None:
            observed = {event["reason"] for row in captures.values() if isinstance(row, dict)
                        for event in row.get("diagnostics", [])}
            missing = sorted(required - observed)
            captures["missingResearchDiagnostics"] = missing
            failed |= bool(missing)
        frozen = [sys.executable, "benchmarks/fidelity/integrated.py", str(directory / "frozen")]
        if mode == "a-default":
            frozen.append("--verify-encoding-only")
        if args.lpips:
            frozen.append("--lpips")
        captures["frozenExitCode"] = command(frozen, directory / "frozen.log", settings(mode))
        failed |= captures["frozenExitCode"] != 0
        captures["frozenDiagnostics"] = {
            str(log.relative_to(directory)): diagnostics
            for log in sorted((directory / "frozen").glob("*/captures/*.log"))
            if (diagnostics := list(messages(log, "MIRAGE_SKPARAGRAPH ")))
        }
        if captures["device"]["status"] == "captured":
            device = directory / "device"
            captures["device"]["milestone0"] = metrics_against(device / "first.png", FROZEN_M0, device, "milestone-zero")
        for name in ("device", "same-font-ios", "same-font-android"):
            if captures[name]["status"] == "captured":
                case_dir = directory / name
                captures[name]["native"] = metrics_against(case_dir / "first.png", native / f"{name}.png", case_dir, "native")
        if captures["custom-weights"]["status"] == "captured":
            case_dir = directory / "custom-weights"
            write(case_dir / "native-comparison.json", custom_weight_reference(case_dir, mode, native, scorer))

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
            platform_report(same_font, platform, directory / "same-font-native", scorer)
            case = f"paragraph-{platform}"
            if captures[case]["status"] == "captured":
                write(directory / case / "native-comparison.json",
                      paragraph_reference(directory / case, platform, mode, native, scorer))
        write(output / "capture-summary.json", summary)
    summary["timingExitCode"] = timings(output, fonts)
    failed |= summary["timingExitCode"] != 0
    probes = {}
    for platform in PROFILES:
        workload = f"paragraph-{platform}"
        target = output / "trace-only" / workload
        capture_result = capture(target, "c-skparagraph", workload, fonts, trace=True)
        rows = list(messages(target / "capture.log", "MIRAGE_SKPARAGRAPH_TRACE "))
        probes[platform] = {"status": "measured" if rows else "unmeasured", "capture": capture_result,
                            "shapeCache": [row for row in rows if row.get("kind") == "shape-cache"],
                            "glyphOriginExtents": [row for row in rows if row.get("kind") == "glyph-origin-extent"]}
    summary["shapingCache"] = {"status": "measured" if any(row["shapeCache"] for row in probes.values()) else "unmeasured",
                               "scope": "Trace-only thread deltas between painted paragraphs, excluded from latency.",
                               "glyphAdvances": "Unmeasured. The visitor reports glyph origins and eagerly creates blobs.",
                               "probes": probes}
    write(output / "capture-summary.json", summary)
    render_index(output, summary)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
