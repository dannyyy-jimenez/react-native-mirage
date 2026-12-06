# Raster effects experiments

Two native raster policies can be selected independently in a Release tester
built with `experiments/effects/raster-policy.patch`. The default renderer
keeps its original behavior.

| Variable | Scope |
| --- | --- |
| `MIRAGE_TEST_GROUP_ROUNDED_CLIP=1` | Group the opaque background and descendants of a rounded, overflow-clipped, borderless view in a bounded Skia layer. Views without descendants and transparent backgrounds keep the original path. |
| `MIRAGE_TEST_IMAGE_PIXEL_COVERAGE=1` | Use pixel-center coverage for a contained image under a positive axis-aligned scale and translation. Image sampling still uses the original fractional destination and bilinear filtering. Other modes and transforms keep the original path. |

Apply the patch after the existing optional PNG and SkParagraph patches in the
pinned upstream checkout used for an isolated build. The patch applies cleanly
on that source stack. Paired measurements use the same binary for every mode.

```bash
python3 benchmarks/fidelity/effects_matrix.py /tmp/raster-results \
  --runtime /path/to/effects-release --timings
```

Run within the same loopback-only container or network namespace as the canonical
suite. Install the repository's pinned fidelity dependencies. Add `--lpips` on
a host with the existing CPU LPIPS environment and verified model assets.
The runner checks native fixture and capture hashes, keeps all failed captures
in the result and compares alternate PNGs through the same frozen app crops.
Full-frame figures include native system chrome. The per-case comparisons
isolate app content. The timings use 105 retained requests per workload and
mode, with startup and steady-state phases reported by the canonical runner.

## Evidence from the original captures

On the expanded frozen iOS reference, all 525 changed pixels in opaque rounded
clipping were adjacent to a color transition, and the swatch bounds were
identical. The control scored 0.996812 SSIM. Transparent rounded clipping scored
0.999916 and remains a holdout. The opacity overlap swatch already scored 1.0.

Magnified contain's largest differences are limited to two columns in the
expanded fixture. The centered destination begins at x=130.5 pixels within the
crop and ends at 229.5. At the left tie iOS uses the first image color and
Fantom blends it with the background. At the right tie iOS uses the background
and Fantom blends it with the edge texel. The crop's 198 rows account for 396
pixels with a channel difference above 5. Cover and stretch magnification
differed by at most one channel value. Minified contain scored 0.999268 SSIM,
and minified cover and stretch exceeded 0.9997. The coverage experiment leaves
minification filtering unchanged.

The original Fantom paint path has no generic view shadow or Android elevation
shadow. These public raster sheets have no matched shadow or elevation captures,
so fidelity remains unmeasured for both. A new reference should include a
borderless opaque card, transparent rounded card, elevation and colored shadow,
each tested with and without a parent overflow clip. That reference would
allow evaluating actual Skia mask or image filters without treating nominal blur
radius or alpha as native-equivalent.

## Paired Release results

The same verified Release tester rendered both public sheets at 3× with
all typography experiments disabled. Each mode ran twice independently.
The four affected swatches improved against native RN 0.88.0.

| Swatch | Control SSIM | Combined SSIM | Pixels changed from control |
| --- | ---: | ---: | ---: |
| Rounded clip | 0.997328 | 0.999810 | 239 |
| Opaque rounded clip | 0.996812 | 0.999774 | 239 |
| Magnified contain | 0.997290 | 0.999999 | 396 |
| Minified contain | 0.999268 | 0.999711 | 72 |

The 19 other frozen swatches matched the control's decoded pixels. Each
isolated mode affected only its intended swatches and agreed with the
combined mode inside those regions. All eight suite-and-mode pairs
produced byte-identical PNGs on repeat. Local latency and LPIPS were
unmeasured. [Raw result rows and selected comparisons](../artifacts/effects/paired-release)
