#!/usr/bin/env python3
"""Audit public same-runtime font and static TextInput controls."""

import argparse
import hashlib
import json
from pathlib import Path
import re

from PIL import Image, ImageChops, ImageDraw


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_capture(directory):
    first, repeat = (directory / f"{name}.png" for name in ("first", "repeat"))
    if digest(first) != digest(repeat):
        raise ValueError(f"PNG repeat mismatch: {directory}")
    frame = Image.open(first).convert("RGB")
    if frame.size != (1206, 2622):
        raise ValueError(f"Expected a native-resolution profile: {directory}")
    raw = (directory / "capture.log").read_text()
    callbacks = {}
    for line in raw.splitlines():
        _, marker, value = line.partition("MIRAGE_PRODUCTION_TYPE ")
        if marker:
            event, _ = json.JSONDecoder().raw_decode(value)
            callbacks.setdefault(event["id"], {})[event["kind"]] = event["value"]
    if len(callbacks) != 15:
        raise ValueError(f"Expected 15 fixture callbacks, found {len(callbacks)}")
    diagnostics = []
    for match in re.finditer(r'MIRAGE_SKPARAGRAPH (\{[^\n]*\})', raw):
        event = json.loads(match.group(1))
        if event not in diagnostics:
            diagnostics.append(event)
    protocol = [json.loads(line) for line in (directory / "session.jsonl").read_text().splitlines()]
    encoder = protocol[0]["pngEncoding"]
    if encoder.get("level") != 1 or encoder.get("filter") != "none":
        raise ValueError("Expected the fast PNG path")
    return frame, {"pngSha256": digest(first), "decodedRgbSha256": hashlib.sha256(frame.tobytes()).hexdigest(),
                   "repeatIdentical": True, "encoder": encoder, "callbacks": callbacks, "diagnostics": diagnostics}


def ink_pixels(image):
    pixels = image.load()
    return [(x, y) for y in range(image.height) for x in range(image.width)
            if pixels[x, y][0] < 70 and pixels[x, y][1] < 90 and pixels[x, y][2] < 140]


def ink_bounds(image):
    ink = ink_pixels(image)
    return None if not ink else [min(x for x, _ in ink), min(y for _, y in ink),
                                 max(x for x, _ in ink) + 1, max(y for _, y in ink) + 1]


def horizontal_ink_groups(image):
    columns = {x for x, _ in ink_pixels(image)}
    return sum(x - 1 not in columns for x in columns)


def field_crop(frame, layout, column, top):
    x = 15 + 125 * column + layout["x"]
    y = top + layout["y"]
    return frame.crop(tuple(round(v * 3) for v in (x, y, x + layout["width"], y + layout["height"])))


def compare_platform(path, platform, output):
    stock, stock_meta = load_capture(path / f"{platform}-stock")
    selective, selective_meta = load_capture(path / f"{platform}-selective")
    rows = {}
    for family, column in (("system", 0), ("inter", 1), ("roboto", 2)):
        wrap = f"{family}-wrap"
        stock_lines, selective_lines = [entry["callbacks"][wrap]["lines"] for entry in (stock_meta, selective_meta)]
        rows[family] = {"stock": stock_lines, "selective": selective_lines}
        for label in ("placeholder", "entered"):
            name = f"{family}-{label}"
            left, right = [field_crop(frame, meta["callbacks"][name]["layout"], column, 92)
                           for frame, meta in ((stock, stock_meta), (selective, selective_meta))]
            rows[name] = {"identical": left.size == right.size and not ImageChops.difference(left, right).getbbox(),
                          "stockInkBoundsPx": ink_bounds(left), "selectiveInkBoundsPx": ink_bounds(right)}
    for column, label in enumerate(("top", "center", "bottom")):
        name = f"align-{label}"
        rows[name] = {variant: ink_bounds(field_crop(frame, meta["callbacks"][name]["layout"], column, 350))
                      for variant, frame, meta in (("stock", stock, stock_meta), ("selective", selective, selective_meta))}
    rows["masked"] = {}
    for variant, frame, meta in (("stock", stock, stock_meta), ("selective", selective, selective_meta)):
        fields = [meta["callbacks"][f"masked-{index}"]["layout"] for index in range(3)]
        rows["masked"][variant] = [
            {"layout": layout, "visibleBulletGroups": horizontal_ink_groups(field_crop(frame, layout, 0, 521))}
            for layout in fields
        ]
    box = (45, 270, 1143, 1983)
    left, right = stock.crop(box), selective.crop(box)
    panel = Image.new("RGB", (left.width * 2 + 12, left.height + 24), "#e7eef8")
    panel.paste(left, (0, 24))
    panel.paste(right, (left.width + 12, 24))
    labels = ImageDraw.Draw(panel)
    labels.text((5, 5), f"{platform} / default Fantom", fill="#142d55")
    labels.text((left.width + 17, 5), f"{platform} / selective paragraph and font metrics", fill="#142d55")
    panel.save(output / f"{platform}-control.png")
    return {"status": "measured-linux-only", "stock": stock_meta, "selective": selective_meta, "cases": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    files = {item.name: digest(item) for item in sorted((args.captures / "fonts").iterdir())}
    repo = Path(__file__).resolve().parents[2]
    result = {"schemaVersion": 1, "baselineRevision": "d15e32c7dad9ca550672e42c359e6188b53e9151",
              "releaseArtifact": 15957329031, "testerSha256": "f0db90e16b2e034bad570abab3326d968e7d71ea44aabc61829a7b9bf7c89e14",
              "nativeFidelity": "unmeasured", "latency": "unmeasured", "fontFilesSha256": files,
              "fixtureSha256": digest(repo / "fixtures/typography/production-latin/index.js"),
              "profileSha256": {name: digest(repo / f"profiles/{name}.json")
                                for name in ("iphone-16-pro", "android-15-reference")},
              "configuration": {
                  "stock": {"MIRAGE_TEST_SKPARAGRAPH": "0"},
                  "selective": {"MIRAGE_TEST_SKPARAGRAPH": "1",
                                "MIRAGE_TEST_SKPARAGRAPH_ROUTE": "complex-or-explicit-font",
                                "MIRAGE_TEST_SKPARAGRAPH_ANDROID_PADDING": "1",
                                "MIRAGE_TEST_SKPARAGRAPH_NO_FONT_LEADING": "1"},
              },
              "platforms": {platform: compare_platform(args.captures, platform, args.output)
                            for platform in ("ios", "android")}}
    (args.output / "summary.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
