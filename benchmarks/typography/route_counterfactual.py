#!/usr/bin/env python3
"""Exercise the native dispatch predicate and replay archived reference scores."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import mean
import subprocess
import tempfile
from zipfile import ZipFile

BASE = "a-default"
PARAGRAPH = "c-skparagraph"
ARCHIVE_SHA256 = "897fb291051d59eac5e6eb54ad4681d4043dbcc4b30abb9912ffb47beb8d925d"
PATCH = Path(__file__).resolve().parents[2] / "experiments/typography/skparagraph-backend.patch"
HOST = """#include <algorithm>
#include <cstdlib>
#include <cstdint>
#include <iostream>
#include <limits>
#include <mutex>
#include <string>
#include <string_view>
#include <vector>
#include <unicode/uchar.h>
#include <unicode/uscript.h>
#include <unicode/utf8.h>

enum class WritingDirection {{ Natural, RightToLeft }};
enum class LayoutDirection {{ Undefined, RightToLeft }};
struct TextAttributes {{
  WritingDirection baseWritingDirection = WritingDirection::Natural;
  LayoutDirection layoutDirection = LayoutDirection::Undefined;
  std::string fontFamily;
}};
struct Fragment {{
  std::string string;
  TextAttributes textAttributes;
}};
struct AttributedString {{
  std::vector<Fragment> fragments;
  const auto& getFragments() const {{ return fragments; }}
}};
struct Font {{
  std::string family;
}};
struct FontRegistry {{
  std::mutex mutex;
  std::vector<Font> fonts{{{{"DejaVu Sans"}}, {{"M PLUS 1p"}}, {{"Noto Emoji"}}, {{"Lato"}}}};
}};
FontRegistry& fontRegistry() {{
  static FontRegistry registry;
  return registry;
}}
void reportSkParagraph(std::string_view, std::string_view) {{}}

{router}

