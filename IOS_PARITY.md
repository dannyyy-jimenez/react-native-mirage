# iOS parity investigation

This is a source investigation at React Native commit
`d1204acd5c8fce70bcb53c76dbf304a78fd22887`. The upstream baseline is Fantom's
Android JavaScript target running on Linux with Fabric, Yoga and CPU Skia.
Fidelity against iOS is **unmeasured**. The adapter below is a design for
future experiments.

## Differences that affect previews

| Priority | Area | Observed behavior and implications |
| --- | --- | --- |
| 1 | Platform and module selection | The Fantom runner requests Android from Metro, while Fantom's host platform is detected separately. The iOS Platform module declares `OS: 'ios'`, resolves `Platform.select` in iOS, native, default order, and loads iOS constants from a TurboModule. An iOS profile must select iOS modules during bundling and supply the corresponding native contracts. A fixture may produce a different component tree before any layout calculation. [Fantom runner][runner], [Fantom host detection][host], [Platform.ios.js][platform] |
| 1 | Text measurement and font selection | Fantom measures and paints with a shared Skia layout, FreeType and explicitly registered fonts. Its default faces include DejaVu Sans and Noto Color Emoji. HarfBuzz shapes emoji sequences. General script shaping, text decorations and head or middle ellipsis are unsupported upstream. iOS builds attributed text using UIKit font properties and TextKit layout. Font selection, fallback and shaping differences can change wrapping and intrinsic dimensions and shift surrounding views. Use the same licensed app fonts on both sides when measuring parity. [Fantom rendering][rendering], [Fantom text layout][font], [iOS attributed text][attributes], [iOS text layout][textkit] |
| 1 | Line height and baseline | Fantom's painter uses `(line.height - line.ascent) / 2 + line.ascent` for its baseline inside each line. iOS sets paragraph line-height bounds, applies a font-line-height-dependent baseline offset and disables TextKit font leading. Its feature flags can also change behavior for compressed lines and tall inline attachments. Compare wrapped lines and baseline positions separately from bounding boxes. [Fantom baseline][baseline], [iOS line height][lineheight], [iOS baseline offset][offset], [iOS inline attachment layout][attachments] |
| 1 | Yoga configuration and pixel rounding | Fabric uses the shared Yoga implementation. It sets errata and point scale while configuring the layout tree, and UIKit initializes these inputs using screen scale, layout direction, physical-edge swapping and font-size multiplier. Fantom initializes fixed viewport constraints and left-to-right direction with the supplied density and font scale. Match these inputs and feature flags first. Yoga rounds using absolute geometry and text-specific rules, so keep Fabric frames in points through painting and avoid a second per-view snap. Measure residual pixel edge differences at 1×, 2× and 3×. [Fantom surface][surface], [iOS surface layout context][iossurface], [Fabric Yoga configuration][yoga], [Yoga pixel grid][grid] |
| 2 | Images | Fantom supports local PNGs and base64 PNG data, maps Metro assets through the selected density, and handles resize modes and tint. iOS uses image loader requests and a clipped image view with resize-mode-to-content-mode translation and trilinear minification. Matching source size and selected variant precedes checking crop, sampling, alpha and tint. Surface unsupported formats and unresolved remote assets. [Fantom rendering][rendering], [iOS image component][image], [iOS resize modes][resize] |
| 2 | Borders and clipping | Fantom paints solid borders and rounded corners and clips descendants to rounded bounds. iOS can use layer corner curves, separate border layers and masks, with clipping behavior affected by padding-box clipping and the component's style. Start with asymmetric radii, asymmetric border widths, picture overflow and edges at fractional point coordinates. [Fantom rendering][rendering], [iOS layer styling][view], [iOS mask application][mask] |
| 3 | Shadows | Fantom's renderer documents platform shadows as unsupported. iOS handles layer-shadow paths based on view geometry and has separate Core Animation layers for `boxShadow`. Report the specific unsupported effect and leave any Skia approximation marked as such. [Fantom rendering][rendering], [iOS layer shadows][shadow], [iOS box shadows][boxshadow] |
| 3 | Native controls | Fantom's text-input stub measures supported values and placeholders using its own text layout. UIKit controls introduce separate native behavior and styling, for example `Switch` uses `UISwitch`. A component descriptor or JS module can be present while its UIKit appearance remains unsupported. [Fantom text input][input], [iOS switch][switch] |

## Proposed adapter

Keep a versioned profile for each target. The profile travels with the fixture
to the bundler and the C++ host and is persisted with render diagnostics. It
contains the target OS and API level, logical viewport, point scale, font
scale, layout direction and edge swapping, locale, theme, safe-area insets,
font manifest, asset policy and feature flags. The host OS remains Linux.
Cache Metro bundles and runtimes by profile plus resolved dependency graph so
that different platform modules, constants and assets cannot share stale
state.

