# Canonical benchmark

Runtime checkout `fe0d91a` (full hash in the hosted environment metadata).
The [hosted public suite](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47453643965)
uses the verified Ubuntu 22.04 Debug and instrumented Release packages. The
[packed consumer check](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47453426446)
tested the same runtime source before the report-only changes.

The additional public controls used the same instrumented Release executable
on the Codex Linux workspace, with the original font policy and transparent
device chrome. Every control matched its earlier decoded RGBA and reproduced
its encoded PNG independently. The hosted artifact holds canonical benchmark,
geometry, original PNG and heatmap evidence for the primary native suites.

| Control | Measured result |
| --- | --- |
| iOS same font | 8 of 10, mean SSIM 0.9191 |
| Android same font | 8 of 10, mean SSIM 0.9166 |
| iOS raster | 8 swatches, 24 pairwise rows |
| Expanded iOS raster | 15 swatches, 45 pairwise rows |

[Control hashes and reports](controls/manifest.json). Control LPIPS remains
unmeasured. Historical benchmark files remain at their original paths.
