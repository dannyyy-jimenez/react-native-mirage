# Fidelity

The 1206 × 2622 iPhone 16 Pro fixture has an unscaled iOS 27.0 reference.
The full-screen Linux comparison measured SSIM **0.9504**, with 124,157 out of
3,162,132 pixels changed (3.93%). The comparison includes the native status
bar and differences between the Expo SDK 53 React Native runtime and the
pinned Fantom runtime. This is one synthetic device fixture.
[Native capture and provenance](IOS_REFERENCE_CAPTURE.md) · [Full-screen result](artifacts/device-fidelity/results.json)

The original small-canvas primitives fixture has no device reference.
It produced identical decoded RGBA hashes across two independent Mirage
renders. A separate direct Fantom REPL invocation produced SSIM 1.0 with
zero changed pixels against the wrapper. Both paths share the same
native backend. This small-canvas comparison uses pixel metrics only.
React Native Web and rn-quick-render remain unmeasured.
[Small-canvas results](artifacts/fidelity/results.json)

## Interactive report

Download [the standalone HTML report](artifacts/fidelity-report.html) and open
it in a browser. It embeds the original native and Mirage PNGs, heatmaps,
regional scores and text callback evidence. Pick iOS or Android, then use the
side-by-side, opacity overlay or heatmap view. Select a region on the image
or in the menu to inspect measurements or an unsupported diagnostic.
Typography annotations show exact reported lines, largest bounds deviation
and baseline metrics by line index.

Rebuild the report from the checked-in capture manifests and comparison JSON.
The builder uses the Python standard library.

```sh
python3 benchmarks/fidelity/html_report.py artifacts/fidelity-report.html
```

## Compare captured fixtures

The standalone harness uses Python for CPU LPIPS and numerical image analysis.
Create a Python 3.11 environment outside the repository and install
`benchmarks/fidelity/requirements.txt`. Run:

```sh
python benchmarks/fidelity/compare.py /path/to/captures.json /path/to/report
```

The comparison consumes already captured PNGs. Each capture producer controls
component props, viewport, device pixel ratio, platform theme, font scale, test
data and the frame it captures. Record those settings and the renderer revision
with the capture set. Keep private fixture data and captures in private storage.

The manifest uses schema version 1. Paths are relative to the manifest
directory. The capture sources are `ios`, `android`, `fantom`,
`react-native-web`, `rn-quick-render` and `mirage`. Omitted captures have
status `unmeasured`. Explicit `failed`, `unsupported` and `unmeasured`
entries require a reason.

```json
{
  "schemaVersion": 1,
  "fixtures": [
    {
      "id": "example-fixture",
      "captures": {
        "ios": {"status": "unmeasured", "reason": "device capture unavailable"},
        "mirage": {"status": "failed", "reason": "renderer process exited"}
      }
    }
  ]
}
```

For status `captured`, supply the `png` path and optional `repeats` array
of paths from independent executions. The optional `geometry` object maps
stable fixture element or sample IDs to measurements. Use the same IDs
across capture producers.

| Geometry field | Value | Reported metric |
| --- | --- | --- |
| `boundsDp` | `[left, top, right, bottom]` in dp | Max absolute edge deviation |
| `baselineDp` | Baseline from viewport top in dp, one ID per line | Absolute deviation |
| `lines` | Ordered array of exact strings | Exact sequence equality |
| `cropSourcePx` | `[left, top, right, bottom]` in decoded source pixels | Max absolute crop edge deviation |
| `solidRGBA` | `[r, g, b, a]` sampled in capture | Exact RGBA equality |

Collect geometry with capture-side layout/text instrumentation or documented
manual annotation. The harness does not infer layout and text baselines
from raster images. Missing measurements remain unmeasured.

## Outputs and criteria

The harness emits JSON with every fixture × reference source × renderer
comparison and separate capture counts. Failed and unsupported candidates
remain in the denominator. The harness treats iOS and Android as native references and Fantom as a renderer baseline. All three retain independent statuses. Each renderer × reference source
summary records the expected fixture count, counts by status and averages
over measured rows. LPIPS has its own measured count.
Incompatible image dimensions generate a dimension-mismatch row and visual
artifacts. Comparisons use original pixels at capture resolution with no
resizing or registration. Embedded ICC profiles are converted to sRGB for
comparison. Untagged images are treated as sRGB, so capture PNGs originating
in a different color space must carry their profile. Pixel hashes always
use the original decoded channels.

