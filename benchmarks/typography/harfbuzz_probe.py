#!/usr/bin/env python3
"""Inspect OpenType shaping of the exact test font via system HarfBuzz."""

import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path


class Position(c.Structure):
    _fields_ = [("x_advance", c.c_int32), ("y_advance", c.c_int32),
                ("x_offset", c.c_int32), ("y_offset", c.c_int32), ("private_data", c.c_uint32)]


class Glyph(c.Structure):
    _fields_ = [("codepoint", c.c_uint32), ("mask", c.c_uint32), ("cluster", c.c_uint32),
                ("private_data1", c.c_uint32), ("private_data2", c.c_uint32)]


def load_shaper():
    library = c.CDLL("libharfbuzz.so.0")
    signatures = {
        "hb_version_string": (c.c_char_p, []),
        "hb_blob_create_from_file_or_fail": (c.c_void_p, [c.c_char_p]),
        "hb_blob_destroy": (None, [c.c_void_p]),
        "hb_face_create": (c.c_void_p, [c.c_void_p, c.c_uint]),
        "hb_face_get_upem": (c.c_uint, [c.c_void_p]),
        "hb_face_destroy": (None, [c.c_void_p]),
        "hb_font_create": (c.c_void_p, [c.c_void_p]),
        "hb_ot_font_set_funcs": (None, [c.c_void_p]),
        "hb_font_destroy": (None, [c.c_void_p]),
        "hb_buffer_create": (c.c_void_p, []),
        "hb_buffer_add_utf8": (None, [c.c_void_p, c.c_char_p, c.c_int, c.c_uint, c.c_int]),
        "hb_buffer_guess_segment_properties": (None, [c.c_void_p]),
        "hb_shape": (None, [c.c_void_p, c.c_void_p, c.c_void_p, c.c_uint]),
        "hb_buffer_get_glyph_positions": (c.POINTER(Position), [c.c_void_p, c.POINTER(c.c_uint)]),
        "hb_buffer_get_glyph_infos": (c.POINTER(Glyph), [c.c_void_p, c.POINTER(c.c_uint)]),
        "hb_buffer_destroy": (None, [c.c_void_p]),
    }
    for name, (result, arguments) in signatures.items():
        function = getattr(library, name)
        function.restype = result
        function.argtypes = arguments
    return library


def shape(library, font, units_per_em, size, content, *, include_advances=False):
    buffer = library.hb_buffer_create()
    try:
        utf8 = content.encode("utf-8")
        library.hb_buffer_add_utf8(buffer, utf8, len(utf8), 0, len(utf8))
        library.hb_buffer_guess_segment_properties(buffer)
        library.hb_shape(font, buffer, None, 0)
        length = c.c_uint()
        positions = library.hb_buffer_get_glyph_positions(buffer, c.byref(length))
        glyphs = library.hb_buffer_get_glyph_infos(buffer, c.byref(length))
        result = {
            "text": content,
            "glyphs": [glyphs[index].codepoint for index in range(length.value)],
            "clustersUtf8": [glyphs[index].cluster for index in range(length.value)],
            "advanceDp": sum(positions[index].x_advance for index in range(length.value)) * size / units_per_em,
        }
        if include_advances:
            result["glyphAdvancesDp"] = [
                positions[index].x_advance * size / units_per_em for index in range(length.value)
            ]
        return result
    finally:
        library.hb_buffer_destroy(buffer)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("text", nargs="+")
    parser.add_argument("--size", type=float, default=14)
    args = parser.parse_args()
    library = load_shaper()
    blob = library.hb_blob_create_from_file_or_fail(bytes(args.font))
    if not blob:
        raise ValueError(f"could not load {args.font}")
    face = library.hb_face_create(blob, 0)
    font = library.hb_font_create(face)
    try:
        library.hb_ot_font_set_funcs(font)
        units_per_em = library.hb_face_get_upem(face)
        report = {
            "harfbuzz": library.hb_version_string().decode(),
            "fontSha256": hashlib.sha256(args.font.read_bytes()).hexdigest(),
            "sizeDp": args.size,
            "measurements": [shape(library, font, units_per_em, args.size, text) for text in args.text],
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
    finally:
        library.hb_font_destroy(font)
        library.hb_face_destroy(face)
        library.hb_blob_destroy(blob)


if __name__ == "__main__":
    main()
