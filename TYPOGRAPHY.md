# Typography accuracy

The control uses ten fixed-origin React Native text cases and the exact
DejaVu Sans regular and bold font bytes already bundled by Fantom. It
covers line wrapping, explicit line height, weight, Latin ligatures,
combining marks, Arabic, mixed direction, a long unbroken word, and
the Android font-padding toggle. Each text sample has an absolute origin
inside its case. An upstream heading's measured height cannot shift it.

The native wrapper loads the two faces via Expo Font aliases. Fantom
selects the same font family with explicit 400 and 700 weights. The font
staging script checks the SHA-256 of both files and copies their original
license into the native app. The font binaries come from
`dejavu-fonts-ttf@2.37.3`.
[Fixture](fixtures/typography/Specimen.js) · [Native entry](reference/typography/App.js) ·
[Font staging](benchmarks/typography/stage_reference.py)

## Measured Linux behavior

The staged upstream Debug CPU tester at
`d1204acd5c8fce70bcb53c76dbf304a78fd22887` produced identical PNG bytes
under the iOS and Android device profiles. The fixed specimen fills the
same 402 × 874 dp window at 3× in both cases. The matching output isolates
the typography path from the fixture-level platform setting. These captures
ran in separate processes on Debian 13 x86-64 with Node 24.22.3 and only
loopback networking. The staged Fantom executable SHA-256 is
`e648146cd17d8fff5216f41f84736e0aeee61cc50bcc3d609cd29423c8ae2457`.

| Specimen | Fantom measurement |
| --- | ---: |
| Regular advance for `Mirage Ag09` | 88.532 dp |
| Bold advance for `Mirage Ag09` | 99.812 dp |
| Default line height | 16.297 dp |
| Explicit 23 dp line height | 23.000 dp per line |
| 108 dp wrap, default padding | 4 lines |
| 108 dp wrap, padding disabled | 4 lines |

The wrap, explicit line-height and padding variants report
`"Walk north "`, `"past track four "`, `"and take the "`, and `"ramp."`.
Fantom emits the same line widths and bounds with its font-padding toggle
in either state when the other styles match. The preview with padding disabled
is an Android semantic probe, even though the same plate also runs on iOS.
[Linux PNGs and raw callbacks](artifacts/typography/)

### OpenType shaping probe

A separate process used system HarfBuzz 10.2.0 and the verified font bytes at
14 dp. It measured OpenType advances and glyph clusters without rasterizing
a screenshot. The probe reports these values separately from Fantom and
native runtime callbacks.

| Text | Fantom reported advance | HarfBuzz advance |
| --- | ---: | ---: |
| `Mirage Ag09`, regular | 88.532 dp | 88.532 dp |
| `Mirage Ag09`, bold | 99.812 dp | 99.812 dp |
| `office affinity` | 91.937 dp | 91.513 dp |
| `Café Å` | 45.924 dp | 45.924 dp |
| `محطة الشمال ٤` | 108.288 dp | 95.122 dp |

HarfBuzz produced 11 glyphs for the 15-character ligature sample. Its
combining-mark clusters combine characters despite matching advance in this
specific sample. In the Arabic sample it changed advance and reversed the
UTF-8 cluster order for the shaped run. These results identify where the
current unshaped renderer can differ even with identical font files. The
probe's Arabic run does not measure paragraph bidi reordering.
```sh
python3 benchmarks/typography/harfbuzz_probe.py /path/to/DejaVuSans.ttf 'office affinity' 'محطة الشمال ٤'
```

[HarfBuzz probe](benchmarks/typography/harfbuzz_probe.py) ·
[Raw shapes](artifacts/typography/harfbuzz-regular.json)

## Native iOS control

The iPhone 16 Pro Simulator ran iOS 27.0 (24A434), Expo Go 2.33.17,
Expo SDK 53.0.27, and React Native 0.79.6 with Fabric. Expo Font loaded
the verified regular and bold bytes. The original 1206 × 2622 PNG and its
immediate repeat matched SHA-256
`e401bc545436dc0e679d95d1ca467f6e2abdaa99dea6fcee343db378c707a116`.
[Native PNG](artifacts/typography/ios.png) · [Native callbacks](artifacts/typography/ios.log)

All eight supported cases agree on exact reported line strings. In the
earlier system-font capture the same 108 dp wrap sample occupied three
lines in iOS and four in Fantom. Both are four lines in the fixed-font
control. The maximum reported text edge deviation in that control is below
0.00003 dp. Mean content-region SSIM is **0.9191** across the eight
supported cases, with **5.55%** changed pixels. Arabic and mixed-direction
regions are explicitly unsupported. LPIPS is unmeasured for this plate.

