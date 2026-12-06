#!/usr/bin/env python3
"""Package a local, offline comparison from an explicit public or private manifest."""

import argparse
import json
from pathlib import Path
import shutil


def build(manifest, output):
    source = manifest.resolve().parent
    data = json.loads(manifest.read_text())
    if data.get("visibility") not in {"public", "private"}:
        raise ValueError("Manifest must declare public or private visibility")
    output.mkdir(mode=0o700 if data["visibility"] == "private" else 0o755, parents=True, exist_ok=False)
    for index, case in enumerate(data["cases"]):
        for position, variant in enumerate(case["variants"]):
            for field in ("png", "heatmap", "layout", "raw"):
                if field not in variant:
                    continue
                path = (source / variant[field]).resolve(strict=True)
                if not path.is_relative_to(source) or not path.is_file():
                    raise ValueError("Evidence must be a file under the manifest directory")
                target = Path("evidence") / f"{index}-{position}-{field}{path.suffix}"
                (output / target).parent.mkdir(exist_ok=True)
                shutil.copyfile(path, output / target)
                variant[field] = target.as_posix()
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    template = Path(__file__).with_name("report.html").read_text()
    (output / "report.html").write_text(template.replace("/* MANIFEST */", payload, 1))
    (output / "results.json").write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.manifest, args.output)
