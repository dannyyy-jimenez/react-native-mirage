#!/usr/bin/env python3
"""Inspect ICU UTF-16 breakpoints and bidi runs without changing Fantom."""

import argparse
import ctypes as c
from ctypes.util import find_library
import json


def bind_icu():
    soname = find_library("icuuc")
    if not soname:
        raise RuntimeError("ICU common library is unavailable")
    library = c.CDLL(soname)
    suffix = soname.rsplit(".", 1)[-1]
    signatures = {
        "ubrk_open": (c.c_void_p, [c.c_int, c.c_char_p, c.c_void_p, c.c_int32, c.c_void_p]),
        "ubrk_next": (c.c_int32, [c.c_void_p]),
        "ubrk_close": (None, [c.c_void_p]),
        "ubidi_open": (c.c_void_p, []),
        "ubidi_setPara": (None, [c.c_void_p, c.c_void_p, c.c_int32, c.c_uint8, c.c_void_p, c.c_void_p]),
        "ubidi_countRuns": (c.c_int32, [c.c_void_p, c.c_void_p]),
        "ubidi_getVisualRun": (c.c_int, [c.c_void_p, c.c_int32, c.c_void_p, c.c_void_p]),
        "ubidi_close": (None, [c.c_void_p]),
        "u_getVersion": (None, [c.c_void_p]),
    }
    functions = {}
    for name, (result, args) in signatures.items():
        fn = getattr(library, f"{name}_{suffix}")
        fn.restype, fn.argtypes = result, args
        functions[name] = fn
    return functions


def check(error):
    if error.value > 0:
        raise RuntimeError(f"ICU reported error {error.value}")


def report(api, text, locale):
    utf16 = text.encode("utf-16-le")
    size = len(utf16) // 2
    units = (c.c_uint16 * size).from_buffer_copy(utf16)
    result = {"text": text}
    for name, kind in (("graphemeBreaksUtf16", 0), ("lineBreaksUtf16", 2)):
        error = c.c_int32()
        iterator = api["ubrk_open"](kind, locale.encode("ascii"), units, size, c.byref(error))
        try:
            check(error)
            offsets = [0]
            while (end := api["ubrk_next"](iterator)) != -1:
                offsets.append(end)
            result[name] = offsets
        finally:
            api["ubrk_close"](iterator)
    bidi = api["ubidi_open"]()
    try:
        error = c.c_int32()
        api["ubidi_setPara"](bidi, units, size, 0xfe, None, c.byref(error))
        check(error)
        count = api["ubidi_countRuns"](bidi, c.byref(error))
        check(error)
        runs = []
        for index in range(count):
            start, length = c.c_int32(), c.c_int32()
            direction = api["ubidi_getVisualRun"](bidi, index, c.byref(start), c.byref(length))
            begin, stop = start.value * 2, (start.value + length.value) * 2
            runs.append({"startUtf16": start.value, "lengthUtf16": length.value,
                         "direction": "rtl" if direction == 1 else "ltr",
                         "text": utf16[begin:stop].decode("utf-16-le")})
        result["visualRuns"] = runs
    finally:
        api["ubidi_close"](bidi)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", nargs="+")
    parser.add_argument("--locale", default="en_US")
    args = parser.parse_args()
    api = bind_icu()
    version = (c.c_uint8 * 4)()
    api["u_getVersion"](version)
    print(json.dumps({"icu": ".".join(map(str, version[:2])), "locale": args.locale,
                      "samples": [report(api, text, args.locale) for text in args.text]},
                     indent=2, ensure_ascii=False))
