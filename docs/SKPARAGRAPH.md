# SkParagraph checkpoint

This experiment starts from merged Mirage `b8a16bf`, with Fantom
`d1204acd5c8fce70bcb53c76dbf304a78fd22887` and Skia
`3f8fc145ba678f3bd47af50f8fb51bcde474ef9c`. It keeps the existing renderer
as the default and retains the persistent session and the fast PNG path.

## Integration boundary

Fantom's `TesterMountingManager` provides `FantomTextLayoutManager` to Fabric.
Fabric calls `measure` for the Yoga size and inline attachment positions, and
`measureLines` for text and line geometry. The CPU image renderer paints
paragraph and simulated editable text nodes. Those entry points currently
converge on `layoutText` and `paintText` in Fantom. Existing Latin layout uses
SkFont advances and a whitespace-oriented breaker. Fantom invokes HarfBuzz
for an emoji path, while other scripts do not share a general shaper.

The experimental backend uses the same attributed style translation and
SkParagraph layout entry point for Fabric size, line callbacks, and Skia
painting. Fabric supplies its measurement constraints and the painter uses
the final mounted content width. Each call can construct a paragraph, so
Yoga width rounding may still require layout at a different final width.
Attachments and editable controls use the legacy backend throughout.

## Native dependencies and fonts

Pinned SkParagraph uses SkShaper, SkUnicode, and an ICU Unicode backend.
The shaping path uses HarfBuzz OpenType font data. Skia's pinned FreeType
port supplies rasterization and typefaces. The existing Fantom GN target
disables Skia's ICU and HarfBuzz and links a separate HarfBuzz for its
legacy emoji path. Enable the upstream paragraph stack in an experimental
build, audit duplicate linkage and licensing, and record which libraries
become shared runtime requirements. Keep GPU and platform raster backends
disabled.

Seed SkParagraph's FontCollection from registered native typefaces,
including the runtime-registered DejaVu and Noto families. The CLI manifest
stages files by checksum before registration. Font lookup should use
embedded family and actual face style, with explicit family ordering and
deterministic fallback. Avoid using a system-wide font manager or substituting
non-distributable platform fonts. An exact font file may still give different
line breaks, baselines, and pixels on native OS text stacks.

## Policies and alternatives

Start with font metrics and text style mappings provided by the library.
Keep the existing guarded iOS baseline and Android padding experiments
separate until their system-font regressions are resolved. UIKit and Android
can disagree on padding, line-height distribution, bidi defaults, truncation,
and fallback. Use matched font controls to isolate font selection and shaping,
then use unmodified system-font captures to judge the resulting platform
policy. Report approximations for unsupported Fabric styling or controls.

A standalone HarfBuzz and ICU path would add shaping and break facilities to
the existing painter but still require ownership of clusters, fragment
segmentation, fallback, width fitting, bidi ordering and truncation. Prefer
SkParagraph for those coupled responsibilities. Existing legacy metrics
remain available for default behavior and unsupported inputs.

## Caching and evidence

Start with SkParagraph's own caches. Before sharing objects between
measurement and paint, measure construction, layout and paint frequency. A
future retained cache needs bounded memory and keys that cover attributed
runs, font registry generation, font scale, width constraints, direction,
locale and paragraph policy. Do not reuse mutable paragraph layout across
widths or threads without synchronization. A separate trace counts SkParagraph cache lookups and reports glyph-origin
extents. The pinned public API exposes neither pure HarfBuzz shaping time
nor true per-glyph advances.

Compare A (merged legacy defaults), B (legacy opt-in font policy), and C
(SkParagraph) in the existing Linux worker and under the same PNG settings.
Keep prior fixture coverage and immutable native reference bytes. Separate
source-build cost, installed/runtime size, process memory, retained latency,
text geometry, decoded determinism and native similarity. Classify missing
glyphs, attachments, editable text, and other differences explicitly.

## Explicit activation

Build an isolated Linux checkout using the same options as the comparison.

```sh
MIRAGE_NATIVE_TEXT_EXPERIMENT=skparagraph MIRAGE_NATIVE_PNG_EXPERIMENT=1 \
  scripts/build-linux.sh --configuration Release
```
Use the built tester with `MIRAGE_TEST_SKPARAGRAPH=1` to select the paragraph
backend. The ordinary renderer stays on the legacy path. A request using an
unpatched tester fails before rendering. The same runtime may carry the
existing optimized PNG encoder. Keep SkParagraph experiments separate from
the guarded legacy platform metrics when collecting A/B/C evidence.

