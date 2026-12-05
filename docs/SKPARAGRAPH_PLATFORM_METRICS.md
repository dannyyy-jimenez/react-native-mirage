# Platform typography metrics experiment

The two opt-in policies apply within the SkParagraph backend. Default Fantom
and unmodified SkParagraph remain available as controls. Enable SkParagraph
with `MIRAGE_TEST_SKPARAGRAPH=1` and select either policy independently.

| Flag | Policy |
| --- | --- |
| `MIRAGE_TEST_SKPARAGRAPH_ANDROID_PADDING=1` | On an Android device profile, extend the first and last line to the usable font bounds of the shaped runs when `includeFontPadding` is enabled. |
| `MIRAGE_TEST_SKPARAGRAPH_NO_FONT_LEADING=1` | For an explicitly registered font with positive leading and no explicit line height, use its ascent and descent as the run height through SkParagraph's height override. |

Android padding extends the measured paragraph height, shifts the painted
paragraph by the top padding, and adjusts first/last line callbacks. Interior
line heights and line breaking remain controlled by SkParagraph. Paragraphs
with explicit line height keep the existing path. This approximation leaves
Android pixel rounding, padding for empty edge lines, and combinations with
explicit line height for separate controlled comparisons.

The leading experiment consults the primary requested face. It cannot tell
whether particular glyphs will use a different fallback face before shaping.
Mixed-font and fallback cases therefore need inspection alongside the intended
same-font gain. A positive outcome on Japanese alone is insufficient for
enabling this policy by default.

## Evidence motivating the experiments

At 20 dp, the pinned DejaVu Sans font's global top is 24.648 dp from
`head.yMax`, with ascent 18.564 dp from `hhea.ascent`. Their difference is
6.084 dp. The frozen same-font reference shows about 6.10 dp of additional
first-line baseline offset on Android. Padding the paragraph bounds avoids
imposing that first-line correction on every line.

At 20 dp, the pinned M PLUS 1p font's ascent and descent sum to 27.9 dp.
Its hhea line gap contributes another 1.8 dp when used. The frozen three-line
Japanese specimen has a 27.9 dp native line height on iOS and a comparable
Android line height. The integrated SkParagraph comparison already matches
the native line breaks, but its iOS baseline deviations grow from 1.2 dp on
the first line to 5.4 dp on the third. SkParagraph's pinned `Run::calculateMetrics`
adds half the font leading to ascent and descent. A height override that
distributes the correction evenly targets this specific difference without
altering wrapping.

Source patch application is verified against the pinned Fantom plus the
existing font weight and platform policies. Fidelity, determinism, and
runtime impact of the new flags require a compiled paired benchmark before
approval. Compare each flag alone and both together against unmodified
SkParagraph, as well as the integrated default and frozen suites.

[Canonical controls](SKPARAGRAPH.md) · [Frozen same-font observations](../artifacts/typography/skparagraph-smoke/summary.json)

## Hebrew width control

The same RTL string in the 150 dp Hebrew specimen measures 151.1523 dp from
the nominal DejaVu advances and 151.1615 dp in a separate local Pillow/RAQM
shape. The two native iOS widths sum to 151.1523 dp. The full native Android
line measures 145.6667 dp. Simulating nearest-pixel rounding per nominal
advance at 3× still gives 150.6667 dp. Flooring does fit at 149.3333 dp,
with a width difference from the Android reference. Nearest rounding alone
does not explain this capture. Hinting, font selection, and native layout
measurement still warrant a controlled comparison.

[Font tables and raw width calculations](../experiments/typography/primary-font-table-evidence.json)
