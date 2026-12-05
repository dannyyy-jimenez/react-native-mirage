#!/usr/bin/env python3
"""Measure system HarfBuzz and FreeType advance probes in one process."""

import argparse
from contextlib import ExitStack
import ctypes as c
import json
import os
from pathlib import Path
import platform
from statistics import median
from time import perf_counter_ns

from harfbuzz_probe import load_shaper, shape
from numerical_positions import ROOT, digest, set_signature

CORPUS = ROOT / "artifacts/typography/numerical-positions/results.json"
MONO_TARGET = 2 << 16


def percentile(values, fraction):
    ordered = sorted(values)
    index = (len(ordered) - 1) * fraction
    start = int(index)
    return ordered[start] + (ordered[min(start + 1, len(ordered) - 1)] - ordered[start]) * (index - start)


def setup(stack, font_path, corpus):
    hb = load_shaper()
    ft = c.CDLL("libfreetype.so.6")
    handle = c.c_void_p
    init = set_signature(ft, "FT_Init_FreeType", c.c_int, c.POINTER(handle))
    new_face = set_signature(ft, "FT_New_Face", c.c_int, handle, c.c_char_p, c.c_long, c.POINTER(handle))
    done_face = set_signature(ft, "FT_Done_Face", c.c_int, handle)
    close = set_signature(ft, "FT_Done_FreeType", c.c_int, handle)
    set_size = set_signature(ft, "FT_Set_Pixel_Sizes", c.c_int, handle, c.c_uint, c.c_uint)
    get_advance = set_signature(ft, "FT_Get_Advance", c.c_int, handle, c.c_uint, c.c_int32, c.POINTER(c.c_long))
    version = set_signature(ft, "FT_Library_Version", None, handle, *([c.POINTER(c.c_int)] * 3))
    create_hb_ft = set_signature(hb, "hb_ft_font_create_referenced", handle, handle)
    set_load_flags = set_signature(hb, "hb_ft_font_set_load_flags", None, handle, c.c_int)
    reset = set_signature(hb, "hb_buffer_reset", None, handle)
    get_scale = set_signature(hb, "hb_font_get_scale", None, handle, c.POINTER(c.c_int), c.POINTER(c.c_int))

    blob = hb.hb_blob_create_from_file_or_fail(bytes(font_path))
    if not blob:
        raise ValueError(f"could not load {font_path}")
    stack.callback(hb.hb_blob_destroy, blob)
    ot_face = hb.hb_face_create(blob, 0)
    stack.callback(hb.hb_face_destroy, ot_face)
    ot_font = hb.hb_font_create(ot_face)
    stack.callback(hb.hb_font_destroy, ot_font)
    hb.hb_ot_font_set_funcs(ot_font)
    units = hb.hb_face_get_upem(ot_face)

    library = handle()
    if init(c.byref(library)):
        raise ValueError("could not initialize FreeType")
    stack.callback(close, library)
    version_fields = [c.c_int() for _ in range(3)]
    version(library, *(c.byref(x) for x in version_fields))

    def create_hinting_font(face, flags):
        font = create_hb_ft(face)
        set_load_flags(font, flags)
        return font

    density = corpus["density"]
    rows = corpus["androidWidthModels"]["rows"]
    faces, fonts = {}, {}
    for size in sorted({row["fontSizeDp"] for row in rows}):
        face = handle()
        if new_face(library, bytes(font_path), 0, c.byref(face)):
            raise ValueError(f"could not create face for {size} dp")
        stack.callback(done_face, face)
        if set_size(face, 0, size * density):
            raise ValueError(f"could not set face to {size * density} pixels")
        faces[size] = face
        for flags in (0, MONO_TARGET):
            font = create_hinting_font(face, flags)
            stack.callback(hb.hb_font_destroy, font)
            fonts[size, flags] = font

    lines = [(row["fontSizeDp"], row["text"].encode("utf-8")) for row in rows]
    glyph_keys = [(row["fontSizeDp"], glyph) for row in rows
                  for glyph in shape(hb, ot_font, units, row["fontSizeDp"], row["text"])["glyphs"]]
    buf = hb.hb_buffer_create()
    stack.callback(hb.hb_buffer_destroy, buf)

    def run_shape(font, utf8):
        reset(buf)
        hb.hb_buffer_add_utf8(buf, utf8, len(utf8), 0, len(utf8))
        hb.hb_buffer_guess_segment_properties(buf)
        hb.hb_shape(font, buf, None, 0)

    def warm_shape(flags, loops):
        for _ in range(loops):
            for size, utf8 in lines:
                run_shape(ot_font if flags is None else fonts[size, flags], utf8)

    def fresh_hb_font_shape(loops):
        for _ in range(loops):
            for size, utf8 in lines:
                font = create_hinting_font(faces[size], MONO_TARGET)
                try:
                    run_shape(font, utf8)
                finally:
                    hb.hb_font_destroy(font)

    advance = c.c_long()
    advance_ptr = c.byref(advance)

    def direct_advance(key):
        size, glyph = key
        if get_advance(faces[size], glyph, MONO_TARGET, advance_ptr):
            raise ValueError(f"could not load advance for glyph {glyph}")
        return advance.value

    memo = {key: direct_advance(key) for key in sorted(set(glyph_keys))}

    def advances(lookup, loops):
        total = 0
        for _ in range(loops):
            for key in glyph_keys:
                total += lookup(key)
        return total

    experiments = {
        "opentypeWarm": ("shape", len(lines), lambda n: warm_shape(None, n)),
        "physicalNormalWarm": ("shape", len(lines), lambda n: warm_shape(0, n)),
        "physicalMonoWarm": ("shape", len(lines), lambda n: warm_shape(MONO_TARGET, n)),
        "physicalMonoFreshHbFont": ("shape", len(lines), fresh_hb_font_shape),
        "directPhysicalMono": ("glyph advance", len(glyph_keys), lambda n: advances(direct_advance, n)),
        "memoizedPhysicalMono": ("glyph advance", len(glyph_keys), lambda n: advances(memo.__getitem__, n)),
    }
    for _, _, measure in experiments.values():
        measure(3)

    def hinted_width(font, size, utf8):
        x, y = c.c_int(), c.c_int()
        get_scale(font, c.byref(x), c.byref(y))
        return shape(hb, font, x.value, size, utf8.decode("utf-8"))["advanceDp"]

    for size, utf8 in lines:
        fresh = create_hinting_font(faces[size], MONO_TARGET)
        try:
            if hinted_width(fonts[size, MONO_TARGET], size, utf8) != hinted_width(fresh, size, utf8):
                raise ValueError("cached HarfBuzz advances changed a line width")
        finally:
            hb.hb_font_destroy(fresh)
    direct_sum, memo_sum = advances(direct_advance, 1), advances(memo.__getitem__, 1)
    if direct_sum != memo_sum:
        raise ValueError("the advance cache changed the corpus total")
    metadata = {"harfbuzz": hb.hb_version_string().decode(),
                "freetype": ".".join(str(n.value) for n in version_fields),
                "shapesPerPass": len(lines), "advancesPerPass": len(glyph_keys),
                "memoEntries": len(memo), "warmAndFreshMonoWidthsIdentical": True,
                "sumPhysicalAdvances16_16": direct_sum}
    return experiments, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--passes", type=int, default=200)
    args = parser.parse_args()
    if args.samples < 6 or args.passes < 1:
        parser.error("expected at least six samples and at least one corpus pass")

    corpus = json.loads(CORPUS.read_text())
    checksum = digest(args.font)
    if checksum != corpus["fontSha256"]["DejaVuSans.ttf"]:
        raise ValueError("font differs from the numerical fixture")
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    processors = [dict((key.strip(), value.strip()) for key, value in
                       (line.split(":", 1) for line in processor.splitlines() if ":" in line))
                  for processor in Path("/proc/cpuinfo").read_text().split("\n\n")]
    model = next((fields.get("model name") for fields in processors if fields.get("processor") == str(cpu)), None)

    with ExitStack() as stack:
        experiments, metadata = setup(stack, args.font, corpus)
        labels = list(experiments)
        elapsed = {label: [] for label in labels}
        for index in range(args.samples):
            start = index % len(labels)
            for name in labels[start:] + labels[:start]:
                _, _, measure = experiments[name]
                tick = perf_counter_ns()
                measure(args.passes)
                elapsed[name].append(perf_counter_ns() - tick)

    rows = {}
    for name, (unit, calls_per_pass, _) in experiments.items():
        count = calls_per_pass * args.passes
        normalized = [result / count / 1000 for result in elapsed[name]]
        rows[name] = {"unit": unit, "callsPerSample": count, "elapsedSamplesNs": elapsed[name],
                      "microsecondsPerCall": {"p50": median(normalized), "p95": percentile(normalized, 0.95),
                                              "p99": percentile(normalized, 0.99)}}
    result = {"schemaVersion": 1, "scope": "Python/ctypes microbenchmark with system libraries. No renderer timing.",
              "hardware": {"cpu": model, "affinity": [cpu], "kernel": platform.release()},
              "python": platform.python_version(), "fontSha256": checksum, "corpusSha256": digest(CORPUS),
              "density": corpus["density"], "samples": args.samples, "passesPerSample": args.passes,
              **metadata, "rows": rows}
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
