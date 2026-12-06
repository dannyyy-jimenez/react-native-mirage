#!/usr/bin/env python3
"""Render and score independent opt-in raster policies against frozen public iOS controls."""

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess

import numpy as np

from compare import load_pixels, lpips_scorer, pixel_hash, visual_comparison
from raster_probe import compare_swatch


ROOT = Path(__file__).resolve().parents[2]
FLAGS = ("MIRAGE_TEST_GROUP_ROUNDED_CLIP", "MIRAGE_TEST_IMAGE_PIXEL_COVERAGE")
MODES = {"control": (0, 0), "group-clip": (1, 0), "image-coverage": (0, 1), "combined": (1, 1)}
SUITES = ("raster", "raster-expanded")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def variant_env(flags):
    return dict(os.environ, **dict(zip(FLAGS, map(str, flags), strict=True)),
                MIRAGE_RENDER_MODE="device",
                MIRAGE_DEVICE_PROFILE=str(ROOT / "profiles/iphone-16-pro.json"),
                MIRAGE_PIXEL_DENSITY="3", MIRAGE_PREVIEW_ENCODING="fast")


def frozen_hypotheses(reference_path, control_path, fixture_path):
    sources = {"native": reference_path, "control": control_path}
    frames = {mode: load_pixels(path, normalize_srgb=True) for mode, path in sources.items()}
    fixture = json.loads(fixture_path.read_text())
    density = fixture["deviceScale"]
    crops = {case["id"]: np.s_[y:y+h, x:x+w]
             for case in fixture["cases"]
             for x, y, w, h in [[round(value * density) for value in case["rectDp"]]]}
    # These geometry labels come from the frozen raster-expanded fixture.
    # Its rounded clipping child begins 16 + 22 dp from the swatch's left.
    left = (16 + 22) * density
    clip = {}
    for mode, pixels in frames.items():
        transparent = pixels[crops["rounded-clip-transparent"]][:, left:]
        opaque = pixels[crops["rounded-clip-background"]][:, left:]
        delta = np.max(np.abs(transparent.astype(np.int16) - opaque), axis=2)
        clip[mode] = {"changedPixelCount": int(np.count_nonzero(delta)),
                      "maxChannelDifference": int(delta.max())}
    region = crops["contain-magnified"]
    native, control = frames["native"][region], frames["control"][region]
    delta = np.max(np.abs(native.astype(np.int16) - control), axis=2)
    pixels_above_five = np.count_nonzero(delta > 5, axis=0)
    columns = np.flatnonzero(pixels_above_five)
    return {
        "scope": "Frozen public raster-expanded source observations",
        "inputHashes": {mode: sha(path) for mode, path in sources.items()},
        "fixtureSha256": sha(fixture_path),
        "groupedClip": {"childSideComparisonStartPx": left,
                        "transparentVsOpaqueBySource": clip},
        "containMagnified": {"thresholdExclusiveChannelValues": 5,
                             "columnsPx": [int(column) for column in columns],
                             "pixelsPerColumn": [int(pixels_above_five[column]) for column in columns],
                             "maxChannelDifference": int(delta.max())},
        "shadowElevation": {"status": "unmeasured", "reason": "No matched frozen reference"},
    }


def check_runtime(runtime):
    tester = runtime / "fantom_tester"
    binary = tester.read_bytes()
    if any(flag.encode() not in binary for flag in FLAGS):
        raise ValueError("Staged tester lacks the opt-in raster policy patch")
    return {"testerSha256": sha(tester), "metadata": (runtime / "build-metadata.txt").read_text()}


