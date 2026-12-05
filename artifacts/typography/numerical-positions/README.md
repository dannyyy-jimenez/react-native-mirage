# Device-position diagnostics

Two reproducible offline experiments at integrated Mirage `2abfd47` use
the unchanged public native captures and the pinned fixture fonts. The
raw data and panels were run twice and matched byte-for-byte. Neither
experiment changes the renderer or measures end-to-end timing.

## CJK line advance

The Japanese fixture's exact M PLUS 1p font has a 21.5 dp ascent, 6.4 dp
descent and 1.8 dp line gap at 20 dp. The iOS reference advances baselines
by 27.9 dp. Android advances by 27.67 dp. The checked-in SkParagraph
baselines advance by 30 dp, consistent with rounding the 29.7 dp span
including the font gap. The exact line strings match both platforms.
The first line stays in place in the spacing-only counterfactual.
Each subsequent intact ink band is translated by the predicted
difference from the 27.9 dp span. The applied y shifts are 0, -6, and
-13 pixels at 3×.

| Reference | Unmodified crop SSIM | Adjust spacing only | Apply recorded baseline deltas |
| --- | ---: | ---: | ---: |
| iOS | 0.8140 | 0.9413 | 0.8383 |
| Android | 0.8161 | 0.8956 | 0.8793 |

The two PNG panels contain the native crop, the original SkParagraph
crop and the spacing-only counterfactual, in that order. Native and
Mirage inputs keep their original sizes and checksums. The last two
columns model byte translations after rasterization. They measure
a geometric hypothesis while preserving glyph coverage and count.
The residual and the weaker callback-driven translation indicate that
correcting baseline callbacks alone cannot establish painted fidelity.
Do not substitute these pixels for a newly rendered candidate or a native
reference. Verify the hypothesis by independently controlling font
leading and line-height rounding before measurement and paint.
[Raw measurements](results.json) · [iOS panel](ios-japanese-counterfactual.png) · [Android panel](android-japanese-counterfactual.png)

## Android glyph advances

Use the frozen Android logical line strings to compare system HarfBuzz
OpenType widths with synthetic per-glyph rounding and HarfBuzz shaping
using independent FreeType font objects at physical device size.

| Method | Hebrew width | Other controls mean absolute error | Plain holdout mean absolute error |
| --- | ---: | ---: | ---: |
| Native callback | 145.66667 dp | — | — |
| Unhinted OpenType | 151.15234 dp | 0.29115 dp | 0.90853 dp |
| Floor each advance at 3× | 149.33333 dp | 1.06667 dp | 0.50521 dp |
| Round each advance at 3× | 150.66667 dp | 0.20000 dp | 0.00521 dp |
| FreeType normal target via HarfBuzz | 150.66667 dp | 0.20000 dp | 0.00260 dp |
| FreeType monochrome target via HarfBuzz | 145.66667 dp | 0.00000 dp | 0.00260 dp |

The Hebrew line is constrained to 150 dp. Simple flooring fits the line
at the expense of the control widths. Normal hinting still overflows.
Physical-size monochrome-target advances reproduce the native width
for this face and fit the line. They match the five Latin, combining,
and Arabic control widths within callback precision and both previously
reserved plain-holdout lines within 0.006 dp. The holdout has styled
fragments and whole-line shaping can omit fragmentation effects.
These results establish an advance-width hypothesis for one face and
density. They do not establish which FreeType target Android uses, prove
native glyph origins, or measure font families, fallback, truncation,
painting, or cumulative behavior.

Pinned SkParagraph's `OneLineShaper` chooses antialiasing, slight
hinting and subpixel positioning. The FreeType scaler uses linear
advances in slight hinting. Both HarfBuzz advance callbacks call
`SkFont::getWidths`. Test a separate physical-size metrics font with
monochrome-target advances mapped back to dp before painting. Keep the
normal paint font and compare both singular and batched HarfBuzz advance
callbacks. Keep font selection and shaping identical and gate the
experiment on a process-fixed density and text policy, or include both
in cache identity. Compare new references at additional densities and
font families before proposing this policy as a platform default.
[OneLineShaper](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/modules/skparagraph/src/OneLineShaper.cpp#L654-L659) · [SkShaper callbacks](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/modules/skshaper/src/SkShaper_harfbuzz.cpp#L122-L167) · [FreeType targets](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/src/ports/SkFontHost_FreeType.cpp#L856-L892)

## Runtime caching

The prior same-binary hosted control logged 80 SkParagraph shaping cache
hits and 20 misses in two repeated-frame traces per platform. The
comparable 3× Linux fixture measured a 0.09 ms median combined
SkParagraph layout span. This trace does not measure an end-to-end gain
from another cache. New shaped-object caching should establish its
potential on varied widths and text before retaining complete mutable
paragraphs. Layout width, font registry generation, platform policy,
and density-specific advances must remain controlled to prevent
invalid geometry or reuse across profiles.
[Integrated cache and timing evidence](../skparagraph-smoke/canonical-summary.json)

## Reproduce

Use the public font files staged by
`reference/typography/paragraph/stage.sh`. The probe verifies their
SHA-256 values before reading sfnt metrics or shaping. The numerical
run used HarfBuzz 10.2.0 and FreeType 2.13.3 from the Linux host. These
library versions differ from the pinned Fantom build.

```sh
python3 benchmarks/typography/numerical_positions.py /path/to/app/fonts /tmp/position-results
```

An [advance-only Skia prototype](../../../experiments/typography/skia-mono-advances-prototype.patch)
applies cleanly to the pinned Skia checkout. It uses an extra
`SkFont` copy only inside HarfBuzz width callbacks, preserving the
original font for extents and drawing. It reads
`MIRAGE_TEST_ANDROID_MONO_ADVANCE_SCALE` once per process, so it must
only be set for Android workers at the actual device density. The patch
has no entry in the standard build or runtime harness. It was reviewed
against pinned headers and checked for forward/reverse patch
application. Compiled runtime, fidelity, cache and latency remain
unmeasured for this prototype.