- **SSIM** is averaged over RGBA channels with uniform windows up to 7 × 7.
  Supported primitive target is at least 0.98.
- **LPIPS** uses AlexNet on CPU with transparent pixels composited over white.
  Install `requirements-lpips.txt` and pass `--lpips`. First use may
  download TorchVision model weights. Cache those weights for offline reruns
  and record the cache revision or digest with measured results.
- **Pixel differences** include the changed pixel count, mean absolute
  channel error and maximum channel error. The visual panel places the
  native reference left of the candidate. Heatmap red intensity is the
  maximum absolute channel error and magenta marks pixels outside the
  comparison overlap.
- **Geometry** targets are at most 1 dp bounding box deviation, exact text
  line breaks and exact solid fill values. The repository benchmark specification
  also sets a 1 dp baseline deviation target.
- **Determinism** uses SHA-256 over big-endian width and height followed by
  decoded row-major RGBA. Every independently repeated capture must match.
  File bytes and PNG encoder metadata are excluded from this hash.

## Public regional suite

The three [shared React Native sheets](fixtures/fidelity/Sheet.js) exercise
30 named cases covering view structure and layout, typography, and composed
components. The sheets use synthetic text and an original 8 × 16 PNG.
The components sheet contains a static read-only text input and loading
skeleton. It does not exercise keyboard or animation behavior.

With the pinned Fantom runtime staged, render the sheets and compare them at
1206 × 2622. Provide an iOS capture directory containing `structure.png`,
`typography.png` and `components.png` to enable native comparisons.

```sh
python3 benchmarks/fidelity/suite.py results/fidelity-captures --ios /path/to/native-captures
python3 benchmarks/fidelity/compare.py results/fidelity-captures/captures.json results/fidelity-suite
```

For iOS, use the [iPhone 16 Pro reference settings](IOS_REFERENCE_CAPTURE.md)
and copy [FidelityApp.js](reference/ios/FidelityApp.js) as the app entry.
Copy `Sheet.js`, `suite.json` and `asset.js` from `fixtures/fidelity/`
alongside it. Capture the structure page, tap **Next page** for typography
and then components, and save the original PNGs. Record the device, OS,
density, Expo and RN versions with the capture set.

Manifests can declare fixture-level `regions` with an `id`, `kind` and a
shared `rectPx` of `[x, y, width, height]` in whole screenshot pixels.
`content` regions isolate named samples below the case title.
`system-chrome` regions cover the profile's top and bottom safe-area strips.
These strips include app background beneath the native system indicators.
The report keeps full-frame, content, and system-chrome summaries, each
with an explicit sample count. Region comparisons require equal frame
dimensions and an in-bounds rectangle. They apply no resizing or alignment.

A capture can declare per-region `failed`, `unsupported` or `unmeasured`
statuses and reasons via its `regions` map. The suite reports native Switch,
RTL script shaping and text decorations as unsupported on Mirage.
Whole-frame scores include fallback pixels. Unsupported regions remain in
the content denominator and receive no individual similarity score.

### Initial iPhone 16 Pro results

| Scope | Measured / declared | Mean SSIM | Mean LPIPS | Changed pixels |
| --- | ---: | ---: | ---: | ---: |
| Full frame | 3 / 3 | 0.9394 | 0.0973 | 4.91% |
| Named content regions | 27 / 30 | 0.9427 | 0.0691 | 4.46% |
| System-chrome strips | 6 / 6 | 0.9791 | 0.1198 | 2.16% |

The captures are full-resolution PNGs from an iPhone 16 Pro Simulator
running iOS 27.0 (24A434) with Xcode 27.1 (27A9275), Expo Go 2.33.17,
Expo SDK 53.0.27, React Native 0.79.6, and safe-area-context 5.4.0.
The simulator was in portrait and light appearance. The reference PNGs
came directly from `simctl` and the local files matched their remote
SHA-256 digests. The Mirage captures use the pinned Debug Fantom tester
and the Mirage iPhone 16 Pro profile. Each of the three repeat pairs
matched its decoded RGBA hash. The comparison covers a single iOS profile
and mixes framework-version, font, layout, and raster differences.

