# SPDX-License-Identifier: MIT
"""Measure zlib on already-filtered scanlines from actual Mirage captures."""

import argparse
import hashlib
import io
import json
import math
import os
from pathlib import Path
import platform
import struct
import time
import zlib

from PIL import Image, __version__ as pillow_version


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PILLOW_PIN = "12.2.0"
SETTINGS = (
    ("level6-original-filters", 6, "original"),
    ("level1-original-filters", 1, "original"),
    ("level1-sub", 1, "sub"),
    ("level1-none", 1, "none"),
    ("level0-none", 0, "none"),
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_chunks(png):
    if not png.startswith(PNG_SIGNATURE):
        raise ValueError("Expected a PNG capture")
    offset = len(PNG_SIGNATURE)
    while offset < len(png):
        size, kind = struct.unpack_from(">I4s", png, offset)
        data = png[offset + 8:offset + 8 + size]
        stored_crc = struct.unpack_from(">I", png, offset + 8 + size)[0]
        if zlib.crc32(data, zlib.crc32(kind)) != stored_crc:
            raise ValueError(f"Invalid PNG chunk {kind!r}")
        yield kind, data
        offset += size + 12


def with_idat(chunks, compressed):
    buffer = io.BytesIO()
    buffer.write(PNG_SIGNATURE)
    inserted = False
    for kind, data in chunks:
        if kind == b"IDAT":
            if inserted:
                continue
            data = compressed
            inserted = True
        buffer.write(struct.pack(">I4s", len(data), kind))
        buffer.write(data)
        buffer.write(struct.pack(">I", zlib.crc32(data, zlib.crc32(kind))))
    return buffer.getvalue()


def decode(png):
    with Image.open(io.BytesIO(png)) as image:
        return image.size, image.convert("RGBA").tobytes()


def filter_rows(rgba, width, height):
    stride = width * 4
    none = bytearray()
    sub = bytearray()
    for y in range(height):
        row = rgba[y * stride:(y + 1) * stride]
        none.extend(b"\x00" + row)
        sub.extend(b"\x01" + row[:4])
        sub.extend((right - left) & 255 for right, left in zip(row[4:], row))
    return {"none": bytes(none), "sub": bytes(sub)}


def percentiles(milliseconds):
    ordered = sorted(milliseconds)
    return {f"p{p}": ordered[math.ceil(len(ordered) * p / 100) - 1] for p in (50, 95, 99)}


def benchmark(path, samples):
    png = path.read_bytes()
    chunks = list(read_chunks(png))
    kind, header = chunks[0]
    width, height, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", header)
    if kind != b"IHDR" or (depth, color, compression, filtering, interlace) != (8, 6, 0, 0, 0):
        raise ValueError(f"{path} must be an 8-bit, noninterlaced RGBA PNG")
    size, rgba = decode(png)
    if size != (width, height):
        raise ValueError(f"Unexpected decoder dimensions for {path}")
    scanlines = filter_rows(rgba, width, height)
    scanlines["original"] = zlib.decompress(b"".join(data for kind, data in chunks if kind == b"IDAT"))
    if any(len(data) != (width * 4 + 1) * height for data in scanlines.values()):
        raise ValueError(f"Unexpected scanline bytes for {path}")

    runs = [
        {"id": name, "level": level, "scanlineFilters": filter_name, "durationMs": []}
        for name, level, filter_name in SETTINGS
    ]
    expected = [
        zlib.compress(scanlines[filter_name], level)
        for _, level, filter_name in SETTINGS
    ]
    for index in range(samples):
        # Rotate order across samples to avoid always warming one setting before another.
        for offset in range(len(SETTINGS)):
            setting = (index + offset) % len(SETTINGS)
            _, level, filter_name = SETTINGS[setting]
            start = time.perf_counter_ns()
            result = zlib.compress(scanlines[filter_name], level)
            elapsed = (time.perf_counter_ns() - start) / 1_000_000
            if result != expected[setting]:
                raise ValueError(f"Compression repeated bytes differ for {path} setting {setting}")
            runs[setting]["durationMs"].append(elapsed)

    for run, compressed in zip(runs, expected):
        encoded = with_idat(chunks, compressed)
        if decode(encoded) != (size, rgba):
            raise ValueError(f"Decoded pixels differ for {path} {run['id']}")
        run.update({
            "sampleCount": samples,
            "percentilesMs": percentiles(run["durationMs"]),
            "pngBytes": len(encoded),
            "pngSha256": sha256(encoded),
            "deflateBytes": len(compressed),
            "repeatBytesMatch": True,
            "decodedRgbaMatch": True,
        })
    return {
        "input": str(path),
        "pixelSize": list(size),
        "inputPngBytes": len(png),
        "inputPngSha256": sha256(png),
        "decodedRgbaSha256": sha256(rgba),
        "scenarios": runs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zlib-version", required=True)
    parser.add_argument("--samples", type=int, default=105)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("captures", type=Path, nargs="+")
    args = parser.parse_args()
    if args.samples < 100:
        parser.error("At least 100 samples per setting are required")
    if pillow_version != PILLOW_PIN or zlib.ZLIB_RUNTIME_VERSION != args.zlib_version:
        parser.error(f"Expected Pillow {PILLOW_PIN}, zlib {args.zlib_version}")
    cpu = Path("/proc/cpuinfo").read_text().splitlines()
    report = {
        "schemaVersion": 1,
        "scope": "stdlib zlib deflate of prepared PNG scanlines, excluding filters, color conversion, PNG framing, rendering, and file I/O",
        "pillowVersion": pillow_version,
        "zlibVersion": zlib.ZLIB_VERSION,
        "zlibRuntimeVersion": zlib.ZLIB_RUNTIME_VERSION,
        "pythonVersion": platform.python_version(),
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "cpuModel": next(line.split(":", 1)[1].strip() for line in cpu if line.startswith("model name")),
        "cpuAffinity": sorted(os.sched_getaffinity(0)),
        "fixtures": [benchmark(capture, args.samples) for capture in args.captures],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
