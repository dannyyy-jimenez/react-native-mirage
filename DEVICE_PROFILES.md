# DeviceProfile v1

A profile records the target platform and OS version, logical screen and window
geometry, pixel density, font scale, safe area, orientation, appearance, locale,
layout direction, and status bar and system chrome policy. The window rectangle
is expressed in logical points relative to the screen origin. Safe area insets
are relative to the window frame. Android profiles also provide the integer
`androidApiLevel` returned by `Platform.Version`.

```sh
./scripts/render.sh results/iphone-16-pro.png device
MIRAGE_RENDER_MODE=screen ./scripts/render.sh results/window.png device
MIRAGE_RENDER_MODE=component MIRAGE_COMPONENT_SIZE=320x240 ./scripts/render.sh results/component.png device
```

The `device` fixture defaults to the checked-in iPhone 16 Pro portrait profile.
Set `MIRAGE_DEVICE_PROFILE` to another v1 JSON path. A
`MIRAGE_PIXEL_DENSITY` override changes the raster scale, Yoga's pixel grid,
`PixelRatio` and both sets of display metrics. At 3× the iPhone profile produces
1206 × 2622 pixels. Fantom paints at the target resolution.

| Mode | Fabric viewport | Safe area |
| --- | --- | --- |
| Component | Explicit `MIRAGE_COMPONENT_SIZE` | Zero insets for the isolated component |
| Screen | Profile window size | Profile window safe area |
| Device | Profile screen size, with the window positioned inside it | Profile window safe area |

Profile-aware fixtures export a React component from `index.js`. Mirage
configures `Dimensions`, `Platform`, appearance and safe area metrics before
importing the component, and restores profile dimensions after each Fantom
root is created. `useWindowDimensions` and `PixelRatio` then read the same
metrics even when the isolated component viewport is smaller. Font scale
and point scale go to Fantom alongside the Fabric viewport. Fixture-side Metro
resolution and platform inlining use the same target.

The platform adapter covers fixture JavaScript on Fantom's Linux host.
RN internals retain Fantom's Android host modules and native controls
remain subject to Fantom support. The safe-area adapter supplies static
provider metrics and common hooks and spacing behavior. Profile RTL sets
the React subtree's Yoga direction. Locale is exposed through the profile
and I18nManager metadata. Native locale services, appearance transitions,
interactive window changes and status bar drawing remain outside this
adapter. The device viewport leaves native system chrome transparent where
the component does not paint. A full-window app can paint its own background
across the safe area.

## Compatibility

Mirage targets React Native 0.76 and newer component source using Fabric and
the New Architecture. The pinned Fantom runtime supplies the renderer for all
fixtures. Each source app can still have version-specific JS and native module
requirements. The validated production source fixtures use React Native
0.79.6. [Production fixture coverage](PRODUCTION_FIXTURES.md)

Run the geometry tests with a staged Fantom runtime and Pillow.

```sh
node --test tests/device-render.test.mjs
```

See the [native reference procedure](IOS_REFERENCE_CAPTURE.md) and
[performance benchmark boundaries](BENCHMARKS.md).

## Device presets with system chrome

The Node fixture API selects the full device viewport and draws the profile's
system chrome automatically.

```js
const {ios, android} = require('./runtime/devices.cjs');

await ios.iphone16Pro.render('./fixtures/my-screen', {output: './ios.png'});
await android.reference15.render('./fixtures/my-screen', {output: './android.png'});
```

The first argument is a fixture directory exporting a React Native component
from `index.js`. Components run in Fantom's Hermes runtime. The same presets
are available through `MIRAGE_DEVICE_PROFILE=ios.iphone16Pro` and
`MIRAGE_DEVICE_PROFILE=android.reference15` with `scripts/render.sh`.

Chrome is drawn over the application window in full-device mode at the
profile's native density. Existing transparent profiles preserve historical
benchmark output. Screen and component modes contain application pixels only.
The iPhone 16 Pro reference has no visible bottom indicator. The Android 15
reference includes a gesture pill. Both presets use a fixed 9:41 clock for
repeatability.

The iOS clock uses the bundled Mirage Clock subset of Inter, licensed under
SIL OFL 1.1. The Wi-Fi indicator uses two rounded arcs and a dot. The glyphs
and typography can differ from the native captures. Appearance and visibility come
from the profile. Live system state, navigation modes, landscape, and
application-driven status bar changes have no modeled variants yet.
