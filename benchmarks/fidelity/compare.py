#!/usr/bin/env python3
"""Compare independently captured screenshot sets and platform geometry."""

import argparse
import hashlib
import io
import json
import re
import struct
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageCms

RENDERERS = ("fantom", "react-native-web", "rn-quick-render", "mirage")
PLATFORMS = ("ios", "android")
CAPTURE_STATUSES = ("captured", "failed", "unsupported", "unmeasured")


def load_pixels(path, *, normalize_srgb=False):
    with Image.open(path) as image:
        if image.format != "PNG":
            raise ValueError(f"expected PNG at {path}")
        rgba = image.convert("RGBA")
        if normalize_srgb and (profile := image.info.get("icc_profile")):
            source = ImageCms.getOpenProfile(io.BytesIO(profile))
            destination = ImageCms.createProfile("sRGB")
            channels = image if image.mode in ("L", "LA") else rgba
            rgba = ImageCms.profileToProfile(channels, source, destination, outputMode="RGB")
            rgba.putalpha(image.convert("RGBA").getchannel("A"))
        return np.array(rgba)


def pixel_hash(pixels):
    height, width, _ = pixels.shape
    return hashlib.sha256(struct.pack(">II", width, height) + pixels.tobytes()).hexdigest()


def window_mean(array, width):
    summed = np.pad(array, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return (
        summed[width:, width:] - summed[:-width, width:]
        - summed[width:, :-width] + summed[:-width, :-width]
    ) / (width * width)


def ssim(first, second):
    width = min(7, *first.shape[:2])
    width -= (width + 1) % 2
    c1, c2 = 0.01**2, 0.03**2
    results = []
    for channel in range(4):
        x, y = first[:, :, channel] / 255, second[:, :, channel] / 255
        mx, my = window_mean(x, width), window_mean(y, width)
        if width == 1:
            results.append(((2 * mx * my + c1) / (mx**2 + my**2 + c1)).mean())
            continue
        correction = width**2 / (width**2 - 1)
        vx = (window_mean(x * x, width) - mx**2) * correction
        vy = (window_mean(y * y, width) - my**2) * correction
        cov = (window_mean(x * y, width) - mx * my) * correction
        score = ((2 * mx * my + c1) * (2 * cov + c2)) / (
            (mx**2 + my**2 + c1) * (vx + vy + c2)
        )
        results.append(score.mean())
    return float(np.clip(np.mean(results), -1, 1))


def lpips_scorer():
    import torch
    import lpips

    torch.set_num_threads(1)
    model = lpips.LPIPS(net="alex", verbose=False).cpu().eval()

    def score(first, second):
        tensors = []
        for pixels in (first, second):
            rgba = pixels.astype(np.float32) / 255
            alpha = rgba[:, :, 3:4]
            rgb = rgba[:, :, :3] * alpha + (1 - alpha)
            tensors.append(torch.from_numpy(rgb).permute(2, 0, 1).unsqueeze(0) * 2 - 1)
        with torch.inference_mode():
            return model(*tensors).item()

    return score


def metadata_comparison(reference, candidate, region=None):
    def included(key):
        return region is None or key == region or key.startswith(region + "/")

    def deviation(left, right):
        if len(left) != len(right):
            raise ValueError("coordinate counts differ")
        return max(abs(a - b) for a, b in zip(left, right, strict=True))

    comparators = {
        "boundsDp": deviation,
        "baselineDp": lambda left, right: abs(left - right),
        "lines": lambda left, right: left == right,
        "cropSourcePx": deviation,
        "solidRGBA": lambda left, right: left == right,
    }
    result = {}
    for name, compare in comparators.items():
        left, right = reference.get(name, {}), candidate.get(name, {})
        result[name] = {
            key: {"status": "measured", "value": compare(left[key], right[key])}
            if key in left and key in right else {"status": "unmeasured"}
            for key in sorted(left.keys() | right.keys()) if included(key)
        }
    return result


def visual_comparison(reference, candidate, output, name):
    height = max(reference.shape[0], candidate.shape[0])
    width = max(reference.shape[1], candidate.shape[1])
    panel = Image.new("RGBA", (width * 2 + 4, height), (96, 96, 96, 255))
    panel.paste(Image.fromarray(reference), (0, 0))
    panel.paste(Image.fromarray(candidate), (width + 4, 0))
    panel_path = f"{name}-side-by-side.png"
    panel.save(output / panel_path)

    heatmap = np.full((height, width, 3), (255, 0, 255), dtype=np.uint8)
    common_height = min(reference.shape[0], candidate.shape[0])
    common_width = min(reference.shape[1], candidate.shape[1])
    ref = reference[:common_height, :common_width].astype(np.int16)
    got = candidate[:common_height, :common_width].astype(np.int16)
    error = np.abs(ref - got)
    heatmap[:common_height, :common_width] = 0
    heatmap[:common_height, :common_width, 0] = error.max(axis=2)
    heatmap_path = f"{name}-heatmap.png"
    Image.fromarray(heatmap).save(output / heatmap_path)
    return panel_path, heatmap_path, error


def read_capture(entry, root):
    if entry is None:
        return {"status": "unmeasured", "reason": "capture absent"}, None
    status = entry["status"]
    if status not in CAPTURE_STATUSES:
        raise ValueError(f"invalid capture status {status!r}")
    if status != "captured":
        return {"status": status, "reason": entry["reason"]}, None

    try:
        path = root / entry["png"]
        digest = pixel_hash(load_pixels(path))
        pixels = load_pixels(path, normalize_srgb=True)
        hashes = [digest, *(pixel_hash(load_pixels(root / path)) for path in entry.get("repeats", []))]
    except (OSError, ValueError, ImageCms.PyCMSError) as error:
        return {"status": "failed", "reason": str(error)}, None

    return {
        "status": status,
        "pixelHash": digest,
        "determinism": {
            "status": "measured" if len(hashes) >= 2 else "unmeasured",
            "hashes": hashes,
            "identical": len(set(hashes)) == 1 if len(hashes) >= 2 else None,
        },
    }, pixels


def compare_pair(reference, candidate, output, name, scorer):
    panel, heatmap, error = visual_comparison(reference, candidate, output, name)
    artifacts = {"sideBySide": panel, "heatmap": heatmap}
    if reference.shape != candidate.shape:
        return {"status": "dimension-mismatch", **artifacts}

    lpips_result = {"status": "unmeasured", "reason": "LPIPS disabled"}
    if scorer and min(reference.shape[:2]) < 32:
        lpips_result = {"status": "unmeasured", "reason": "LPIPS needs both dimensions >= 32 px"}
    elif scorer:
        lpips_result = {"status": "measured", "value": scorer(reference, candidate)}

    changed = np.count_nonzero(error.max(axis=2))
    return {
        "status": "measured",
        "ssim": ssim(reference, candidate),
        "lpips": lpips_result,
        "changedPixels": int(changed),
        "totalPixels": int(error.shape[0] * error.shape[1]),
        "meanAbsoluteChannelError": float(error.mean()),
        "maxAbsoluteChannelError": int(error.max()),
        **artifacts,
    }


def run(manifest_path, output, scorer):
    manifest = json.loads(manifest_path.read_text())
    if manifest["schemaVersion"] != 1:
        raise ValueError("unsupported manifest schemaVersion")
    root = manifest_path.parent
    output.mkdir(parents=True, exist_ok=True)
    references = (*PLATFORMS, "fantom")
    rows = []
    captures = []
    fixture_ids = set()
    for fixture in manifest["fixtures"]:
        fixture_id = fixture["id"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", fixture_id) or fixture_id in fixture_ids:
            raise ValueError(f"invalid or duplicate fixture id {fixture_id!r}")
        fixture_ids.add(fixture_id)
        entries = fixture.get("captures", {})
        available = {}
        for source in (*PLATFORMS, *RENDERERS):
            report, pixels = read_capture(entries.get(source), root)
            captures.append({"fixture": fixture_id, "source": source, **report})
            available[source] = (report, pixels)

        regions = fixture.get("regions", [])
        region_ids = set()
        for region in regions:
            region_id = region["id"]
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", region_id) or region_id in region_ids:
                raise ValueError(f"invalid or duplicate region id {region_id!r} in {fixture_id}")
            region_ids.add(region_id)
            if region["kind"] not in ("content", "system-chrome"):
                raise ValueError(f"invalid region kind in {fixture_id}/{region_id}")
            x, y, width, height = region["rectPx"]
            if any(type(value) is not int for value in (x, y, width, height)) or min(x, y) < 0 or min(width, height) <= 0:
                raise ValueError(f"invalid region rectangle in {fixture_id}/{region_id}")
        for entry in entries.values():
            for region_id, diagnostic in entry.get("regions", {}).items():
                if region_id not in region_ids or diagnostic["status"] not in ("unsupported", "failed", "unmeasured") or not diagnostic["reason"]:
                    raise ValueError(f"invalid diagnostic for {fixture_id}/{region_id}")

        for reference_source in references:
            for renderer in RENDERERS:
                if renderer == reference_source:
                    continue
                baseline, reference = available[reference_source]
                render, candidate = available[renderer]
                for region in [None, *regions]:
                    reference_status = baseline
                    renderer_status = render
                    label = f"{fixture_id}-{reference_source}-{renderer}"
                    row = {
                        "fixture": fixture_id,
                        "referenceSource": reference_source,
                        "renderer": renderer,
                    }
                    if region:
                        region_id = region["id"]
                        label += f"-region-{region_id}"
                        row.update(region=region_id, regionKind=region["kind"], rectPx=region["rectPx"])
                        if baseline["status"] == "captured":
                            reference_status = entries[reference_source].get("regions", {}).get(region_id, baseline)
                        if render["status"] == "captured":
                            renderer_status = entries[renderer].get("regions", {}).get(region_id, render)
                    row["referenceStatus"] = reference_status["status"]
                    row["rendererStatus"] = renderer_status["status"]
                    if "reason" in reference_status:
                        row["referenceReason"] = reference_status["reason"]
                    if "reason" in renderer_status:
                        row["rendererReason"] = renderer_status["reason"]

                    if renderer_status["status"] in ("failed", "unsupported"):
                        row["status"] = renderer_status["status"]
                    elif reference_status["status"] != "captured" or renderer_status["status"] != "captured":
                        row["status"] = "unmeasured"
                    elif not region:
                        row.update(compare_pair(reference, candidate, output, label, scorer))
                        row["geometry"] = metadata_comparison(
                            entries[reference_source].get("geometry", {}), entries[renderer].get("geometry", {})
                        )
                    elif reference.shape != candidate.shape:
                        row["status"] = "dimension-mismatch"
                    else:
                        x, y, width, height = region["rectPx"]
                        if x + width > reference.shape[1] or y + height > reference.shape[0]:
                            row["status"] = "invalid-region"
                        else:
                            selection = np.s_[y:y + height, x:x + width]
                            row.update(compare_pair(reference[selection], candidate[selection], output, label, scorer))
                            row["geometry"] = metadata_comparison(
                                entries[reference_source].get("geometry", {}),
                                entries[renderer].get("geometry", {}),
                                region_id,
                            )
                    rows.append(row)

    summaries = []
    groups = [("full-frame", [row for row in rows if "region" not in row])]
    for kind in ("content", "system-chrome"):
        group = [row for row in rows if row.get("regionKind") == kind]
        if group:
            groups.append((kind, group))
    for kind, group in groups:
        for reference_source in references:
            for renderer in RENDERERS:
                if renderer == reference_source:
                    continue
                samples = [row for row in group
                           if row["referenceSource"] == reference_source and row["renderer"] == renderer]
                measured = [row for row in samples if row["status"] == "measured"]
                lpips_scores = [row["lpips"]["value"] for row in measured if row["lpips"]["status"] == "measured"]
                total_pixels = sum(row["totalPixels"] for row in measured)
                summaries.append({
                    "referenceSource": reference_source,
                    "renderer": renderer,
                    "fixtureCount": len({row["fixture"] for row in samples}),
                    "regionKind": kind,
                    "sampleCount": len(samples),
                    "statusCounts": dict(Counter(row["status"] for row in samples)),
                    "meanSSIM": float(np.mean([row["ssim"] for row in measured])) if measured else None,
                    "lpipsCount": len(lpips_scores),
                    "meanLPIPS": float(np.mean(lpips_scores)) if lpips_scores else None,
                    "comparedPixels": total_pixels,
                    "changedPixelFraction": sum(row["changedPixels"] for row in measured) / total_pixels if total_pixels else None,
                })

    report = {
        "schemaVersion": 1,
        "fixtureCount": len(fixture_ids),
        "comparisonCount": len(rows),
        "statusCounts": dict(Counter(row["status"] for row in rows)),
        "captureStatusCounts": dict(Counter(capture["status"] for capture in captures)),
        "captures": captures,
        "comparisons": rows,
        "summaries": summaries,
    }
    (output / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--lpips", action="store_true")
    args = parser.parse_args()
    run(args.manifest, args.output, lpips_scorer() if args.lpips else None)
