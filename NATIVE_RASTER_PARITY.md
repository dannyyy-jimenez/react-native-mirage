# Native raster parity

A controlled non-text fixture matched four swatches exactly on iOS and Mirage,
including the fractional rectangle. The remaining differences were confined
to pixels adjacent to color transitions. The two iOS runtime versions
matched seven of eight swatches exactly. Changing the iOS reference version
changed only the rotated rectangle in this experiment.

## Version control

The same [fixture](fixtures/raster/Specimen.js) rendered into a 402 × 874 dp
viewport at 3×. All eight fixed rectangles are inside the app content and
there is no typography, system chrome, safe-area padding or dynamic input
inside the scored rectangles. The two native captures used the same
iPhone 16 Pro simulator on iOS 27.0 (24A434), portrait and light appearance,
with Fabric enabled. The old reference runs Expo SDK 53.0.27, Expo Go 2.33.17
and React Native 0.79.6. The new reference runs Expo SDK and Expo Go 58.0.7
and React Native 0.88.0. The two apps use their matched React Native JS
versions. Mirage ran the pinned Fabric/Yoga/Hermes/Skia tester and iPhone
16 Pro profile on x86-64 Debian 13. The Fantom pin is from React Native
development main. [Capture profiles and hashes](artifacts/native-raster/provenance.json)

The two native Expo/RN builds change together. This experiment measures
whether a native version change affects each sample. Attribution to an
individual React Native or Expo change would require a narrower experiment.

## Measurements

| Sample | Changed pixels, iOS 0.79.6 vs 0.88.0 | Changed pixels, iOS 0.88.0 vs Mirage | SSIM, iOS 0.88.0 vs Mirage |
| --- | ---: | ---: | ---: |
| Solid fill | 0 | 0 | 1.000000 |
| Fractional rectangle | 0 | 0 | 1.000000 |
| Straight solid border | 0 | 0 | 1.000000 |
| Asymmetric rounded border | 0 | 603 | 0.999755 |
| Rounded clip | 0 | 525 | 0.997328 |
| Overlapping children under group opacity | 0 | 0 | 1.000000 |
| 13° rotation | 950 | 941 | 0.999776 |
| PNG cover sampling | 0 | 5,708 | 0.999930 |

Each swatch contains 141,192 pixels. The harness compares decoded sRGB RGBA
samples at identical capture coordinates. It marks pixels that have a
different horizontal or vertical neighbor in either source, and classifies
all remaining pixels as flat neighborhoods. Across all 24 pairwise swatch
comparisons, zero changed pixels occurred in flat neighborhoods. Crop-local
bounds enclose every pixel different from the specified opaque background.
This measure picks up antialias coverage, including very faint pixels.

The rotated rectangle had equal crop-local bounds in newer iOS and Mirage.
Older iOS was inset by one pixel on each side. SSIM against Mirage rose from
0.996577 to 0.999776 when using the newer native reference. The number of
changed pixels rose from 900 to 941, while mean absolute channel error
among transition-adjacent pixels fell from 10.75 to 2.35 out of 255.
A pixel-change count alone would miss the lower severity.

Fantom applies Skia antialiasing to fills and rounded clips, uses a saved
alpha layer for group opacity, and uses linear filtering for PNGs. UIKit
configures Core Animation filtering on image layers. Both iOS releases set
the view layer's edge antialiasing flag for the rotated transform. That
shared flag is insufficient to explain the observed rotation difference.
Transition proximity is a diagnostic for changes around visible boundaries
and texture gradients. It does not identify which raster operation caused
a discrepancy. [Fantom painter](https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/render/ImageRenderer.cpp) · [iOS image sampling](https://github.com/react/react-native/blob/v0.88.0/packages/react-native/React/Fabric/Mounting/ComponentViews/Image/RCTImageComponentView.mm#L38) · [iOS transforms 0.79.6](https://github.com/react/react-native/blob/v0.79.6/packages/react-native/React/Fabric/Mounting/ComponentViews/View/RCTViewComponentView.mm#L299) · [iOS transforms 0.88.0](https://github.com/react/react-native/blob/v0.88.0/packages/react-native/React/Fabric/Mounting/ComponentViews/View/RCTViewComponentView.mm#L424)

Keep the newer reference as an additional comparator and preserve the
measured older baseline for historical comparisons. This run supports
isolating border, clip, image filtering and rotation edge pixels during
future raster experiments. The sample set covers this viewport and density.
Android and an iOS native build at the exact Fantom revision were unmeasured.

[Machine-readable results](artifacts/native-raster/results.json) ·
[iOS version comparison](artifacts/native-raster/ios-rn079-vs-ios-rn088-side-by-side.png) ·
[iOS version heatmap](artifacts/native-raster/ios-rn079-vs-ios-rn088-heatmap.png) ·
[New iOS vs Mirage](artifacts/native-raster/ios-rn088-vs-mirage-main-side-by-side.png) ·
[New iOS vs Mirage heatmap](artifacts/native-raster/ios-rn088-vs-mirage-main-heatmap.png)

## Reproduce

1. Copy `fixtures/raster/{Specimen.js,cases.json,asset.js}` alongside
   `reference/raster/App.js` in a blank Expo project, with that reference
   file as the app entry. Set Expo and React Native to the exact matched
   versions above. The probe logs device metrics, native RN version and the
   Fabric binding with prefix `MIRAGE_RASTER_PROFILE`.
2. Install the corresponding Expo Go archive on the selected iPhone 16 Pro
   simulator, run the local Metro server and open the fixture. Confirm the
   eight visible swatches and absence of developer overlays. Capture
   original PNGs with `xcrun simctl io <udid> screenshot <output.png>`.
3. Render Mirage with the pinned tester and compare. The written visual
   panels crop to app content with no resampling.

```bash
MIRAGE_RENDER_MODE=device scripts/render.sh /tmp/mirage-main.png fixtures/raster
python3 benchmarks/fidelity/raster_probe.py /tmp/raster-results.json \
  ios-rn079=artifacts/native-raster/ios-rn079.png \
  ios-rn088=artifacts/native-raster/ios-rn088.png \
  mirage-main=/tmp/mirage-main.png --visuals /tmp/raster-visuals
```