| Probe | iOS | Fantom |
| --- | ---: | ---: |
| Baseline from text origin, default line height | 12.995 dp | 14.646 dp |
| Baseline from text origin, explicit 23 dp line height | 16.347 dp | 17.998 dp |
| `office affinity` advance | 91.513 dp | 91.937 dp |
| Arabic sample advance | 95.122 dp | 108.288 dp |
| Mixed-direction sample advance | 114.311 dp | 116.771 dp |

The regular and bold test advances also match iOS to the reported
precision. Native ligature and Arabic advances match the separate
HarfBuzz probe. Those measurements isolate a shaping difference even with
the font held constant.
[Per-case SSIM, bounds and baselines](artifacts/typography/comparison/ios/results.json) ·
[Wrap visual diff](artifacts/typography/comparison/ios/same-font-ios-mirage-region-wrap-side-by-side.png)

### Baseline calculation experiment

Fantom's baseline calculation centers the requested line height around
its ascent. This puts the painted baseline about 1.651 dp below the iOS
baseline for the same licensed font, despite matching text layout bounds.
Subtracting half the measured descent and leading predicts the native
baseline for the controlled sample, including explicit line height.
The diagnostic applies the candidate formula to recorded metrics. A
guarded C++ patch tracks descent and leading in the line and uses the
candidate only when `MIRAGE_TEST_CENTER_FULL_FONT_METRICS=1`.
The isolated Ubuntu 22.04 x86-64 Debug build succeeded. Both variants
used the same binary and byte-identical reference screenshots. With the
guard off, the generated control PNG matched the previously checked-in
stock PNG byte for byte.

| iOS comparison | Scored / declared | Guard off | Guard on |
| --- | ---: | ---: | ---: |
| Same-font mean SSIM | 8 / 10 | 0.91909 | 0.97491 |
| Same-font changed pixels | 8 / 10 | 5.551% | 3.120% |
| Maximum same-font baseline error | 18 paired lines | 1.650879 dp | 0 dp |
| Frozen system-font suite mean SSIM | 27 / 30 | 0.94269 | 0.93749 |
| Reserved system-font cohort mean SSIM | 6 / 6 | 0.96663 | 0.96407 |

The same-font score improved in every supported case. The frozen
system-font suite lost 0.00520 mean SSIM. Its worst change was the
line-height case at −0.02436, and the reserved letter-spacing case lost
0.00908. These are existing public cases reserved for regression testing.
The measured system-font regressions keep the candidate opt-in. The
experiment does not measure mixed-font runs, attachment baselines or
LPIPS.
[Formula evidence](artifacts/typography/baseline-formula.json) ·
[Opt-in C++ candidate](experiments/typography/ios-baseline.patch) ·
[Machine-readable A/B results](artifacts/typography/hosted-baseline/results.json) ·
[Same-font wrap before and after](artifacts/typography/hosted-baseline/same-font-wrap-parity.png) ·
[System-font line-height regression](artifacts/typography/hosted-baseline/frozen-ios-line-height-parity.png) ·
[Hosted build and render](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47299504853)

### Latency and repeatability

The benchmark reused the exact guarded Debug tester on Ubuntu 22.04 x86-64.
The hosted runner provided four logical CPUs on an AMD EPYC 7763 and
15.6 GiB of memory. Node 22.14.0 drove the pinned Metro and Fantom paths.
Each row contains 100 timed captures from five separate Fantom processes.
Each process rendered one untimed warmup and twenty timed frames with
an existing Metro disk cache. Timed intervals include surface setup,
Fabric event flushing, CPU rasterization, PNG encoding and file write,
and surface teardown.

| Density | Guard | n | p50 ms | p95 ms | p99 ms |
| --- | --- | ---: | ---: | ---: | ---: |
| 1× | Off | 100 | 38.27 | 41.20 | 43.77 |
| 1× | On | 100 | 38.98 | 39.68 | 40.70 |
| 3× | Off | 100 | 163.25 | 169.86 | 173.79 |
| 3× | On | 100 | 163.76 | 170.38 | 171.43 |

All 20 processes completed. The five final PNG hashes matched within
each density and guard setting. The 3× hashes also matched the separate
A/B experiment in both modes. The sequential run shows small,
mixed latency differences. Its sample design does not establish a
speed improvement.

[Raw timings, hardware, and hashes](artifacts/typography/hosted-baseline/latency-results.json) ·
[Benchmark configuration](artifacts/typography/hosted-baseline/latency-config.json) ·
[Hosted latency run](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47304585118)

## Native Android control

The 1206 × 2622 PNG came from an Android 15 KVM-backed emulator at 480 dpi
running Expo 53.0.27, Expo Font 13.3.2 and React Native 0.79.6 with Fabric.
The hosted capture verified the original font bytes and rejected the
first run's launcher overlay. The unobstructed image's SHA-256 matches
the capture metadata.
[Native PNG](artifacts/typography/android.png) · [Native capture metadata](artifacts/typography/android-metadata.json) ·
[Hosted capture](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47301180313)

