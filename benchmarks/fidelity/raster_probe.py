#!/usr/bin/env python3
"""Partition public non-text swatch differences by proximity to a color transition."""

import argparse
import hashlib
import itertools
import json
import re
from pathlib import Path

import numpy as np

from compare import load_pixels, pixel_hash, ssim, visual_comparison


FIXTURE = Path(__file__).resolve().parents[2] / "fixtures/raster/cases.json"


def transition_neighbors(pixels):
    """Mark both pixels of every differing horizontal or vertical pair."""
    marked = np.zeros(pixels.shape[:2], dtype=bool)
    horizontal = np.any(pixels[:, 1:] != pixels[:, :-1], axis=2)
    vertical = np.any(pixels[1:] != pixels[:-1], axis=2)
    marked[:, 1:] |= horizontal
    marked[:, :-1] |= horizontal
    marked[1:] |= vertical
    marked[:-1] |= vertical
    return marked


def non_background_bounds(pixels, color):
    ys, xs = np.nonzero(np.any(pixels != color, axis=2))
    if not len(xs):
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def pixel_summary(error, mask):
    samples = error[mask]
    return {
        "pixels": len(samples),
        "changedPixels": int(np.count_nonzero(np.any(samples, axis=1))),
        "meanAbsoluteChannelError": float(samples.mean()) if len(samples) else None,
    }


def compare_swatch(left, right, color):
    edge = transition_neighbors(left) | transition_neighbors(right)
    error = np.abs(left.astype(np.int16) - right.astype(np.int16))
    return {
        "ssim": ssim(left, right),
        "boundsA": non_background_bounds(left, color),
        "boundsB": non_background_bounds(right, color),
        "transitionAdjacent": pixel_summary(error, edge),
        "flatNeighborhood": pixel_summary(error, ~edge),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("captures", nargs="+", metavar="ID=PNG")
    parser.add_argument("--visuals", type=Path, help="Write app-content panels and heatmaps.")
    parser.add_argument("--fixture", type=Path, default=FIXTURE, help="Swatch geometry JSON.")
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text())
    density = fixture["deviceScale"]
    viewport = fixture["viewport"]
    expected = (density * viewport["height"], density * viewport["width"], 4)
    color = [*bytes.fromhex(fixture["background"][1:]), 255]
    cases = fixture["cases"]
    if not cases or len({case["id"] for case in cases}) != len(cases):
        parser.error("A fixture must declare at least one swatch and each ID must be unique.")
    for case in cases:
        x, y, w, h = case["rectDp"]
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > viewport["width"] or y + h > viewport["height"]:
            parser.error(f"Swatch {case['id']} is outside the fixture viewport.")
    sources = {}
    frames = {}
    for argument in args.captures:
        name, separator, path = argument.partition("=")
        if not separator or not re.fullmatch(r"[A-Za-z0-9_-]+", name) or not path or name in sources:
            parser.error("Each capture must have a unique ID and a PNG path.")
        source = Path(path)
        frame = load_pixels(source, normalize_srgb=True)
        if frame.shape != expected:
            parser.error(f"{name} has shape {frame.shape}, expected {expected}.")
        sources[name] = {
            "file": source.name,
            "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "decodedPixelHash": pixel_hash(load_pixels(source)),
        }
        frames[name] = frame

    if len(frames) < 2:
        parser.error("Provide at least two captures for comparison.")

    comparisons = []
    visuals = []
    regions = [case["rectDp"] for case in cases]
    min_x = min(rect[0] for rect in regions) * density
    min_y = min(rect[1] for rect in regions) * density
    max_x = max(rect[0] + rect[2] for rect in regions) * density
    max_y = max(rect[1] + rect[3] for rect in regions) * density
    content = np.s_[min_y:max_y, min_x:max_x]
    if args.visuals:
        args.visuals.mkdir(parents=True, exist_ok=True)
    for (name_a, left), (name_b, right) in itertools.combinations(frames.items(), 2):
        if args.visuals:
            side, heat, _ = visual_comparison(left[content], right[content], args.visuals, f"{name_a}-vs-{name_b}")
            visuals.append({"sourceA": name_a, "sourceB": name_b, "sideBySide": side, "heatmap": heat})
        for case in cases:
            x, y, w, h = (value * density for value in case["rectDp"])
            crop = np.s_[y:y + h, x:x + w]
            comparisons.append({
                "sourceA": name_a,
                "sourceB": name_b,
                "case": case["id"],
                "rectPx": [x, y, w, h],
                **compare_swatch(left[crop], right[crop], color),
            })
    args.output.write_text(json.dumps({
        "schemaVersion": 1,
        "scope": "Fixed view swatches in app content only",
        "density": density,
        "sources": sources,
        "visuals": visuals,
        "comparisons": comparisons,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