The full-frame values for structure, typography, and components were
0.9546, 0.9287, and 0.9348 respectively. The structure blocks largely agree
in shape. Font differences visibly change letter widths, line wrapping,
and the vertical position of samples below headings. The high system-chrome
score includes large areas of matching app background. Mirage does not paint
the native status glyphs.

[PNG captures and manifest](artifacts/fidelity-suite/captures/) · [Per-region
results and visual diffs](artifacts/fidelity-suite/comparison/)

The typography sheet logs native `onLayout` bounds and `onTextLayout`
line metrics for the wrap, line-height, and ellipsis cases. The fixture
runner reads Fantom events and can ingest an iOS `typography.log` alongside
the native PNG. It preserves exact line strings and computes a viewport
baseline from the text origin and the reported line `y + ascender`.
The instrumented native typography screenshot matched the original PNG
byte for byte. The wrapped samples occupied three lines on iOS and four
on Mirage. The largest text bounding-edge differences were 14.33 dp for
wrapping, 22.00 dp for explicit line height, and 1.33 dp for ellipsis.
Among line indices present on both platforms, reported baseline differences
were at most 0.53 dp. Matching line indices can contain different words.
The ellipsis callbacks reported different strings. The iOS callback emits
the full source string even though the screenshot shows truncation.
The separate native structure repeat changed 532 RGB pixels in the rotated
swatch after navigating back to the first page. Native typography and
component rechecks matched their originals byte for byte.

The hosted workflow measured LPIPS with AlexNet on CPU using LPIPS 0.1.4,
PyTorch 2.7.1+cpu and TorchVision 0.22.1+cpu. The uploaded report's pixel
counts and SSIM matched the local comparison.
[Native callback evidence](artifacts/fidelity-suite/captures/ios-typography-metrics.json) ·
[CPU workflow run](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47127526468) ·
[AlexNet checksum](artifacts/fidelity-suite/comparison/lpips-model-sha256.txt)

The [native raster probe](NATIVE_RASTER_PARITY.md) compares fixed non-text
swatches across two iOS React Native releases and Mirage, with system chrome
outside the scored content.

### Android reference capture

The [public Android capture workflow](.github/workflows/android-reference.yml)
boots a KVM-backed Android 15 emulator on a standard Linux runner. Expo Go
SDK 53 runs the same public fixture sheet at a 1206 × 2622 framebuffer and
480 dpi. The workflow saves the raw framebuffer PNGs, app logs, package
versions, and SHA-256 digests. The capture step checks the fixture label and
unobstructed background before accepting a screenshot.

To compare the captures, build an Android DeviceProfile from the measured
app window, display, and safe-area values in the capture logs. Pass that
profile with `--profile` and the raw capture directory with `--android` to
`benchmarks/fidelity/suite.py`. The region manifest accounts for the
window's origin on the full device framebuffer. The comparator reports
Android and iOS separately.

The initial run captured three sheets from Expo SDK 53 with React Native
0.79.6 and Fabric active. The measured profile has a full-window 402 × 874 dp
viewport and 24 dp top and bottom insets. The Linux output uses the same
profile and 3× raster scale.

| Scope | Measured / declared | Mean SSIM | Mean LPIPS | Changed pixels |
| --- | ---: | ---: | ---: | ---: |
| Full frame | 3 / 3 | 0.9314 | 0.1279 | 7.43% |
| Named content regions | 27 / 30 | 0.9169 | 0.1320 | 9.98% |
| System-chrome strips | 6 / 6 | 0.9458 | 0.2264 | 4.74% |

The native wrap case used three lines, and Mirage used four. The largest
reported text bounds deviation was 20 dp, and shared line indices had baseline
deviations up to 3.43 dp. The native ellipsis callback reports all source lines
although the visible text is limited to one line. Three unsupported content
samples remain in the denominator. All three Linux Android-profile frames
matched PNG SHA-256 hashes across two independent renders.
The captured PNGs, native text callbacks, raw crop measurements and comparison
images are available alongside the report.

[Device profile](profiles/android-15-reference.json) ·
[Verified native capture run](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47129533683) ·
[Frames and comparison reports](artifacts/fidelity-android/)
[Hosted Android and iOS CPU LPIPS run](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47130506200)
