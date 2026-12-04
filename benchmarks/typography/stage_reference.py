#!/usr/bin/env python3
"""Stage the public specimen and exact Fantom fonts into the native test app."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
FONT_HASHES = {
    "DejaVuSans.ttf": "7da195a74c55bef988d0d48f9508bd5d849425c1770dba5d7bfc6ce9ed848954",
    "DejaVuSans-Bold.ttf": "e6476c1b80502924294eed40894c5b18e06c181444ca953e5334262df9c27724",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font_package", type=Path)
    parser.add_argument("reference_app", type=Path)
    args = parser.parse_args()
    package = args.font_package
    app = args.reference_app
    if json.loads((package / "package.json").read_text())["version"] != "2.37.3":
        raise ValueError("expected dejavu-fonts-ttf 2.37.3")
    for name, digest in FONT_HASHES.items():
        if hashlib.sha256((package / "ttf" / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"unexpected bytes for {name}")
    for name in FONT_HASHES:
        shutil.copyfile(package / "ttf" / name, app / name)
    shutil.copyfile(package / "LICENSE", app / "DejaVu-LICENSE")
    shutil.copyfile(ROOT / "fixtures" / "typography" / "Specimen.js", app / "Specimen.js")
    shutil.copyfile(ROOT / "reference" / "typography" / "App.js", app / "App.js")


if __name__ == "__main__":
    main()