For optional layout timing, build with the integrated PNG experiment and set
`MIRAGE_NATIVE_TIMING=1`. `native_skparagraph_layout` includes shaping, cache
lookup and width fitting, and may overlap rasterization. Use
`MIRAGE_TEST_SKPARAGRAPH_TRACE=1` in a separate diagnostic run for
`MIRAGE_SKPARAGRAPH_TRACE` cache-outcome and glyph-origin events.

## Platform coverage

Structured `MIRAGE_SKPARAGRAPH` events report backend use, legacy fallbacks
and unresolved glyphs. TextInput, inline attachments, auto-fit, head and
middle ellipsis, font variations and variants, and text shadows use legacy
fallbacks. Tail ellipsis and explicit direction use SkParagraph. The
experiment does not reproduce UIKit first-strong paragraph policy, UIKit
line-height distribution, Android includeFontPadding, Android hyphenation
or platform-specific line-break strategies. Defaults are SkParagraph's ICU
breaking and line metrics. Fallback only searches the registered families.
Native emoji fallback, decoration stroke geometry, font slant synthesis,
vertical alignment and text effects still require independent evidence.

## Native controls

The two public Expo captures use the same fixture, licensed fonts, React
Native 0.79.6 with Fabric, and a 402 × 874 dp viewport at 3×. The iOS and
Android line callbacks agree exactly on 9 of 10 specimen line arrays.
The Hebrew specimen wraps into two lines on iOS and one on Android. Android's
first reported baseline is 6.10 dp lower for the six 20 dp DejaVu specimens
with ordinary line height. The observed offset is 0.19 dp in the nested
attributed specimen with an explicit line height. These are native-to-native
callback differences. They rule out a single unconditional baseline or
wrapping policy for both targets, but do not isolate the cause of the offset.
Compare app-content crops separately from system chrome. The two native
references match each other on the React Native version. Mirage runs the
unreleased Fabric source at its pinned commit, so native versus Mirage
also includes a React Native revision difference.

The stock Linux smoke check used the previously compiled integrated
Release artifact. It matched 8 of 10 iOS and 7 of 10 Android line arrays,
with repeat PNGs byte-identical on both profiles. Use the hosted
same-artifact A/B/C run for the cumulative comparison.

[Runbook and exact fixture inputs](../reference/typography/paragraph/README.md)

## Hosted reproduction

Dispatch `build-runtime.yml` with `configuration=Release`,
`native_text_experiment=skparagraph` and `native_png_experiment=true`.
Pass the completed source build run ID as `skparagraph_runtime_run_id` to
`fidelity-metrics.yml`. Enable `skparagraph_lpips` to include pinned CPU
LPIPS scores. The compare job checks the packaged runtime SHA-256 list,
Fantom revision, build type and all five patch digests before running
on loopback. The visual artifact includes `report.html` and its relative
PNG assets. Unzip it before opening the report. A separate compact artifact
carries the machine-readable scores and timing summaries.

## Verified Release package

The opt-in Linux x86-64 Release build from Mirage
`56f94ab717d0eb6223a088795d0cfe4193614f87` compiled from pinned Fantom source,
packaged the runtime, and verified its SHA-256 list. The native source-build
step took 28m33s on a standard Ubuntu 22.04 runner. The earlier stock source
build took 27m31s on a different hosted runner. These timings include the
pinned dependencies and do not isolate the cost of SkParagraph.

The Release artifact ZIP is 11,025,470 bytes with SHA-256
`6a37af5e23a1c254a5da8d8ee763576c2016719bbcae1b09aa29c5361654aecf`.
[Fantom Release source build and checksums](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47557167574)

The tester is 21,547,728 bytes, up 344,248 bytes (1.62%) from the integrated
fast-PNG tester. The Hermes and JSI shared-library sizes are unchanged. The
code adds a direct reference to `libicuuc.so.70`, which the existing Hermes
runtime already requires. The resolved library set and required glibc,
libstdc++, and C++ ABI symbol versions stayed the same.
[Integrated Release comparison package](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47490738722)

## Compiled smoke results

The final Release tester rendered both public paragraph sheets on Linux.
All 10 crops per platform are included in these descriptive means, including
regions marked unsupported in stock Fantom. This smoke check used the
previous integrated Release package for stock and the new checksummed
Release package for SkParagraph. The full hosted benchmark separately
controls for the executable by running A, B and C in one binary.