def render_suite(suite, output, scorer):
    fixture = ROOT / "fixtures" / suite
    frozen = ROOT / "artifacts" / f"native-{suite}"
    native_path = frozen / "ios-rn088.png"
    provenance = json.loads((frozen / "provenance.json").read_text())
    recorded = json.loads((frozen / "results.json").read_text())
    if sha(native_path) != recorded["sources"]["ios-rn088"]["sha256"]:
        raise ValueError(f"Frozen capture mismatch for {suite}")
    for name, digest in provenance["fixtureSha256"].items():
        source = fixture / name
        if source.is_file() and sha(source) != digest:
            raise ValueError(f"Changed fixture input {suite}/{name}")
    native_079_path = frozen / "ios-rn079.png"
    if sha(native_079_path) != recorded["sources"]["ios-rn079"]["sha256"]:
        raise ValueError(f"Frozen RN 0.79 capture mismatch for {suite}")
    reference = load_pixels(native_path, normalize_srgb=True)
    reference_079 = load_pixels(native_079_path, normalize_srgb=True)
    layout = json.loads((fixture / "cases.json").read_text())
    scale = layout["deviceScale"]
    background = [*bytes.fromhex(layout["background"][1:]), 255]
    target = output / suite
    target.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(native_path, target / "native.png")
    shutil.copyfile(native_079_path, target / "native-rn079.png")
    variants, images = {}, {}
    for mode, flags in MODES.items():
        variants[mode] = {"flags": dict(zip(FLAGS, flags, strict=True))}
        paths = [target / f"{mode}{suffix}.png" for suffix in ("", "-repeat")]
        for path in paths:
            with path.with_suffix(".log").open("w") as log:
                result = subprocess.run(["scripts/render.sh", str(path), str(fixture)],
                                        cwd=ROOT, env=variant_env(flags), stdout=log,
                                        stderr=subprocess.STDOUT, check=False)
            if result.returncode:
                variants[mode].update(status="failed", exitCode=result.returncode, log=log.name)
                break
        else:
            pixels, repeat = (load_pixels(path) for path in paths)
            if pixels.shape != reference.shape:
                raise ValueError(f"Dimensions changed for {suite}/{mode}")
            variants[mode].update(status="captured", pngSha256=sha(paths[0]),
                                  pixelHash=pixel_hash(pixels),
                                  repeatEncodesIdentical=sha(paths[0]) == sha(paths[1]),
                                  repeatPixelsIdentical=np.array_equal(pixels, repeat))
            images[mode] = load_pixels(paths[0], normalize_srgb=True)
            variants[mode]["fullScreen"] = compare_swatch(reference, images[mode], background)
            variants[mode]["native079FullScreen"] = compare_swatch(reference_079, images[mode], background)
            if scorer:
                variants[mode]["fullScreen"]["lpips"] = scorer(reference, images[mode])
    rows = []
    for case in layout["cases"]:
        name = case["id"]
        x, y, w, h = (v * scale for v in case["rectDp"])
        crop = np.s_[y:y+h, x:x+w]
        group_target = name in {"rounded-clip", "rounded-clip-background"}
        image_target = name in {"contain-magnified", "contain-minified"}
        for mode in MODES:
            row = {"case": name, "mode": mode, "holdout": not (group_target or image_target)}
            if mode not in images:
                rows.append(dict(row, status="failed", reason="See variant capture log"))
                continue
            region = images[mode][crop]
            row.update(status="measured", **compare_swatch(reference[crop], region, background))
            row["native079"] = compare_swatch(reference_079[crop], region, background)
            if scorer:
                row["lpips"] = scorer(reference[crop], region)
            if "control" in images:
                base = images["control"][crop]
                row["changedVsControl"] = int(np.count_nonzero(np.any(base != region, axis=2)))
                row["ssimDelta"] = row["ssim"] - compare_swatch(reference[crop], base, background)["ssim"]
            if group_target or image_target:
                row["sideBySide"], row["heatmap"], _ = visual_comparison(
                    reference[crop], region, target, f"{name}-{mode}")
            rows.append(row)
    return {"source": provenance, "referenceSha256": sha(native_path),
            "secondaryReference":{"reactNative":"0.79","sha256":sha(native_079_path),"lpips":"unmeasured"},
            "archivedControlPixelHash": recorded["sources"]["mirage-main"]["decodedPixelHash"],
            "variants": variants, "cases": rows, "expectedCaseCountPerMode": len(layout["cases"])}


def benchmark(output):
    run = json.loads((ROOT / "benchmarks/persistent-device.json").read_text())
    base = next(item for item in run["scenarios"] if item["argv"][-1] == "release" and
                "MIRAGE_PIXEL_DENSITY=3" in item["argv"])
    scenarios = []
    for workload in ("device", "fixtures/raster-expanded"):
        for mode, flags in MODES.items():
            argv = [workload if part == "device" else part for part in base["argv"]]
            flags_env = [f"{flag}={value}" for flag, value in zip(FLAGS, flags, strict=True)]
            scenarios.append(dict(base, name=f"{workload}, 3x fast Release, {mode}",
                                  argv=["env", *flags_env, *argv]))
    config = output / "timing-config.json"
    config.write_text(json.dumps({"scenarios": scenarios}, indent=2) + "\n")
    subprocess.run(["node", "benchmarks/run.mjs", str(config), str(output / "timings.json")],
                   cwd=ROOT, env=dict(os.environ, MIRAGE_PREVIEW_ENCODING="fast"), check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--frozen-only", action="store_true")
    parser.add_argument("--lpips", action="store_true")
    parser.add_argument("--timings", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    frozen = ROOT / "artifacts/native-raster-expanded"
    fixture = ROOT / "fixtures/raster-expanded/cases.json"
    if args.frozen_only:
        controls = frozen_hypotheses(frozen / "ios-rn088.png", frozen / "mirage-main.png", fixture)
        (output / "frozen-controls.json").write_text(json.dumps(controls, indent=2) + "\n")
        return 0
    if args.runtime is None:
        parser.error("--runtime is required for the paired comparison")
    runtime = args.runtime.resolve()
    os.environ.update(MIRAGE_RUNTIME_ROOT=str(runtime), MIRAGE_FANTOM_RELEASE_DIR=str(runtime))
    evidence = {"schemaVersion": 1, "mirageCommit": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "runtime": check_runtime(runtime), "lpips": "measured" if args.lpips else "unmeasured",
        "shadowElevation": {"status": "unmeasured", "reason": "No matched frozen native controls"}}
    scorer = lpips_scorer() if args.lpips else None
    evidence["suites"] = {suite: render_suite(suite, output, scorer) for suite in SUITES}
    (output / "effects.json").write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n")
    if args.timings:
        benchmark(output)
    return int(any(variant["status"] != "captured" or not variant["repeatPixelsIdentical"]
                   for suite in evidence["suites"].values() for variant in suite["variants"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
