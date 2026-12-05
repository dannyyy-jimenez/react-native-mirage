#!/usr/bin/env python3
"""Verify exact custom faces against singleton renders and score native captures if supplied."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fidelity"))
from compare import load_pixels, ssim, visual_comparison
from parity_delta import panel

CASES = ("400", "500", "600", "700", "mixed")
SINGLETONS = {"500": "Medium", "600": "SemiBold"}


def crop(image, index, left=216):
    # Exclude the row label and surrounding app chrome. Both native columns
    # use a fixed 166 dp tile with the same 8 dp padding.
    top = 100 + index * 118
    return image[3 * (top + 26):3 * (top + 86), 3 * (left + 8):3 * (left + 158)]


def callback_rows(log):
    result = {}
    for line in log.read_text().splitlines():
        if "MIRAGE_LATO " not in line:
            continue
        row, _ = json.JSONDecoder().raw_decode(line.split("MIRAGE_LATO ", 1)[1])
        result.setdefault(row["id"], {})[row["kind"]] = row["value"]
    return result


def metrics(reference, image):
    delta = np.any(reference != image, axis=2)
    return {"ssim": ssim(reference, image), "changedPixelFraction": float(delta.mean())}


def measure(out, native):
    sources = ("legacy", "candidate", "repeat", *SINGLETONS.values())
    imgs = {name: load_pixels(out / f"{name}.png") for name in sources}
    events = {name: callback_rows(out / f"{name}.log") for name in sources}
    if any(pixels.shape[:2] != (2622, 1206) for pixels in imgs.values()):
        raise ValueError("Expected 1206×2622 pixels for every Linux capture")
    if (out / "candidate.png").read_bytes() != (out / "repeat.png").read_bytes():
        raise ValueError("Candidate PNG changed across independent runs")
    native_image = load_pixels(native, normalize_srgb=True) if native is not None else None
    if native_image is not None and native_image.shape != imgs["candidate"].shape:
        raise ValueError("The original native PNG must match the fixture dimensions")
    rows = {}
    for index, case in enumerate(CASES):
        legacy = crop(imgs["legacy"], index)
        candidate = crop(imgs["candidate"], index)
        equal = np.array_equal(legacy, candidate)
        if equal != (case in ("400", "700")):
            raise ValueError(f"Unexpected changed-pixel behavior for {case}")
        singleton = SINGLETONS.get(case)
        if singleton and not np.array_equal(candidate, crop(imgs[singleton], index)):
            raise ValueError(f"Candidate did not select the exact {singleton} face for {case}")
        event_key = f"family-{case}"
        row = {"legacyVsCandidate": metrics(legacy, candidate), "singleton": singleton,
               "legacyCallbacks": events["legacy"][event_key],
               "candidateCallbacks": events["candidate"][event_key]}
        if native_image is not None:
            family = crop(native_image, index)
            direct = crop(native_image, index, left=20)
            row.update(nativeStatus="measured", nativeLegacy=metrics(family, legacy),
                       nativeCandidate=metrics(family, candidate),
                       nativeFamilyVsDirect=metrics(direct, family),
                       exactFaceNativeLegacy=metrics(direct, legacy),
                       exactFaceNativeCandidate=metrics(direct, candidate))
            first = visual_comparison(family, legacy, out, f"{case}-legacy")[1]
            second = visual_comparison(family, candidate, out, f"{case}-candidate")[1]
            row["parityPanel"] = panel(out, case, family, legacy, candidate, [first, second])
        else:
            row.update(nativeStatus="unmeasured", reason="Native capture unavailable")
        rows[case] = row
    return {
        "schemaVersion": 1,
        "repeatIdentical": True,
        "linuxHashes": {name: sha256((out / f"{name}.png").read_bytes()).hexdigest()
                        for name in sources},
        "nativeHash": None if native is None else sha256(native.read_bytes()).hexdigest(),
        "cases": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--native", type=Path)
    args = parser.parse_args()
    (args.out / "weights.json").write_text(json.dumps(measure(args.out, args.native), indent=2) + "\n")


if __name__ == "__main__":
    main()
