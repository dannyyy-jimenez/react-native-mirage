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
native backend. Android, React Native Web, rn-quick-render, native geometry
scores and LPIPS remain unmeasured.
[Small-canvas results](artifacts/fidelity/results.json)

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
