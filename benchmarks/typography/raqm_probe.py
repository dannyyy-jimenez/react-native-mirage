#!/usr/bin/env python3
"""Rasterize a fixed single-style subset through an independent CPU text stack."""

import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import sys

import fontTools
from fontTools.ttLib import TTFont
import numpy as np
from PIL import Image, ImageDraw, ImageFont, __version__ as pillow_version, features

from icu_probe import bind_icu, report as unicode_report

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fidelity"))
from compare import load_pixels, pixel_hash, ssim

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "fixtures/typography/paragraph"
NATIVE = ROOT / "artifacts/typography/paragraph-native"
CURRENT = ROOT / "artifacts/typography/skparagraph-smoke"
CASE_STYLES = {
    "latin-ligatures": ("DejaVuSans.ttf", 20, "ltr"),
    "combining-marks": ("DejaVuSans.ttf", 20, "ltr"),
    "arabic-shaping": ("DejaVuSans.ttf", 20, "rtl"),
    "hebrew": ("DejaVuSans.ttf", 20, "rtl"),
    "japanese-wrap": ("MPLUS1p-Regular.ttf", 20, "ltr"),
    "emoji-zwj": ("NotoEmoji.ttf", 23, "ltr"),
}
DENSITY = 3
INK = "#162B4D"
VARIANTS = (
    "raqm-freetype",
    "raqm-hhea-with-line-gap",
    "raqm-hhea-span",
    "raqm-native-lines-baselines-oracle",
    "raqm-native-full-position-oracle",
)


def digest(data):
    return sha256(data).hexdigest()


def fixture_text(source, name):
    case = re.search(rf"^  (?:'{re.escape(name)}'|{re.escape(name)}): {{(.*?)^  }},",
                     source, re.MULTILINE | re.DOTALL)
    match = re.search(r"^    content: '([^']*)',", case[1], re.MULTILINE) if case else None
    if not match:
        raise ValueError(f"Fixture {name!r} has no single-style JS string")
    return json.loads('"' + match[1] + '"')


def callbacks(path):
    result = {}
    for line in path.read_text().splitlines():
        _, marker, payload = line.partition("MIRAGE_PARAGRAPH ")
        if marker:
            event = json.loads(payload)
            result.setdefault(event["id"], {})[event["kind"]] = event["value"]
    return result


def fit_lines(api, text, font, direction, width_px):
    """Greedy ICU break candidates; never split an ICU grapheme."""
    utf16 = text.encode("utf-16-le")
    points = unicode_report(api, text, "en_US")
    clusters = points["graphemeBreaksUtf16"]
    breaks = points["lineBreaksUtf16"]

    def between(start, end):
        return utf16[2 * start : 2 * end].decode("utf-16-le")

    start = 0
    output = []
    while start < len(utf16) // 2:
        candidates = [end for end in breaks if end > start]
        fits = [end for end in candidates if font.getlength(
            between(start, end).rstrip(), direction=direction) <= width_px]
        if not fits:
            candidates = [end for end in clusters if end > start]
            fits = [end for end in candidates if font.getlength(
                between(start, end).rstrip(), direction=direction) <= width_px]
        end = max(fits, default=candidates[0])
        output.append(between(start, end))
        start = end
    return output


def line_baselines(mode, lines, font, hhea, size):
    if mode == "raqm-freetype":
        ascender, descender = font.getmetrics()
        step = ascender + descender
    else:
        px_per_unit = size * DENSITY / hhea["unitsPerEm"]
        ascender = hhea["ascent"] * px_per_unit
        step = (hhea["ascent"] - hhea["descent"]) * px_per_unit
        if mode == "raqm-hhea-with-line-gap":
            gap = hhea["lineGap"] * px_per_unit
            ascender += gap / 2
            step += gap
    return [ascender + index * step for index in range(len(lines))]


