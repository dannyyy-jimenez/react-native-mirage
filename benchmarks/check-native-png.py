# SPDX-License-Identifier: MIT

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def pixels(path):
    with Image.open(path) as opened:
        if opened.format != "PNG" or opened.size != (1206, 2622):
            raise ValueError(f"Unexpected screenshot format or size in {path}")
        return opened.convert("RGBA").tobytes()


def main():
    report_path, output = map(Path, sys.argv[1:])
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    report = json.loads(report_path.read_text())
    baseline_path = Path("artifacts/iphone-16-pro.png")
    baseline_hash = sha256(baseline_path.read_bytes())
    baseline_pixels = pixels(baseline_path)
    results = []
    for row in report["results"]:
        setting = row["scenario"]["pngExperiment"]
        setting_id = setting["id"]
        if row["passed"] != row["attempted"] or row["phasesMs"]["session_host_to_png"]["count"] != 105:
            raise ValueError(f"Incomplete benchmark scenario {setting_id}")
        for phase in row["scenario"]["requiredPhases"]:
            if row["phasesMs"][phase]["count"] != 105:
                raise ValueError(f"Incomplete {phase} observations for {setting_id}")
        environment = {
            **os.environ,
            "MIRAGE_FANTOM_TESTER_DIR": os.environ["MIRAGE_FANTOM_RELEASE_DIR"],
            "MIRAGE_RENDER_MODE": "device",
            "MIRAGE_PIXEL_DENSITY": "3",
            "MIRAGE_PREVIEW_ENCODING": "baseline",
        }
        for variable in ("MIRAGE_DEVICE_PROFILE", "MIRAGE_PNG_LEVEL", "MIRAGE_PNG_FILTER"):
            environment.pop(variable, None)
        if setting_id != "default":
            environment["MIRAGE_PNG_LEVEL"] = str(setting["level"])
            environment["MIRAGE_PNG_FILTER"] = setting["filter"]
        capture_dir = output / setting_id
        subprocess.run(
            ["scripts/render.sh", "--session", str(capture_dir), "device"],
            input='{"id":"first"}\n{"id":"repeat"}\n',
            env=environment,
            text=True,
            stdout=subprocess.DEVNULL,
            check=True,
        )
        first, repeat = (capture_dir / f"{capture}.png" for capture in ("first", "repeat"))
        png = first.read_bytes()
        digest = sha256(png)
        samples = {sample["pngSha256"] for sample in row["samples"]}
        if samples != {digest} or sha256(repeat.read_bytes()) != digest:
            raise ValueError(f"Encoded bytes changed between repeats for {setting_id}")
        first_pixels = pixels(first)
        if first_pixels != baseline_pixels or pixels(repeat) != baseline_pixels:
            raise ValueError(f"Decoded pixels differ from the Milestone 0 baseline for {setting_id}")
        if setting_id == "default" and digest != baseline_hash:
            raise ValueError("Patched default encoder changed Milestone 0 encoded bytes")
        results.append({
            **setting,
            "pngBytes": len(png),
            "pngSha256": digest,
            "decodedRgbaSha256": sha256(first_pixels),
            "decodedPixelMatchWithBaseline": True,
            "encodedRepeatMatch": True,
        })
    if len(results) != 5:
        raise ValueError("Expected evidence for all five PNG settings")
    (output / "pixel-checks.json").write_text(json.dumps({
        "schemaVersion": 1,
        "baselinePngSha256": baseline_hash,
        "baselineWidth": 1206,
        "baselineHeight": 2622,
        "scenarios": results,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
