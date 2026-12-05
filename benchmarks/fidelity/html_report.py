#!/usr/bin/env python3
"""Embed the public fidelity evidence into a standalone offline report."""

import argparse
import base64
import json
from pathlib import Path
import struct


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCES = (
    ("ios", "iOS", "iPhone 16 Pro Simulator · iOS 27.0 · Expo SDK 53 · RN 0.79.6", "fidelity-suite"),
    ("android", "Android", "KVM emulator · Android 15 · Expo SDK 53 · RN 0.79.6", "fidelity-android"),
)


def png(path):
    content = path.read_bytes()
    if content[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError(f"expected PNG at {path}")
    size = struct.unpack(">II", content[16:24])
    data = "data:image/png;base64," + base64.b64encode(content).decode("ascii")
    return size, data


def evidence(source, label, provenance, directory):
    location = ROOT / "artifacts" / directory
    captures = location / "captures"
    comparison = location / "comparison"
    manifest = json.loads((captures / "captures.json").read_text())
    report = json.loads((comparison / "results.json").read_text())
    matches = [
        row for row in report["comparisons"]
        if row["referenceSource"] == source and row["renderer"] == "mirage"
    ]
    pages = []
    for fixture in manifest["fixtures"]:
        fixture_id = fixture["id"]
        rows = [row for row in matches if row["fixture"] == fixture_id]
        full_frame = next(row for row in rows if "region" not in row)
        if full_frame["status"] != "measured":
            raise ValueError(f"cannot build {source}/{fixture_id} view without a measured frame")
        native, mirage = (fixture["captures"][name] for name in (source, "mirage"))
        native_size, native_image = png(captures / native["png"])
        mirage_size, mirage_image = png(captures / mirage["png"])
        heatmap_size, heatmap_image = png(comparison / full_frame["heatmap"])
        if not native_size == mirage_size == heatmap_size:
            raise ValueError(f"mismatched display dimensions in {source}/{fixture_id}")
        if full_frame["totalPixels"] != native_size[0] * native_size[1]:
            raise ValueError(f"stale pixel counts in {source}/{fixture_id}")
        regions = {row["region"]: row for row in rows if "region" in row}
        if set(regions) != {region["id"] for region in fixture["regions"]}:
            raise ValueError(f"report regions do not match the {source}/{fixture_id} manifest")
        for region in fixture["regions"]:
            if regions[region["id"]]["rectPx"] != region["rectPx"]:
                raise ValueError(f"stale bounds in {source}/{fixture_id}/{region['id']}")
        pages.append({
            "id": fixture_id,
            "size": native_size,
            "images": {"native": native_image, "mirage": mirage_image, "heatmap": heatmap_image},
            "frame": full_frame,
            "regions": regions,
            "geometry": {"native": native.get("geometry", {}), "mirage": mirage.get("geometry", {})},
        })
    coverage = next(row for row in report["summaries"] if
                    row["referenceSource"] == source and row["renderer"] == "mirage"
                    and row["regionKind"] == "content")
    return {"id": source, "label": label, "provenance": provenance, "pages": pages, "coverage": coverage}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    version = next(line.split("=", 1)[1]
                   for line in (ROOT / "scripts" / "fantom.env").read_text().splitlines()
                   if line.startswith("FANTOM_REVISION="))
    model_digest = (ROOT / "artifacts" / "fidelity-suite" / "comparison" /
                    "lpips-model-sha256.txt").read_text().split()[0]
    data = {"sources": [evidence(*source) for source in SOURCES],
            "fantomRevision": version, "alexnetSha256": model_digest}
    payload = json.dumps(data, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c")
    template = (HERE / "report.html").read_text()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(template.replace("<!-- MIRAGE_EVIDENCE -->", payload))


if __name__ == "__main__":
    main()
