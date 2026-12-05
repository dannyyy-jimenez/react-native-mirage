#!/usr/bin/env python3
"""Check the per-face Android padding hypothesis against native callback evidence."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

from stage_reference import FONT_HASHES


def load_metrics(path):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != FONT_HASHES[path.name]:
        raise ValueError(f"unexpected bytes for {path.name}")
    tables = {}
    for index in range(struct.unpack_from(">H", data, 4)[0]):
        tag, _, offset, length = struct.unpack_from(">4sIII", data, 12 + 16 * index)
        tables[tag] = data[offset:offset + length]
    units = struct.unpack_from(">H", tables[b"head"], 18)[0]
    _, minimum_y, _, maximum_y = struct.unpack_from(">hhhh", tables[b"head"], 36)
    ascent, descent, leading = struct.unpack_from(">hhh", tables[b"hhea"], 4)
    return digest, units, (maximum_y, -minimum_y, ascent, -descent + leading)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, help="directory containing the verified DejaVu TTFs")
    parser.add_argument("callbacks", type=Path)
    args = parser.parse_args()
    captured = json.loads(args.callbacks.read_text())["android"]
    density = captured["profile"]["density"]
    probes = (
        ("wrap", "DejaVuSans.ttf", True),
        ("no-font-padding", "DejaVuSans.ttf", False),
        ("regular", "DejaVuSans.ttf", True),
        ("bold", "DejaVuSans-Bold.ttf", True),
    )
    cases = []
    for label, name, padding in probes:
        digest, units, (top, bottom, ascent, descent) = load_metrics(args.fonts / name)
        top, bottom, ascent, descent = (
            math.ceil(metric / units * 14 * density) / density
            for metric in (top, bottom, ascent, descent)
        )
        events = captured["events"][label]
        lines = events["lines"]
        expected_height = (ascent + descent) * len(lines)
        if padding:
            expected_height += (top - ascent) + (bottom - descent)
        native_height = events["bounds"]["height"]
        expected_baseline = top if padding else ascent
        native_baseline = lines[0]["y"] + lines[0]["ascender"]
        cases.append({
            "id": label, "fontSha256": digest,
            "lines": len(lines), "fontPadding": padding,
            "predictedHeightDp": expected_height, "measuredHeightDp": native_height,
            "predictedFirstBaselineDp": expected_baseline,
            "measuredFirstBaselineDp": native_baseline,
            "absoluteHeightErrorDp": abs(expected_height - native_height),
            "absoluteBaselineErrorDp": abs(expected_baseline - native_baseline),
        })
    print(json.dumps({"status": "sfnt-model", "density": density, "cases": cases}, indent=2))


if __name__ == "__main__":
    main()
