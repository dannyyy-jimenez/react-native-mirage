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

## Expanded border, clip and sampling controls

The second sheet holds frame coordinates and source pixels fixed and varies
one rendering property at a time. It keeps straight fill and straight
border as controls. Rounded fill separates outer curve coverage from the
thin, thick and asymmetric border rings. Transparent and opaque clipping
parents distinguish clip coverage from compositing over a painted parent.
The visible overflow sibling checks the unclipped control. The same opaque
64 × 128 PNG is supplied to cover, contain and stretch both above and below
its source resolution.

The iOS package and native module versions match within each reference
app. The Mirage checkout reports development version `1000.0.0` at
`d1204acd5c8fce70bcb53c76dbf304a78fd22887`. The Expo SDK catalog
advertises 52 SDK entries with no matching package version. Exact native
parity at the Fantom revision remains unmeasured. [Fantom package version](https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/package.json) · [Expo SDK catalog](https://api.expo.dev/v2/versions/latest)

The RN 0.79.6 and 0.88.0 iOS renders produced byte-identical full PNGs on
this second sheet. Each matched its own consecutive screenshot. Two
independent Mirage renders also matched byte-for-byte. The comparison
contains 45 rows, covering all 15 swatches for each of the three source
pairs. No flat-neighborhood pixel changed in any row.
[Expanded PNGs and results](artifacts/native-raster-expanded/) ·
[Capture and package provenance](artifacts/native-raster-expanded/provenance.json)

| Expanded specimen | Changed pixels, iOS 0.88.0 vs Mirage | SSIM |
| --- | ---: | ---: |
| Solid fill | 0 | 1.000000 |
| Straight border | 0 | 1.000000 |
| Rounded fill | 527 | 0.999712 |
| Thin rounded border | 952 | 0.999847 |
| Thick rounded border | 829 | 0.999585 |
| Asymmetric rounded border | 633 | 0.999723 |
| Transparent rounded clip | 262 | 0.999916 |
| Painted rounded clip | 525 | 0.996812 |
| Rounded parent with visible overflow | 263 | 0.999858 |
| Cover magnified | 457 | 0.999999 |
| Contain magnified | 928 | 0.997290 |
| Stretch magnified | 1,061 | 0.999997 |
| Cover minified | 200 | 0.999912 |
| Contain minified | 320 | 0.999268 |
| Stretch minified | 345 | 0.999736 |

**Rounded fills and borders.** The outer crop-local bounds match in all
four rounded cases. The fill-only difference establishes that a border
ring is unnecessary to expose a discrepancy. Increasing border width from
2 to 8 dp decreased the number of different pixels and increased mean
absolute channel error among those pixels from 4.50 to 7.34 on a 0–255
scale. Core Animation uses native rounded layers or a separate border
image on iOS. Fantom paints a rounded fill and clips an even–odd border
ring with Skia. These comparisons locate the difference around curved
transitions. They do not isolate the exact coverage algorithm.
[iOS view layer branches](https://github.com/react/react-native/blob/v0.88.0/packages/react-native/React/Fabric/Mounting/ComponentViews/View/RCTViewComponentView.mm#L1134) ·
[Fantom border ring](https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/render/ImageRenderer.cpp#L113)

**Clipping.** The child starts at crop x = 114 px. With a transparent
parent, all 262 changed pixels occurred at or to the right of that point.
With painted background and overflow visible, all 263 changed pixels
were to its left. With both background paint and clipping active, 261
changed to its left and 264 at or to its right. On the clipped child
side, mean absolute channel error among changed pixels increased from
4.87 with a transparent parent to 18.03 with paint beneath the child.
The controls expose a coverage and compositing interaction. Both
implementations clip at the same bounds, and the visible overflow matches
in extent. Fantom draws the parent fill before applying the Skia rounded
clip. iOS clips through the content view layer's corner radius or mask.
[iOS clip layer](https://github.com/react/react-native/blob/v0.88.0/packages/react-native/React/Fabric/Mounting/ComponentViews/View/RCTViewComponentView.mm#L1369) ·
[Fantom fill and clip](https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/render/ImageRenderer.cpp#L304)

**Image sampling.** Cover and stretch bounds matched at both scales. For
contain, centering the 99 px and 18 px wide fitted images in their frames
places both edges on half pixels. In the magnified swatch at crop y = 57,
iOS x = 130 has exact source gold, and x = 229 is background. Mirage
blends at both positions. The same pattern occurs at x = 121 and 139 at
crop y = 72 in the minified swatch. It explains the measured width
difference of one pixel in both contain outputs. The underlying color
resampler is a separate difference. iOS sets Core Animation trilinear
sampling, while Fantom supplies Skia linear sampling. This fixture
does not isolate the effect of changing the filter independently from
the platform's image and edge alignment behavior.
[iOS resize settings](https://github.com/react/react-native/blob/v0.88.0/packages/react-native/React/Fabric/Mounting/ComponentViews/Image/RCTImageComponentView.mm#L36) ·
[Fantom fit and sampling](https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/render/ImageRenderer.cpp#L216)

No painter changes were needed for this experiment. The two exact
straight-edge controls and the original raster fixture remain available
for regression comparisons.

[Expanded iOS vs Mirage panel](artifacts/native-raster-expanded/ios-rn088-vs-mirage-main-side-by-side.png) ·
[Expanded heatmap](artifacts/native-raster-expanded/ios-rn088-vs-mirage-main-heatmap.png)

To reproduce, follow the same native capture procedure above with
`fixtures/raster-expanded/` in place of `fixtures/raster/`. Use the
same `reference/raster/App.js`. The Linux comparison takes the expanded
swatch manifest explicitly.

```bash
MIRAGE_RENDER_MODE=device scripts/render.sh /tmp/mirage-main.png fixtures/raster-expanded
python3 benchmarks/fidelity/raster_probe.py /tmp/raster-expanded-results.json \
  ios-rn079=artifacts/native-raster-expanded/ios-rn079.png \
  ios-rn088=artifacts/native-raster-expanded/ios-rn088.png \
  mirage-main=/tmp/mirage-main.png --fixture fixtures/raster-expanded/cases.json \
  --visuals /tmp/raster-expanded-visuals
```
