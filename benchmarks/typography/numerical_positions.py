#!/usr/bin/env python3
"""Measure font-model widths and counterfactual CJK line positions."""

import argparse
import ctypes as c
import hashlib
import json
import math
from pathlib import Path
import statistics
import struct
import sys

import numpy as np
from PIL import Image, __version__ as pillow_version

from harfbuzz_probe import load_shaper, shape

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fidelity"))
from compare import load_pixels, ssim

ROOT = Path(__file__).resolve().parents[2]
NATIVE = ROOT / "artifacts/typography/paragraph-native"
MIRAGE = ROOT / "artifacts/typography/skparagraph-smoke"
FIXTURE = ROOT / "fixtures/typography/paragraph/cases.json"
FONT_PINS = ROOT / "reference/typography/paragraph/font-files.sha256"
DENSITY = 3
TEST_SIZE = 20


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def events(path):
    result = {}
    marker = "MIRAGE_PARAGRAPH "
    for line in path.read_text().splitlines():
        if marker in line:
            event = json.loads(line.split(marker, 1)[1])
            result.setdefault(event["id"], {})[event["kind"]] = event["value"]
    return result


def set_signature(library, name, result, *parameters):
    function = getattr(library, name)
    function.restype = result
    function.argtypes = parameters
    return function


def widths(font_path, controls):
    """Use actual HarfBuzz shaping, varying registered FreeType load flags."""
    hb = load_shaper()
    ft = c.CDLL("libfreetype.so.6")
    handle = c.c_void_p
    int_ptr = c.POINTER(c.c_int)
    init = set_signature(ft, "FT_Init_FreeType", c.c_int, c.POINTER(handle))
    new_face = set_signature(ft, "FT_New_Face", c.c_int, handle, c.c_char_p, c.c_long, c.POINTER(handle))
    done_face = set_signature(ft, "FT_Done_Face", c.c_int, handle)
    done_library = set_signature(ft, "FT_Done_FreeType", c.c_int, handle)
    set_size = set_signature(ft, "FT_Set_Pixel_Sizes", c.c_int, handle, c.c_uint, c.c_uint)
    version = set_signature(ft, "FT_Library_Version", None, handle, int_ptr, int_ptr, int_ptr)
    hb_ft_create = set_signature(hb, "hb_ft_font_create_referenced", handle, handle)
    load_flags = set_signature(hb, "hb_ft_font_set_load_flags", None, handle, c.c_int)
    scale = set_signature(hb, "hb_font_get_scale", None, handle, int_ptr, int_ptr)

    blob = hb.hb_blob_create_from_file_or_fail(bytes(font_path))
    if not blob:
        raise ValueError(f"could not load {font_path}")
    hb_face = hb.hb_face_create(blob, 0)
    ot_font = hb.hb_font_create(hb_face)
    hb.hb_ot_font_set_funcs(ot_font)
    units = hb.hb_face_get_upem(hb_face)
    library, face = handle(), handle()
    if init(c.byref(library)):
        raise ValueError("could not initialize FreeType")
    if new_face(library, bytes(font_path), 0, c.byref(face)):
        done_library(library)
        raise ValueError("could not open the test face")
    try:
        version_parts = [c.c_int() for _ in range(3)]
        version(library, *(c.byref(n) for n in version_parts))
        rows = []
        for case, font_size, content, measured_width in controls:
            if set_size(face, 0, font_size * DENSITY):
                raise ValueError(f"could not load size for {case}")
            linear = shape(hb, ot_font, units, font_size, content, include_advances=True)
            shaped = {"opentype": linear["advanceDp"]}
            for name, rounding in (("floorGlyph", math.floor), ("nearestGlyph", round), ("ceilGlyph", math.ceil)):
                shaped[name] = sum(rounding(value * DENSITY) for value in linear["glyphAdvancesDp"]) / DENSITY
            shaped["nearestRun"] = round(linear["advanceDp"] * DENSITY) / DENSITY
            for mode, flags in (("normalHinting", 0), ("monoHinting", 2 << 16), ("noHinting", 2)):
                # Advances are cached per hb_font_t. Keep flag comparisons
                # independent even when probes share a face and pixel size.
                ft_font = hb_ft_create(face)
                try:
                    load_flags(ft_font, flags)
                    x, y = c.c_int(), c.c_int()
                    scale(ft_font, c.byref(x), c.byref(y))
                    shaped[mode] = shape(hb, ft_font, x.value, font_size, content)["advanceDp"]
                finally:
                    hb.hb_font_destroy(ft_font)
            rows.append({"case": case, "text": content, "fontSizeDp": font_size, "nativeAndroidWidthDp": measured_width,
                         "shapedWidthsDp": shaped})
        return {"harfbuzz": hb.hb_version_string().decode(),
                "freetype": ".".join(str(n.value) for n in version_parts), "rows": rows}
    finally:
        done_face(face)
        done_library(library)
        hb.hb_font_destroy(ot_font)
        hb.hb_face_destroy(hb_face)
        hb.hb_blob_destroy(blob)


