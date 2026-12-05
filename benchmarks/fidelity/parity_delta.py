#!/usr/bin/env python3
"""Compare previous and updated Mirage renders against the same native images."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw

from compare import PLATFORMS, compare_pair, lpips_scorer, metadata_comparison, read_capture

# Freeze these cases before tuning. The existing public suite is not blind.
RESERVED = frozenset({
    "column-flex", "rounded-border", "letter-spacing",
    "right-alignment", "image-contain", "loading-state",
})


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_manifest(path):
    manifest = json.loads(path.read_text())
    if manifest["schemaVersion"] != 1:
        raise ValueError("Unsupported capture manifest version")
    fixtures = {}
    for fixture in manifest["fixtures"]:
        key = fixture["id"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", key) or key in fixtures:
            raise ValueError(f"Invalid or duplicate fixture: {key!r}")
        fixtures[key] = fixture
    return fixtures


def native_hash(first, second, previous_root, updated_root):
    if {k: v for k, v in first.items() if k != "png"} != {
        k: v for k, v in second.items() if k != "png"
    }:
        raise ValueError("Native capture metadata changed between manifests")
    if first.get("status") != "captured":
        return None
    before = digest(previous_root / first["png"])
    if before != digest(updated_root / second["png"]):
        raise ValueError("Native capture bytes changed between manifests")
    return before


def panel(output, name, reference, before, after, heatmaps):
    frames = [Image.fromarray(pixels) for pixels in (reference, before, after)]
    with Image.open(output / heatmaps[0]) as first, Image.open(output / heatmaps[1]) as second:
        frames.extend((first.convert("RGBA"), second.convert("RGBA")))
    width, height = frames[0].size
    gutter, labels = 4, 22
    image = Image.new("RGBA", (width * 5 + gutter * 4, height + labels), (245, 245, 245, 255))
    draw = ImageDraw.Draw(image)
    for index, (title, frame) in enumerate(zip(
        ("Native", "Previous Mirage", "Updated Mirage", "Previous difference", "Updated difference"),
        frames, strict=True,
    )):
        x = index * (width + gutter)
        draw.text((x + 4, 4), title, fill="black")
        image.paste(frame, (x, labels))
    path = f"{name}-parity.png"
    image.save(output / path)
    return path


def directional_overlay(output, name, native, candidate, region, geometries, density):
    def composite(pixels):
        values = pixels.astype(np.float32)
        alpha = values[..., 3:4] / 255
        return values[..., :3] * alpha + 255 * (1 - alpha)

    reference, current = map(composite, (native, candidate))
    luminance = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    reference_luma, current_luma = reference @ luminance, current @ luminance
    muted = 245 - (255 - np.minimum(reference_luma, current_luma)) * 0.19
    difference = np.max(np.abs(reference - current), axis=2)
    opacity = np.clip(difference / 150, 0, 1)[..., None]
    color = np.where((reference_luma < current_luma)[..., None], [0, 103, 172], [192, 71, 7])
    color = np.where((reference_luma == current_luma)[..., None], [110, 72, 147], color)
    pixels = np.rint(muted[..., None] * (1 - opacity) + color * opacity).astype(np.uint8)
    image = Image.fromarray(pixels)
    if density is not None:
        draw = ImageDraw.Draw(image)
        x, y, _, _ = region["rectPx"]
        key = region["id"]
        for geometry, stroke in zip(geometries, ("#0067ac", "#c04707"), strict=True):
            if bounds := geometry.get("boundsDp", {}).get(key):
                left, top, right, bottom = bounds
                draw.rectangle((left * density - x, top * density - y,
                                right * density - x, bottom * density - y), outline=stroke)
                for line, baseline in geometry.get("baselineDp", {}).items():
                    if line.startswith(key + "/"):
                        height = round(baseline * density - y)
                        draw.line((left * density - x, height, right * density - x, height), fill=stroke)
    path = f"{name}-overlay.png"
    image.save(output / path)
    return path


def score_variant(native, capture, reference, pixels, region, name, output, scorer):
    region_id = region["id"]
    selected = capture["report"]
    if selected["status"] == "captured":
        selected = capture["entry"].get("regions", {}).get(region_id, selected)
    if selected["status"] != "captured":
        return {"status": selected["status"], "reason": selected["reason"]}, None
    if native["report"]["status"] != "captured":
        return {"status": "unmeasured", "reason": "Native reference unavailable"}, None
    if reference.shape != pixels.shape:
        return {"status": "dimension-mismatch"}, None
    x, y, width, height = region["rectPx"]
    if min(x, y) < 0 or min(width, height) <= 0 or x + width > reference.shape[1] or y + height > reference.shape[0]:
        raise ValueError(f"Invalid rectangle for {region_id}")
    crop = pixels[y:y + height, x:x + width]
    result = compare_pair(reference[y:y + height, x:x + width], crop, output, name, scorer)
    result["geometry"] = metadata_comparison(
        native["entry"].get("geometry", {}), capture["entry"].get("geometry", {}), region_id,
    )
    return result, crop


def summarize(rows):
    summary = {}
    for cohort in ("all", "tuning", "reserved"):
        group = [row for row in rows if cohort == "all" or row["cohort"] == cohort]
        variants = {}
        for variant in ("previous", "updated"):
            scores = [row[variant] for row in group]
            measured = [v["ssim"] for v in scores if v["status"] == "measured"]
            variants[variant] = {
                "statusCounts": dict(Counter(v["status"] for v in scores)),
                "meanSSIM": sum(measured) / len(measured) if measured else None,
                "minimumSSIM": min(measured) if measured else None,
            }
        summary[cohort] = {"declared": len(group), **variants}
    return summary


def run(previous, updated, platform, output, scorer=None, density=None):
    before, after = map(load_manifest, (previous, updated))
    if set(before) != set(after):
        raise ValueError("Fixture coverage changed between manifests")
    output.mkdir(parents=True, exist_ok=False)
    rows, provenance = [], {}
    for fixture_id, baseline in before.items():
        candidate = after[fixture_id]
        if baseline["regions"] != candidate["regions"]:
            raise ValueError(f"Region definitions changed for {fixture_id}")
        old_native = baseline["captures"].get(platform, {})
        new_native = candidate["captures"].get(platform, {})
        sha = native_hash(old_native, new_native, previous.parent, updated.parent)
        native_report, native_pixels = read_capture(old_native or None, previous.parent)
        native = {"entry": old_native, "report": native_report}
        provenance[fixture_id] = {"nativePngSha256": sha}
        runs = {}
        for label, fixture, path in (("previous", baseline, previous), ("updated", candidate, updated)):
            entry = fixture["captures"].get("mirage", {})
            report, pixels = read_capture(entry or None, path.parent)
            provenance[fixture_id][label] = report
            runs[label] = {"entry": entry, "report": report, "pixels": pixels}

        seen = set()
        for region in baseline["regions"]:
            if region["kind"] != "content":
                continue
            region_id = region["id"]
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", region_id) or region_id in seen:
                raise ValueError(f"Invalid or duplicate region: {region_id!r}")
            seen.add(region_id)
            name = f"{platform}-{fixture_id}-{region_id}"
            row = {"fixture": fixture_id, "region": region_id,
                   "cohort": "reserved" if region_id in RESERVED else "tuning"}
            crops = []
            for label, run in runs.items():
                row[label], crop = score_variant(
                    native, run, native_pixels, run["pixels"], region, f"{name}-{label}", output, scorer,
                )
                crops.append(crop)
            if all(crop is not None for crop in crops):
                x, y, width, height = region["rectPx"]
                row["ssimDelta"] = row["updated"]["ssim"] - row["previous"]["ssim"]
                old_lpips, new_lpips = (row[label]["lpips"] for label in ("previous", "updated"))
                if old_lpips["status"] == new_lpips["status"] == "measured":
                    row["lpipsDelta"] = new_lpips["value"] - old_lpips["value"]
                reference = native_pixels[y:y + height, x:x + width]
                row["overlay"] = directional_overlay(
                    output, name, reference, crops[1], region,
                    (old_native.get("geometry", {}), runs["updated"]["entry"].get("geometry", {})),
                    density,
                )
                row["comparison"] = panel(
                    output, name, reference, *crops,
                    (row["previous"]["heatmap"], row["updated"]["heatmap"]),
                )
            rows.append(row)

    report = {
        "schemaVersion": 1,
        "platform": platform,
        "previousManifestSha256": digest(previous),
        "updatedManifestSha256": digest(updated),
        "captures": provenance,
        "summaries": summarize(rows),
        "rows": rows,
    }
    (output / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("updated", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--platform", choices=PLATFORMS, required=True)
    parser.add_argument("--lpips", action="store_true")
    args = parser.parse_args()
    run(args.previous, args.updated, args.platform, args.output, lpips_scorer() if args.lpips else None)