def raster(mode, font, direction, dimensions, size, hhea, wrapped, native):
    width, _ = dimensions
    image = Image.new("RGBA", dimensions, "white")
    draw = ImageDraw.Draw(image)
    if mode.endswith("-oracle"):
        lines = [line["text"] for line in native]
        baselines_px = [(line["y"] + line["ascender"]) * DENSITY for line in native]
    else:
        lines = wrapped
        baselines_px = line_baselines(mode, lines, font, hhea, size)
    if mode == "raqm-native-full-position-oracle":
        origins = [line["x"] * DENSITY for line in native]
        anchor = "ls"
    elif direction == "rtl":
        origins = [width] * len(lines)
        anchor = "rs"
    else:
        origins = [0] * len(lines)
        anchor = "ls"
    for line, x, y in zip(lines, origins, baselines_px, strict=True):
        draw.text((x, y), line.rstrip(), font=font, fill=INK, direction=direction, anchor=anchor)
    return np.asarray(image), lines, [baseline / DENSITY for baseline in baselines_px]


def compare(reference, rasterized):
    delta = np.subtract(reference[:, :, :3], rasterized[:, :, :3], dtype=np.int16)
    return {
        "ssim": ssim(reference, rasterized),
        "pixelDifferenceFraction": float(np.any(delta, axis=2).mean()),
        "decodedSha256": pixel_hash(rasterized),
    }


def one_case(api, case, text, style, font_root, dims, ref, candidate, lines):
    name, size, direction = style
    path = font_root / name
    font = ImageFont.truetype(str(path), size * DENSITY, layout_engine=ImageFont.Layout.RAQM)
    with TTFont(path) as table:
        hhea = {"unitsPerEm": table["head"].unitsPerEm, "ascent": table["hhea"].ascent,
                "descent": table["hhea"].descent, "lineGap": table["hhea"].lineGap}
    wrapped = fit_lines(api, text, font, direction, dims[0])
    row = {
        "case": case, "status": "measured", "font": name, "fontSha256": digest(path.read_bytes()),
        "fontHhea": hhea, "fontSizeDp": size, "writingDirection": direction,
        "nativeLines": [line["text"] for line in lines],
        "nativeBaselinesDp": [line["y"] + line["ascender"] for line in lines],
        "nativeLineAdvancesDp": [line["width"] for line in lines],
        "raqmUnwrappedAdvanceDp": font.getlength(text, direction=direction) / DENSITY,
        "raqmAdvancesOfNativeLineStringsDp": [
            font.getlength(line["text"].rstrip(), direction=direction) / DENSITY for line in lines
        ],
        "variants": {"currentSkParagraphCrop": compare(ref, candidate)},
    }
    images = [ref, candidate]
    for mode in VARIANTS:
        args = (mode, font, direction, dims, size, hhea, wrapped, lines)
        pixels, breaks, baselines = raster(*args)
        repeat, _, _ = raster(*args)
        exact = breaks == row["nativeLines"]
        deviations = [ours - theirs for ours, theirs in zip(
            baselines, row["nativeBaselinesDp"], strict=True)] if exact else None
        row["variants"][mode] = compare(ref, pixels) | {
            "usesNativeCallbacks": mode.endswith("-oracle"),
            "lines": breaks,
            "exactLineBreaks": exact,
            "baselinesDp": baselines,
            "baselineDeviationsDpWhenLinesMatch": deviations,
            "repeatDecodedExact": np.array_equal(pixels, repeat),
        }
        images.append(pixels)
    return row, images


def save_sheet(path, case_names, panels, dimensions):
    width, height = dimensions
    label_height = 25
    row_height = height + label_height + 4
    labels = ("Native Expo", "Mirage SkParagraph", "RAQM / rounded FreeType",
              "RAQM / hhea + line gap", "RAQM / hhea span",
              "RAQM / oracle breaks + baselines", "RAQM / oracle full geometry")
    sheet = Image.new("RGBA", ((width + 4) * len(labels), row_height * len(panels) + label_height), "#e6edf3")
    draw = ImageDraw.Draw(sheet)
    for n, label in enumerate(labels):
        draw.text((n * (width + 4) + 3, 5), label, fill=INK)
    for i, images in enumerate(panels):
        y = label_height + i * row_height
        draw.text((5, y + 5), case_names[i], fill=INK)
        for j, pixels in enumerate(images):
            sheet.paste(Image.fromarray(pixels), (j * (width + 4), y + label_height))
    sheet.save(path)