def hhea(font_path):
    data = font_path.read_bytes()
    count = struct.unpack_from(">H", data, 4)[0]
    offsets = {tag: beginning for tag, _, beginning, _ in
               struct.iter_unpack(">4sIII", data[12:12 + count * 16])}
    units, = struct.unpack_from(">H", data, offsets[b"head"] + 18)
    ascent, descent, gap = struct.unpack_from(">hhh", data, offsets[b"hhea"] + 4)
    scale = TEST_SIZE / units
    return {"unitsPerEm": units, "ascentDp": ascent * scale, "descentDp": -descent * scale,
            "lineGapDp": gap * scale, "spanDp": (ascent - descent) * scale}


def shift_lines(image, segments, offsets):
    """Translate intact horizontal bands along y with an all-white canvas."""
    translated = np.full_like(image, 255)
    occupied = set()
    for (start, end), offset in zip(segments, offsets, strict=True):
        destination = range(start + offset, end + offset)
        if destination.start < 0 or destination.stop > len(image) or occupied.intersection(destination):
            raise ValueError("counterfactual would overlap or clip an ink band")
        translated[destination.start:destination.stop] = image[start:end]
        occupied.update(destination)
    return translated


def japanese_positions(platform, metrics, observed, out):
    fixture = json.loads(FIXTURE.read_text())
    case = next(case for case in fixture["cases"] if case["id"] == "japanese-wrap")
    region = fixture["regionDp"]
    x = DENSITY * (case["x"] + region["x"])
    y = DENSITY * (case["y"] + region["y"])
    crop = np.s_[y:y + DENSITY * region["height"], x:x + DENSITY * region["width"]]
    native_path = NATIVE / f"{platform}.png"
    candidate_path = MIRAGE / f"{platform}-mirage.png"
    native = load_pixels(native_path, normalize_srgb=True)[crop]
    candidate = load_pixels(candidate_path)[crop]
    if native.shape != candidate.shape or candidate[:, :, 3].min() != 255:
        raise ValueError("expected matching opaque Japanese crops")
    row_mask = np.any(candidate[:, :, :3] != 255, axis=(1, 2))
    borders = np.flatnonzero(np.diff(np.r_[False, row_mask, False])).tolist()
    segments = list(zip(borders[::2], borders[1::2], strict=True))

    reference = events(NATIVE / f"{platform}.log")["japanese-wrap"]["lines"]
    native_baselines = [line["y"] + line["ascender"] for line in reference]
    candidate_baselines = [native + delta for native, delta in zip(native_baselines, observed, strict=True)]
    original_step = statistics.mean(b - a for a, b in zip(candidate_baselines, candidate_baselines[1:]))
    step_difference = metrics["spanDp"] - original_step
    # Apply only the spacing correction so the first line is an independent control.
    spacing = [round(DENSITY * line * step_difference) for line in range(len(reference))]
    measured = [round(-DENSITY * delta) for delta in observed]
    offsets = {"unmodified": [0] * len(reference), "fontSpanSpacingOnly": spacing,
               "observedBaselineDeltas": measured}
    scores = {}
    for mode, shift in offsets.items():
        pixels = shift_lines(candidate, segments, shift)
        scores[mode] = {"verticalTranslationPx": shift, "ssim": ssim(native, pixels)}
        if mode == "fontSpanSpacingOnly":
            panel = np.concatenate((native, candidate, pixels), axis=1)
            Image.fromarray(panel).save(out / f"{platform}-japanese-counterfactual.png")
    return {"nativePngSha256": digest(native_path), "miragePngSha256": digest(candidate_path),
            "nativeBaselinesDp": native_baselines, "mirageBaselinesDp": candidate_baselines,
            "mirageMeanBaselineStepDp": original_step, "mirageInkBandsPx": segments, "comparisons": scores}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, help="directory of verified public fixture fonts")
    parser.add_argument("output", type=Path, help="new output directory")
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    pins = {name: checksum for checksum, name in (line.split() for line in FONT_PINS.read_text().splitlines())}
    fonts = {name: args.fonts / name for name in ("DejaVuSans.ttf", "MPLUS1p-Regular.ttf")}
    for name, path in fonts.items():
        if digest(path) != pins[name]:
            raise ValueError(f"unexpected bytes for {name}")
    hashes = {name: pins[name] for name in fonts}

    android = events(NATIVE / "android.log")
    control_cases = ("latin-ligatures", "combining-marks", "arabic-shaping", "hebrew", "plain-holdout")
    controls = [(case, 17 if case == "plain-holdout" else 20, line["text"], line["width"])
                for case in control_cases for line in android[case]["lines"]]
    shaped = widths(fonts["DejaVuSans.ttf"], controls)
    modes = shaped["rows"][0]["shapedWidthsDp"]
    groups = {
        "allExceptHebrewAndHoldout": set(control_cases) - {"hebrew", "plain-holdout"},
        "hebrew": {"hebrew"}, "holdout": {"plain-holdout"},
    }
    shaped["meanAbsoluteErrorDp"] = {
        group: {mode: statistics.mean(abs(r["shapedWidthsDp"][mode] - r["nativeAndroidWidthDp"])
                                      for r in shaped["rows"] if r["case"] in cases) for mode in modes}
        for group, cases in groups.items()
    }
    font_metrics = hhea(fonts["MPLUS1p-Regular.ttf"])
    evidence = json.loads((MIRAGE / "summary.json").read_text())
    platforms = {}
    for platform in ("ios", "android"):
        profile = evidence["profiles"][platform]
        if (digest(NATIVE / f"{platform}.png") != profile["nativePngSha256"] or
                digest(MIRAGE / f"{platform}-mirage.png") != profile["skparagraph"]["pngSha256"]):
            raise ValueError(f"capture bytes do not match frozen evidence for {platform}")
        case = next(case for case in profile["skparagraph"]["cases"]
                    if case["case"] == "japanese-wrap")
        if not case["lineBreaksEqual"]:
            raise ValueError("Japanese exact line arrays are required for paired diagnostic")
        platforms[platform] = japanese_positions(platform, font_metrics, case["baselineDeviation"]["signedDp"], args.output)
    report = {"schemaVersion": 1, "density": DENSITY, "fontSha256": hashes,
              "fixtureSha256": digest(FIXTURE), "modelLibraries": {"numpy": np.__version__, "pillow": pillow_version},
              "scope": "Offline model and image counterfactual. No renderer changes, wall-time measurements or acceptance comparison.",
              "japanese": {"fontMetrics": font_metrics, "platforms": platforms},
              "androidWidthModels": shaped}
    (args.output / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
