# Native text measurement research

This lane starts at integrated Mirage `2abfd47` and reads both the pinned
Fantom-era React Native source and React Native 0.79.6, the release used by the
frozen same-font Expo references. Their measurement policies differ. The
native platform libraries remain external references.

## Findings from iOS

The pinned Fabric iOS adapter allows `NSLayoutManager` to lay out an attributed
string in an `NSTextContainer` with no line-fragment padding and
`usesFontLeading = NO`. It measures the used rectangle, preserves the container
width after a soft break when `textWidthMode == Auto`, and rounds the measured
size to the physical pixel grid using the Fabric point scale factor and a
0.001 dp epsilon. Native 0.79.6 also preserves the width after soft wrapping,
then uses a plain physical pixel ceiling with no epsilon. An explicit newline
does not trigger this width preservation. TextKit provides its own line and
glyph geometry. The same font file does not make those dimensions equivalent
to SkParagraph's.

[Mirage's pinned iOS adapter](https://github.com/facebook/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/react/renderer/textlayoutmanager/platform/ios/react/renderer/textlayoutmanager/RCTTextLayoutManager.mm)
· [Pinned rounding helper](https://github.com/facebook/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/react/renderer/textlayoutmanager/TextMeasurementRounding.h)
· [Frozen-release iOS adapter](https://github.com/facebook/react-native/blob/v0.79.6/packages/react-native/ReactCommon/react/renderer/textlayoutmanager/platform/ios/react/renderer/textlayoutmanager/RCTTextLayoutManager.mm)
· [Frozen-release pixel rounding](https://github.com/facebook/react-native/blob/v0.79.6/packages/react-native/React/Base/RCTUtils.m)

## Findings from Android

Fabric prepares a `TextPaint`, uses BoringLayout for a fitting simple line and
StaticLayout elsewhere, and delegates ICU line-break policy, fallback spacing
and font padding to Android. The pinned adapter floors at-most physical widths,
with a tolerance for float round trips, and ceilings exact physical widths.
Android 15 RTL overhang handling can use drawing bounds in specific exact-width
passes. The frozen release uses a different width policy, with ceiling in the
constrained StaticLayout path and container width retained for soft wraps.
Those details must be tested separately before applying the pinned sizing rule
to an older Android reference.

[Mirage's pinned Android adapter](https://github.com/facebook/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactAndroid/src/main/java/com/facebook/react/views/text/TextLayoutManager.kt)
· [Frozen-release Android adapter](https://github.com/facebook/react-native/blob/v0.79.6/packages/react-native/ReactAndroid/src/main/java/com/facebook/react/views/text/TextLayoutManager.java)

Android 15 Minikin sets HarfBuzz ppem and scale in physical pixels. For normal
outline fonts its font hooks get horizontal advances from Android's renderer.
The source explicitly notes OpenType advances can differ for fonts with strong
hinting. HWUI delegates to SkFont widths with hinting, subpixel, edging, bitmap,
linear metrics and auto-hinting flags from Paint. Color bitmap emoji retain
HarfBuzz advance hooks. Android's Paint maps its public hinting-on mode to Skia
normal hinting, so an isolated FreeType monochrome hinting probe can suggest
an explanation without identifying the actual native raster mode.

Pinned SkShaper already routes horizontal advances through SkFont and only
rounds them to integers when subpixel positioning is disabled. SkParagraph's
one-line shaper creates antialiased SkFonts with slight hinting and subpixel
positioning enabled. The pinned FreeType port maps slight hinting to
`FT_LOAD_TARGET_LIGHT` with linear metrics, normal hinting to
`FT_LOAD_TARGET_NORMAL`, and black-and-white masks to
`FT_LOAD_TARGET_MONO`. A follow-up can test physical-density advances and
platform font flags in the existing callbacks. That is smaller than
replacing the shaper or reproducing Minikin's line breaker. Keep shaping
advance experiments separate from vertical font padding.

[Android 15 HarfBuzz hooks](https://android.googlesource.com/platform/frameworks/minikin/+/refs/tags/android-15.0.0_r1/libs/minikin/LayoutCore.cpp)
· [Android 15 SkFont bridge](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-15.0.0_r1/libs/hwui/hwui/MinikinSkia.cpp)
· [Android Paint hinting behavior](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-15.0.0_r1/libs/hwui/jni/Paint.cpp)
· [Pinned SkShaper callbacks](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/modules/skshaper/src/SkShaper_harfbuzz.cpp)
· [Pinned SkParagraph default font flags](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/modules/skparagraph/src/OneLineShaper.cpp)
· [Pinned FreeType load flag mapping](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/src/ports/SkFontHost_FreeType.cpp)

## Experiment and measured replay

The opt-in iOS-width variant consumes `MIRAGE_TEST_SKPARAGRAPH_IOS_WIDTH=1`
alongside `MIRAGE_TEST_SKPARAGRAPH=1` on a profiled iOS render. In Fantom's
measurement callback, it uses SkParagraph's longest line and measured height
as starting points, keeps the incoming finite width in Auto mode after visible
soft wrapping, then calls React Native's existing physical rounding helper.
This runs before Yoga's constraint clamp and leaves painting and shaping
unchanged. It excludes hidden wrap detection on truncated lines. Pinned
SkParagraph still floors its own internal line constraint to a logical point,
which this measurement-only experiment does not change.

A replay on the public 3× iOS callbacks compared prior hosted SkParagraph C0
box heights with the unchanged native reference. Across eight primary crops,
mean absolute height error changed from 1.542 to 1.458 dp under the pinned
epsilon and stayed at 1.542 dp when applying the frozen release's exact
ceiling. The pinned epsilon worsened Japanese, nested attributes, and emoji by
0.333 dp apiece. Japanese error was 6.000 dp before replay and 6.333 dp after.
The 150 dp stretched widths in the original sheet cannot prove the intrinsic
width rule. The replay measures hypothetical geometry only. It cannot establish
changed wrapping, rendered fidelity, performance, or a compiled result.

The separate `fixtures/typography/ios-width` fixture constrains the parent
while keeping each child Text intrinsic, so a C0 and candidate run can expose
width differences between soft wrapping, hard breaks, aligned paragraphs,
fractional widths, and ellipsis. It is outside the frozen denominator and has
no new native capture. Use both a rendered comparison and a matching native
control before enabling this policy. Keep the current default.

[Replay JSON](../artifacts/typography/research/ios-width/replay.json)
· [Source C0 callbacks](../artifacts/typography/research/ios-width/prior-c0-ios-callbacks.log)
· [Hosted C0 artifact](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47560139776/artifacts/15949279405)
· [Pinned SkParagraph internal width handling](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/modules/skparagraph/src/ParagraphImpl.cpp)

The C0 control rendered the separate sheet at 1206 × 2622 in loopback-only
Linux with fast PNG. Independent requests within the same retained session
produced identical PNG bytes. For example, the declared 118 dp soft-wrap
container yielded an 88 dp Text box while the explicit-newline case used
59 dp and the fractional-width case used 69 dp. These are C0 layout
observations only. The candidate comparison remains a separate hosted run.

[C0 screenshot](../artifacts/typography/research/ios-width/c0-intrinsic.png)
· [C0 fixture geometry and checksums](../artifacts/typography/research/ios-width/c0-intrinsic-summary.json)