def run(font_root, output):
    if not features.check("raqm"):
        raise RuntimeError("Pillow must be built with RAQM support")
    output.mkdir(parents=True, exist_ok=True)
    api = bind_icu()
    icu = (ctypes.c_uint8 * 4)()
    api["u_getVersion"](icu)
    source = (FIXTURE / "index.js").read_bytes()
    manifest_bytes = (FIXTURE / "cases.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    dimensions = tuple(DENSITY * manifest["regionDp"][field] for field in ("width", "height"))
    results = {
        "classification": "Exploratory CPU glyph and layout diagnostic only",
        "baseMirageRevision": "2abfd47d107d6001f9b38b870d66719de60cab6b",
        "environment": {"kernel": platform.release(), "machine": platform.machine(),
                        "pillow": pillow_version, "fontTools": fontTools.__version__, "numpy": np.__version__,
                        "icu": ".".join(map(str, icu[:2])),
                        **{dep: features.version(dep) for dep in ("raqm", "freetype2", "harfbuzz", "fribidi")}},
        "fixtureSha256": {"index.js": digest(source), "cases.json": digest(manifest_bytes)},
        "platforms": {},
    }
    for target in ("ios", "android"):
        path = NATIVE / f"{target}.png"
        log = NATIVE / f"{target}.log"
        current = CURRENT / f"{target}-mirage.png"
        provenance = json.loads((NATIVE / f"{target}-provenance.json").read_text())
        pins = provenance["sourceSha256"]
        capture = provenance["capture"]
        if (pins["fixtures/typography/paragraph/index.js"] != digest(source)
                or pins["fixtures/typography/paragraph/cases.json"] != digest(manifest_bytes)
                or capture["pngSha256"] != digest(path.read_bytes())
                or capture["callbacksSha256"] != digest(log.read_bytes())):
            raise ValueError(f"{target} native/reference fixture checksum mismatch")
        for font in {style[0] for style in CASE_STYLES.values()}:
            if digest((font_root / font).read_bytes()) != provenance["fontFilesSha256"][font]:
                raise ValueError(f"{target} native font pin mismatch: {font}")
        native, candidate = load_pixels(path, normalize_srgb=True), load_pixels(current)
        assert native.shape == candidate.shape == (2622, 1206, 4)
        events = callbacks(log)
        rows, panels, labels = [], [], []
        for case in manifest["cases"]:
            name = case["id"]
            cohort = "holdout" if name.endswith("-holdout") else "primary"
            if name not in CASE_STYLES:
                rows.append({"case": name, "cohort": cohort, "status": "unsupported",
                             "reason": "The independent path only measures a single style per paragraph."})
                continue
            x = (case["x"] + manifest["regionDp"]["x"]) * DENSITY
            y = (case["y"] + manifest["regionDp"]["y"]) * DENSITY
            width, height = dimensions
            crop = np.s_[y:y + height, x:x + width]
            row, images = one_case(api, name, fixture_text(source.decode(), name), CASE_STYLES[name],
                                   font_root, dimensions, native[crop], candidate[crop], events[name]["lines"])
            rows.append(row | {"cohort": cohort, "rectPx": [x, y, width, height]})
            panels.append(images)
            labels.append(name)
        save_sheet(output / f"{target}-crop-comparison.png", labels, panels, dimensions)
        results["platforms"][target] = {
            "referencePngSha256": digest(path.read_bytes()),
            "referenceCallbacksSha256": digest(log.read_bytes()),
            "currentMirageCaptureSha256": digest(current.read_bytes()),
            "cases": rows,
        }
    (output / "raw.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", required=True, type=Path, help="Existing paragraph font staging directory")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run(args.fonts, args.output)
