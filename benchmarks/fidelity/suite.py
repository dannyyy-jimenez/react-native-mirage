#!/usr/bin/env python3
"""Render the public device fidelity sheets and assemble a capture manifest."""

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
    window = phone["window"]
    safe = phone["safeAreaInsets"]
    left = window["x"] + (10, 205)[index % 2]
    top = window["y"] + safe["top"] + 36 + (index // 2) * 140
    return left, top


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
    window = phone["window"]
    regions = []
    for index, name in enumerate(cases):
        left, top = card_origin(index, phone)
        regions.append({
            "id": name,
            "kind": "content",
            "rectPx": [round(value * scale) for value in (left + 10, top + 32, 167, 100)],
        })
    content_end = window["y"] + window["height"] - safe["bottom"]
    for position, top, height in (
        ("top", 0, window["y"] + safe["top"]),
        ("bottom", content_end, screen["height"] - content_end),
    ):
        if height <= 0:
            continue
        regions.append({
            "id": f"system-{position}",
            "kind": "system-chrome",
            "rectPx": [round(value * scale) for value in (0, top, screen["width"], height)],
        })
    return regions


def render(page_index, target, log, profile, density, persistent=False):
    env = dict(os.environ, MIRAGE_RENDER_MODE="device", MIRAGE_PIXEL_DENSITY=str(density),
               MIRAGE_WARM_RENDERS="1", MIRAGE_DEVICE_PROFILE=str(profile),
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
        if persistent:
            requests = "".join(json.dumps({"id": path.stem}) + "\n" for path in (
                target, target.with_stem(target.stem + "-repeat"),
            ))
            with log.open("w") as stream:
                result = subprocess.run(
                    [str(ROOT / "scripts/render.sh"), "--session", str(target.parent), str(fixture)],
                    cwd=ROOT, env=env, input=requests, text=True, stdout=subprocess.PIPE,
                    stderr=stream, check=False,
                )
            log.with_suffix(".session.jsonl").write_text(result.stdout)
            replies = [json.loads(line) for line in result.stdout.splitlines()]
            if result.returncode == 0 and sum(reply["type"] == "rendered" for reply in replies) != 2:
                with log.open("a") as stream:
                    stream.write(result.stdout)
                return 1
            return result.returncode
        with log.open("w") as stream:
            result = subprocess.run(
                [str(ROOT / "scripts/render.sh"), str(target), str(fixture)],
                cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, check=False,
            )
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--persistent", action="store_true")
    parser.add_argument("--profile", default=PROFILE, type=Path)
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--ios", type=Path, help="directory containing native iOS sheet PNGs")
    sources.add_argument("--android", type=Path, help="directory containing native Android sheet PNGs")
    args = parser.parse_args()
    profile = args.profile.resolve()
    phone = json.loads(profile.read_text())
    platform = phone["platform"]
    native_source = args.ios or args.android
    if (args.ios and platform != "ios") or (args.android and platform != "android"):
        parser.error("Native captures must match the device profile platform.")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    fixtures = []
    failed = False
    for page_index, page in enumerate(json.loads((SHEETS / "suite.json").read_text())):
        name = page["id"]
        png = output / f"mirage-{name}.png"
        log = output / f"{name}.log"
        exit_code = render(page_index, png, log, profile, phone["pixelDensity"], args.persistent)
        if exit_code or not png.is_file():
            failed = True
            mirage = {"status": "failed", "reason": f"Render exited {exit_code}; see {log.name}."}
        else:
            mirage = {"status": "captured", "png": png.name}
            if args.persistent:
                mirage["repeats"] = [png.with_stem(png.stem + "-repeat").name]
            if geometry := geometry_from_events(read_events(log), page["cases"], phone):
                mirage["geometry"] = geometry
            diagnostics = {
                case: {"status": "unsupported", "reason": UNSUPPORTED[case]}
                for case in page["cases"] if case in UNSUPPORTED
            }
            if diagnostics:
                mirage["regions"] = diagnostics
        native_capture = {"status": "unmeasured", "reason": "No native capture supplied for this sheet."}
        if native_source and (source := native_source / f"{name}.png").is_file():
            native = output / f"{platform}-{name}.png"
            shutil.copyfile(source, native)
            native_capture = {"status": "captured", "png": native.name}
            if (native_log := native_source / f"{name}.log").is_file():
                events = read_events(native_log)
            elif platform == "ios" and name == "typography" and (sidecar := native_source / "typography-metrics.json").is_file():
                metadata = json.loads(sidecar.read_text())
                expected = metadata["evidence"]["typographyPngSha256"]
                if hashlib.sha256(native.read_bytes()).hexdigest() != expected:
                    raise ValueError("iOS typography PNG does not match its metrics sidecar.")
                events = metadata["events"]
            elif platform == "android" and (metro_log := native_source / "metro.log").is_file():
                events = read_events(metro_log)
            else:
                events = []
            if geometry := geometry_from_events(events, page["cases"], phone):
                native_capture["geometry"] = geometry
        fixtures.append({
            "id": name,
            "regions": make_regions(page["cases"], phone["pixelDensity"], phone),
            "captures": {"mirage": mirage, platform: native_capture},
        })
    (output / "captures.json").write_text(json.dumps({"schemaVersion": 1, "fixtures": fixtures}, indent=2) + "\n")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