| Native reference | Stock mean SSIM | SkParagraph mean SSIM | Stock exact line arrays | SkParagraph exact line arrays |
| --- | ---: | ---: | ---: | ---: |
| iOS | 0.8545 | 0.9608 | 8/10 | 10/10 |
| Android | 0.8494 | 0.8817 | 7/10 | 9/10 |

Both candidate captures repeated byte-for-byte. The largest baseline
deviation among candidate cases with matching line text was 5.40 dp on iOS
and 7.05 dp on Android. Japanese wrapping matches both native line arrays,
with SSIM near 0.81 on both. Android Hebrew still paints two lines where
the native reference fits one. SkParagraph should stay opt-in as these
layout and fidelity gaps remain.

[Full-resolution renders and difference panels](../artifacts/typography/skparagraph-smoke)

The same compiled binary also ran the comparable 3× retained device fixture
locally on an AMD EPYC 9V74, with 105 measured host-to-PNG requests per mode
and zero failed requests. The renderer reused Hermes and Metro within each
session and selected PNG level 1 with no filter. The SkParagraph layout
span had a 0.10 ms median and can overlap rasterization.

| Backend | p50 | p95 | p99 | Peak process-tree RSS |
| --- | ---: | ---: | ---: | ---: |
| Stock path in final binary | 30.30 ms | 44.53 ms | 59.20 ms | 429 MiB |
| SkParagraph path in final binary | 30.14 ms | 61.29 ms | 68.79 ms | 432 MiB |

The candidate met the local 35 ms median target. The tails worsened in
this small paired run. Keep timing distributions and repeat on the hosted
comparison before attributing the difference to paragraph layout.
[Local timing data](../artifacts/typography/skparagraph-smoke/local-timing-summary.json)

## Canonical hosted A/B/C results

The benchmark checkout was `bcc5a8b4c3a0a902a4684181d4e0de5cd77ccac1`.
It used the checksummed Release package above in all three modes. The
four-core Xeon Platinum 8573C runner had 105 measured retained requests
per cell over three fresh sessions. All 1,260 requests passed, and all
18 capture groups repeated byte-for-byte.

| Comparable 3× device mode | p50 | p95 | p99 |
| --- | ---: | ---: | ---: |
| A · Default Fantom | 32.95 ms | 38.89 ms | 41.24 ms |
| B · Experimental native font policies | 32.79 ms | 37.34 ms | 39.55 ms |
| C · SkParagraph | 32.34 ms | 35.98 ms | 37.58 ms |

C's combined paragraph layout was 0.09 ms p50 on the device control and
0.24–0.26 ms p50 on the multilingual sheets. The separate two-frame
diagnostic produced 80 hits and 20 misses per profile. These counts
reflect reuse within that trace. The hosted and local device runs both
met the 35 ms median target, with different tail behavior.

| Suite and metric | A | B | C |
| --- | ---: | ---: | ---: |
| Frozen iOS mean content SSIM | 0.9427 | 0.9375 | 0.9316 |
| Frozen iOS mean LPIPS | 0.0691 | 0.0773 | 0.0813 |
| Frozen Android mean content SSIM | 0.9169 | 0.9088 | 0.9121 |
| Frozen Android mean LPIPS | 0.1320 | 0.1918 | 0.1509 |
| Multilingual iOS mean crop SSIM | 0.8545 | 0.9040 | 0.9608 |
| Multilingual iOS mean LPIPS | 0.2050 | 0.1416 | 0.0296 |
| Multilingual Android mean crop SSIM | 0.8494 | 0.8998 | 0.8817 |
| Multilingual Android mean LPIPS | 0.2418 | 0.1627 | 0.1827 |

Frozen coverage stays 27 of 30 for every mode and platform. The historical
RTL, decoration, and Switch rows retain their unsupported classifications.
The separate multilingual cohort scores all ten fixed crops descriptively.
C matched 10 of 10 line arrays on iOS and 9 of 10 on Android. The frozen
line-height and wrapping regions regressed on both platforms. On the
Japanese specimen, the C baseline drifts by approximately 2.1–2.3 dp
between successive lines relative to each native reference. This points
to line metric policy as well as shaping. The Android Hebrew line still
wraps differently. Keep the backend opt-in while investigating those
platform metrics against the unchanged suites and holdouts.

The visual archive contains native references, A/B/C captures, selectable
difference heatmaps, region metrics, raw timings, and the interactive
`report.html`. The previously integrated and Milestone 0 references remain
available in the report and the repository.

[Interactive report and PNGs](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47560139776/artifacts/15949279405) · [Machine-readable summary](../artifacts/typography/skparagraph-smoke/canonical-summary.json)