Use process-scoped profiles initially. The upstream font registry and JS
dimensions have shared state. A pooled runtime can render multiple fixtures
using a compatible profile and font manifest. Workers with differing profiles
or font manifests can be isolated at the process boundary until shared state
is explicitly scoped.

- **Bundle and host initialization.** Set Metro's target platform and native
  suffix handling in step with the host profile. Register only the needed
  iOS-flavored TurboModules and Fabric descriptors. Route missing contracts
  to a fixture diagnostic that names the module or component and records
  which manifest or adapter was used. Keep fixture providers outside the C++
  layer.
- **Surface and text measurement.** Pass the profile through Fantom's
  surface start and constraint updates using the existing Fabric
  `LayoutConstraints` and `LayoutContext`. Keep Yoga's point rounding
  and node configuration upstream. Select the text service through the
  component descriptors. Its output should represent line ranges,
  baselines, glyph runs and attachment bounds. Use the same prepared text
  layout for measurement and painting so a line-break change affects
  Fabric and the pixels consistently.
- **Mounted-tree painting and capabilities.** Keep using Fantom's CPU Skia
  painter. Start with upstream primitives, adding focused policies at
  image sampling, clipping or paint operations only when native captures
  justify changes. Track capabilities per component and feature, including
  approximated and unsupported states. Emit diagnostics alongside the PNG
  and attach the profile and adapter version to the result.
- **Assets.** Resolve exact Metro variants and bind explicit font faces by
  family, weight and style from a licensed fixture manifest. Treat missing
  faces as visible diagnostics and use pinned open fallback fonts. Support
  externally supplied app assets with the appropriate permissions. Apple
  fonts and frameworks stay out of the Linux build and artifacts.

## Calibration order

1. Capture the same small fixtures on iOS and Android with matching component
   state, React Native version, logical viewport, pixel ratio, font scale,
   text direction, theme and asset bytes. Record device, OS, feature flags
   and provenance. Keep production captures in the authorized private suite.
2. Validate the platform branch and layout inputs. Compare mounted bounds
   for fractional coordinates, flexbox, absolute positioning and RTL at
   each density. Keep measurement in logical points and compare raster
   pixels at native dimensions.
3. Test text with shared licensed fonts first. Check exact line breaks and
   compare baseline and line height for mixed styles, wrapping, truncation
   and inline attachments. Add fallback, bidi and general shaping cases
   as separate coverage items.
4. Compare image crop, solid fills, border and clip masks, and overlapping
   layers. Treat native controls and shadows as distinct capabilities.
   Keep failed and unsupported cases in the coverage counts and record
   missing references as unmeasured.

[runner]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/runner/runner.js
[host]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/runner/getHostPlatform.js
[platform]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/Libraries/Utilities/Platform.ios.js
[rendering]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/__docs__/rendering.md
[font]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/render/TextLayout.cpp
[baseline]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/render/TextLayout.cpp#L658
[attributes]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/react/renderer/textlayoutmanager/platform/ios/react/renderer/textlayoutmanager/RCTAttributedTextUtils.mm
[textkit]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/react/renderer/textlayoutmanager/platform/ios/react/renderer/textlayoutmanager/RCTTextLayoutManager.mm
[lineheight]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/react/renderer/textlayoutmanager/platform/ios/react/renderer/textlayoutmanager/RCTAttributedTextUtils.mm#L249
[offset]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/react/renderer/textlayoutmanager/platform/ios/react/renderer/textlayoutmanager/RCTAttributedTextUtils.mm#L345
[attachments]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/react/renderer/textlayoutmanager/platform/ios/react/renderer/textlayoutmanager/RCTTextLayoutManager.mm#L461
[surface]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/TesterAppDelegate.cpp#L270
[iossurface]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/React/Fabric/Surface/RCTFabricSurface.mm#L189
[yoga]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/react/renderer/components/view/YogaLayoutableShadowNode.cpp#L546
[grid]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/yoga/yoga/algorithm/PixelGrid.cpp
[image]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/React/Fabric/Mounting/ComponentViews/Image/RCTImageComponentView.mm
[resize]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/react/renderer/imagemanager/platform/ios/react/renderer/imagemanager/RCTImagePrimitivesConversions.h
[view]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/React/Fabric/Mounting/ComponentViews/View/RCTViewComponentView.mm
[mask]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/React/Fabric/Mounting/ComponentViews/View/RCTViewComponentView.mm#L1493
[shadow]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/React/Fabric/Mounting/ComponentViews/View/RCTViewComponentView.mm#L1182
[boxshadow]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/React/Fabric/Mounting/ComponentViews/View/RCTViewComponentView.mm#L1469
[input]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/stubs/FantomTextInput.h
[switch]: https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/React/Fabric/Mounting/ComponentViews/Switch/RCTSwitchComponentView.mm
