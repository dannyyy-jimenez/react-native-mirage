#!/usr/bin/env python3
"""Render the public iPhone 16 Pro fidelity sheets and assemble a capture manifest."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SHEETS = ROOT / "fixtures" / "fidelity"
PROFILE = ROOT / "profiles" / "iphone-16-pro.json"
UNSUPPORTED = {
    "native-switch": "Mirage does not register a native Switch capture adapter.",
    "rtl-text": "Upstream Fantom does not implement general bidirectional script shaping.",
    "text-decoration": "Upstream Fantom does not paint these text decorations.",
}


def card_origin(index, phone):
    return (10, 205)[index % 2], phone["safeAreaInsets"]["top"] + 36 + (index // 2) * 140


def read_events(log):
    for line in log.read_text().splitlines():
        _, marker, payload = line.partition("MIRAGE_FIDELITY ")
        if marker:
            yield json.JSONDecoder().raw_decode(payload)[0]


def geometry_from_events(events, cases, phone):
    grouped = {}
    for event in events:
        grouped.setdefault(event["name"], {})[event["kind"]] = event["value"]

    geometry = {"boundsDp": {}, "baselineDp": {}, "lines": {}}
    for name, values in grouped.items():
        if name not in cases:
            continue
        lines = values.get("lines")
        if lines is not None:
            geometry["lines"][name] = [line["text"] for line in lines]
        layout = values.get("layout")
        if layout is None:
            continue
        left, top = card_origin(cases.index(name), phone)
        x, y = left + layout["x"], top + layout["y"]
        geometry["boundsDp"][name] = [x, y, x + layout["width"], y + layout["height"]]
        for index, line in enumerate(lines or []):
            geometry["baselineDp"][f"{name}/{index}"] = y + line["y"] + line["ascender"]
    return {field: values for field, values in geometry.items() if values}


def make_regions(cases, scale, phone):
    safe = phone["safeAreaInsets"]
    screen = phone["screen"]
    regions = []
    for index, name in enumerate(cases):
        left, top = card_origin(index, phone)
        regions.append({
            "id": name,
            "kind": "content",
            "rectPx": [value * scale for value in (left + 10, top + 32, 167, 100)],
        })
    for position, top, height in (
        ("top", 0, safe["top"]),
        ("bottom", screen["height"] - safe["bottom"], safe["bottom"]),
    ):
        regions.append({
            "id": f"system-{position}",
            "kind": "system-chrome",
            "rectPx": [value * scale for value in (0, top, screen["width"], height)],
        })
    return regions


def render(page_index, target, log):
    env = dict(os.environ, MIRAGE_RENDER_MODE="device", MIRAGE_PIXEL_DENSITY="3",
               MIRAGE_WARM_RENDERS="1", MIRAGE_DEVICE_PROFILE=str(PROFILE),
               MIRAGE_FLUSH_NATIVE_EVENTS="1")
    with tempfile.TemporaryDirectory(prefix="mirage-fidelity-sheet-") as directory:
        fixture = Path(directory)
        for name in ("Sheet.js", "suite.json", "asset.js"):
            shutil.copyfile(SHEETS / name, fixture / name)
        (fixture / "index.js").write_text(
            "import * as React from 'react';\n"
            "import Sheet from './Sheet';\n"
            f"export default function Screen() {{ return <Sheet pageIndex={{{page_index}}} />; }}\n"
        )
        with log.open("w") as stream:
            result = subprocess.run(
                [str(ROOT / "scripts/render.sh"), str(target), str(fixture)],
                cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, check=False,
            )
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ios", type=Path, help="directory with native structure.png, typography.png and components.png")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    phone = json.loads(PROFILE.read_text())
    fixtures = []
    failed = False
    for page_index, page in enumerate(json.loads((SHEETS / "suite.json").read_text())):
        name = page["id"]
        png = output / f"mirage-{name}.png"
        log = output / f"{name}.log"
        exit_code = render(page_index, png, log)
        if exit_code or not png.is_file():
            failed = True
            mirage = {"status": "failed", "reason": f"Render exited {exit_code}; see {log.name}."}
        else:
            mirage = {"status": "captured", "png": png.name}
            if geometry := geometry_from_events(read_events(log), page["cases"], phone):
                mirage["geometry"] = geometry
            diagnostics = {
                case: {"status": "unsupported", "reason": UNSUPPORTED[case]}
                for case in page["cases"] if case in UNSUPPORTED
            }
            if diagnostics:
                mirage["regions"] = diagnostics
        ios = {"status": "unmeasured", "reason": "No native capture supplied for this sheet."}
        if args.ios and (source := args.ios / f"{name}.png").is_file():
            native = output / f"ios-{name}.png"
            shutil.copyfile(source, native)
            ios = {"status": "captured", "png": native.name}
            if (native_log := args.ios / f"{name}.log").is_file():
                events = read_events(native_log)
            elif name == "typography" and (sidecar := args.ios / "typography-metrics.json").is_file():
                metadata = json.loads(sidecar.read_text())
                expected = metadata["evidence"]["typographyPngSha256"]
                if hashlib.sha256(native.read_bytes()).hexdigest() != expected:
                    raise ValueError("iOS typography PNG does not match its metrics sidecar.")
                events = metadata["events"]
            else:
                events = []
            if geometry := geometry_from_events(events, page["cases"], phone):
                ios["geometry"] = geometry
        fixtures.append({
            "id": name,
            "regions": make_regions(page["cases"], phone["pixelDensity"], phone),
            "captures": {"mirage": mirage, "ios": ios},
        })
    (output / "captures.json").write_text(json.dumps({"schemaVersion": 1, "fixtures": fixtures}, indent=2) + "\n")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