All eight supported regions matched exact line strings. Their mean SSIM
was **0.9166**, with **5.40%** changed pixels. The two shaping cases are
unsupported. LPIPS is unmeasured.

| 108 dp wrap case | Android bounds height | Android first baseline | Fantom bounds height | Fantom first baseline |
| --- | ---: | ---: | ---: | ---: |
| Default font padding | 73.000 dp | 17.333 dp | 65.333 dp | 14.646 dp |
| Font padding disabled | 65.333 dp | 13.000 dp | 65.333 dp | 14.646 dp |
| Explicit 23 dp line height | 92.000 dp | 16.333 dp | 92.000 dp | 17.998 dp |

The native pad adds 7.667 dp of total height and changes the first baseline
by 4.333 dp. It acts on first and last lines rather than adding the same
padding to every line. The iOS baseline candidate would move the unpadded
case closer while increasing the error against the default padded Android
case. Android needs a separate policy driven by its text props.
[Android results](artifacts/typography/comparison/android/results.json) ·
[Padding comparison](artifacts/typography/comparison/android/same-font-android-mirage-region-no-font-padding-side-by-side.png)

## Native integration points

- **FreeType and Skia.** The pinned tester uses Skia's FreeType font manager.
  `applyFont` chooses a registered face. Its weight matching reduces
  requested weights to a 400 or 700 target. Skia font metrics supply ascent,
  descent, leading, cap height and x-height. `layoutText` uses explicit
  line height when supplied. `getLineBaseline` centers leftover line
  height around the measured ascent.
- **HarfBuzz.** The tester links HarfBuzz separately. Its current shaping
  branch applies only to multi-code-point emoji runs. Other text uses
  `SkFont::measureText` and `drawSimpleText`. General shaping needs
  script runs, language, direction, fallback, and cluster-aware advances.
  Measurement and painting must share the resulting glyph positions.
- **ICU.** The staged executable loads ICU 70 libraries. The pinned
  Fantom paragraph code does its own ASCII whitespace wrapping and splits
  long tokens at UTF-8 units with limited emoji handling. It does not use
  ICU for that layout. ICU line, grapheme and bidi APIs offer distinct
  boundaries for wrapping and display order. These policies need
  native calibration because eligible breakpoints do not determine the
  same chosen breaks on every OS.
- **SkParagraph.** The pinned Skia build for Fantom sets
  `skia_use_icu=false` and `skia_use_harfbuzz=false`. At that Skia
  revision, the SkParagraph target requires SkShaper, ICU and HarfBuzz.
  Enabling it would change the GN dependency graph and require mapping
  React Native attributed spans, registered fonts, inline attachments,
  ellipsis behavior, line events and baseline metrics. Compare cold start,
  retained render speed and packaging size before selecting that route.
- **Android font padding.** Native React Android supplies an explicit
  `includeFontPadding` input to its text layout. Fantom does not apply
  this Android policy. Padding cannot be calibrated from the Linux
  Android-profile screenshot alone.

[Fantom text layout][fantom-text] · [Fantom Skia build][fantom-skia] ·
[Android text layout][android-text] · [SkParagraph target][skia-paragraph]

## Reproduce

From a checkout with the pinned native runtime staged, capture the Linux
specimen for each profile. The opt-in flush delivers Fabric callbacks
before the screenshot is saved.

```sh
mkdir -p results/typography
MIRAGE_RENDER_MODE=device MIRAGE_FLUSH_NATIVE_EVENTS=1 \
  scripts/render.sh results/typography/mirage-ios.png fixtures/typography \
  > results/typography/mirage-ios.log
MIRAGE_DEVICE_PROFILE=profiles/android-15-reference.json \
  MIRAGE_RENDER_MODE=device MIRAGE_FLUSH_NATIVE_EVENTS=1 \
  scripts/render.sh results/typography/mirage-android.png fixtures/typography \
  > results/typography/mirage-android.log
```

Prepare a separate Expo SDK 53 app with its compatible Expo Font package.
Stage the fixture and exact local font dependency into the app. Capture the
native 402 × 874 dp screen at 3× with font scale 1 and retain the original
PNG and `MIRAGE_TYPE` lines. Name the pair `ios.png` and `ios.log`, or
`android.png` and `android.log`. The regional comparison keeps the fixture's
Arabic and mixed-direction cases explicitly unsupported for Mirage. Their
raw text callback data remains available for shaping analysis.

```sh
python3 benchmarks/typography/stage_reference.py \
  /path/to/react-native/node_modules/dejavu-fonts-ttf /path/to/expo-app
python3 benchmarks/typography/report.py results/typography results/typography-report
```

[fantom-text]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/render/TextLayout.cpp
[fantom-skia]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/third-party/skia/CMakeLists.txt
[android-text]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactAndroid/src/main/java/com/facebook/react/views/text/TextLayoutManager.kt
[skia-paragraph]: https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/modules/skparagraph/BUILD.gn