int main(int argc, char** argv) {{
  for (int i = 1; i + 2 < argc; i += 3) {{
    Fragment fragment{{.string = argv[i], .textAttributes = {{}}}};
    fragment.textAttributes.fontFamily = argv[i + 1];
    if (std::string_view(argv[i + 2]) == "rtl") {{
      fragment.textAttributes.baseWritingDirection = WritingDirection::RightToLeft;
    }}
    std::cout << routeToSkParagraph(AttributedString{{{{fragment}}}}) << '\\n';
  }}
}}
"""
CONTROLS = {
    "office affine": False,
    "Départ — 07 · Ø": False,
    "Μιράζ Текст": False,
    "": False,
    "مَرحَبًا": True,
    "עברית": True,
    "Å": True,
    "日": True,
    "ไทย": True,
    "“A\u202eB”": True,
    "👩‍💻": True,
    "🇯🇵": True,
    "👍🏽": True,
}


def compile_probe(directory, icu_headers, icu_library):
    patch = PATCH.read_text()
    body = patch.split("\n+bool needsComplexText", 1)[1].split("\n+std::optional<TextLayout> layoutWithSkParagraph", 1)[0]
    router = "bool needsComplexText" + "\n".join(line.removeprefix("+") for line in body.split("\n"))
    source = directory / "route.cpp"
    program = directory / "route"
    source.write_text(HOST.format(router=router))
    subprocess.run([
        "c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "-O2", "-I", str(icu_headers),
        str(source), str(icu_library), "-Wl,--disable-new-dtags,-rpath," + str(icu_library.parent), "-o", str(program),
    ], check=True)
    return program


def probe(program, inputs, route):
    env = os.environ | {"MIRAGE_TEST_SKPARAGRAPH_ROUTE": route}
    args = [value for item in inputs for value in item]
    completed = subprocess.run([str(program), *args], env=env, check=True, text=True, stdout=subprocess.PIPE)
    verdicts = completed.stdout.splitlines()
    assert len(verdicts) == len(inputs)
    return [verdict == "1" for verdict in verdicts]


def summarize(rows, field):
    scores = [row[field] for row in rows if row[field]["status"] == "measured"]
    result = {
        "counts": dict(Counter(row[field]["status"] for row in rows)),
        "meanSsim": mean(score["ssim"] for score in scores),
        "meanLpips": mean(score["lpips"]["value"] for score in scores),
    }
    return result


def replay(archive, program, platform):
    def read(mode, filename):
        return json.loads(archive.read(f"{mode}/{filename}"))

    frozen_file = f"frozen/{platform}/comparison/results.json"
    a_rows = read(BASE, frozen_file)["rows"]
    c_rows = read(PARAGRAPH, frozen_file)["rows"]
    assert [row["region"] for row in a_rows] == [row["region"] for row in c_rows]
    # The only non-Western specimen in the frozen JSX is the already-unsupported RTL
    # case. Preserve every frozen status in the fixed historical denominator.
    frozen = {
        "A": summarize(a_rows, "updated"),
        "C0": summarize(c_rows, "updated"),
        "H_replay": summarize(a_rows, "updated"),
        "H2_replay": summarize(a_rows, "updated"),
        "note": "Static fixture source inspection predicts legacy on measured cases. No hybrid screenshot was rendered.",
    }
    sheet_file = f"paragraph-{platform}/native-comparison.json"
    controls = read(BASE, sheet_file)["cases"]
    candidate = read(PARAGRAPH, sheet_file)["cases"]
    assert [row["case"] for row in controls] == [row["case"] for row in candidate]
    # Native logical line texts are a fixed text proxy. The route ignores line
    # boundaries, and the archived cases are independent fixed-position boxes.
    inputs = []
    for row in controls:
        sentence = "".join(row["nativeGeometry"]["lineBreaks"])
        font = {"japanese-wrap": "M PLUS 1p", "emoji-zwj": "Noto Emoji"}.get(row["case"], "DejaVu Sans")
        direction = "rtl" if row["case"] in ("arabic-shaping", "hebrew") else ""
        inputs.append((sentence, font, direction))
    rows_by_mode = {"A": controls, "C0": candidate}
    selected_modes = {}
    for label, route in (("H_replay", "complex"), ("H2_replay", "complex-or-explicit-font")):
        choices = probe(program, inputs, route)
        rows_by_mode[label] = [routed if choice else stock for stock, routed, choice in zip(controls, candidate, choices, strict=True)]
        selected_modes[label] = ["C0" if choice else "A" for choice in choices]
    cases = [
        {"case": row["case"], "holdout": row["cohort"] == "holdout",
         "selectedArchivedModes": {mode: choices[index] for mode, choices in selected_modes.items()},
         "archivedComparisons": {mode: rows[index]["comparison"] for mode, rows in rows_by_mode.items()},
         "lineBreaksEqual": {mode: rows[index]["lineBreaksEqual"] for mode, rows in rows_by_mode.items()}}
        for index, row in enumerate(controls)
    ]
    paragraph = {
        label: summarize(rows, "comparison") | {
            "exactLineArrays": sum(row["lineBreaksEqual"] is True for row in rows),
            "holdoutMeanSsim": mean(row["comparison"]["ssim"] for row in rows if row["cohort"] == "holdout"),
        }
        for label, rows in rows_by_mode.items()
    }
    return {"frozen": frozen, "paragraph": paragraph, "paragraphSelection": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--icu-headers", required=True, type=Path)
    parser.add_argument("--icu-library", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    assert sha256(args.archive.read_bytes()).hexdigest() == ARCHIVE_SHA256
    with tempfile.TemporaryDirectory() as scratch, ZipFile(args.archive) as archive:
        program = compile_probe(Path(scratch), args.icu_headers.resolve(), args.icu_library.resolve())
        verdicts = probe(program, [(text, "", "") for text in CONTROLS], "complex")
        assert verdicts == list(CONTROLS.values()), dict(zip(CONTROLS, verdicts))
        explicit = [("office affine", "Lato", ""), ("office affine", "Unknown family", ""),
                    ("office affine", "", ""), ("123", "", "rtl"), ("日", "Unknown family", "")]
        assert probe(program, explicit, "complex") == [False, False, False, True, True]
        assert probe(program, explicit, "complex-or-explicit-font") == [True, False, False, True, True]
        assert probe(program, explicit, "") == [True] * len(explicit)
        results = {platform: replay(archive, program, platform) for platform in ("ios", "android")}
    report = {
        "schemaVersion": 1,
        "status": "counterfactual-only",
        "archiveSha256": ARCHIVE_SHA256,
        "predicateChecks": dict(zip(CONTROLS, verdicts)),
        "registryAndDirectionChecks": 15,
        "nativeHybridCapture": "unmeasured",
        "newRuntimeLatency": "unmeasured",
        "results": results,
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
