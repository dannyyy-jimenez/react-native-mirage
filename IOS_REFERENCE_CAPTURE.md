# iPhone 16 Pro native reference

The public Journey plan fixture ran in Expo Go 2.33.17 with Expo SDK 53
and React Native 0.79.6 on an iPhone 16 Pro simulator running iOS 27.0.
The fixture confirmed the native Fabric binding. Both screen and window
measured 402 × 874 points at 3×, with font scale 1. The safe area provider
reported frame (0, 0, 402, 874) and insets of 62 points at the top and
34 at the bottom. The app reported light appearance and en-US locale.
The separately configured 54-point status bar height comes from published
measurements. [Capture metadata](reference/ios/metrics.json) · [Apple display specifications](https://support.apple.com/en-us/121031) · [Published simulator measurements](https://useyourloaf.com/blog/iphone-16-screen-sizes/)

The native PNG was captured at 1206 × 2622 through CoreSimulator in an Expo
macOS sandbox using the Expo plugin. The Expo Simulators connector's
automation screenshot exposes a 0.3× preview. The sandbox allowed direct
capture of the original pixel buffer. The app was inspected with
`agent-device` and the developer menu was closed before capture.
No production application source or assets were uploaded for this
synthetic reference. [Native PNG](artifacts/iphone-16-pro-native-ios27.png) · [Linux PNG](artifacts/iphone-16-pro.png)

## Reproduce the native fixture

1. Scaffold a blank SDK 53 Expo project and install
   `react-native-safe-area-context` using Expo's tooling. Copy
   [App.js](reference/ios/App.js) into the root and
   [the shared fixture](fixtures/device.js) as `DeviceFixture.js`.
2. Install the SDK 53 Expo Go simulator build or the matching Fabric-enabled
   development build. Use an iPhone 16 Pro simulator on iOS 27.0 in portrait,
   with default text size, light appearance and en-US locale. Start Metro
   from the reference project and open the fixture in the installed app.
3. Check the `MIRAGE_REFERENCE` log for dimensions, scale, safe area and
   Fabric. Confirm the fixture is visible and system overlays are dismissed.
   Capture the original PNG and record its dimensions and hash.

```sh
xcrun simctl io <device-udid> screenshot native-ios.png
```

For a hosted Expo Simulators session with authenticated controller access,
use `agent-device screenshot native-ios.png --pixel-density 3`. Stop the
session after capture. Keep the reported device and runtime alongside the
reference, since devices with the same pixel dimensions can have different
rendering behavior.

## Compare without resampling

```sh
python3 benchmarks/fidelity/compare.py reference/ios/manifest.json results/ios-reference
```

The full-screen comparison includes the native status bar. The Linux image
paints the app across the full screen and leaves operating-system icons to
the native reference. The report also reflects differences in typography
and framework runtime versions. [Comparison JSON](artifacts/device-fidelity/results.json) · [Side by side](artifacts/device-fidelity/iphone-16-pro-full-ios-mirage-side-by-side.png) · [Heatmap](artifacts/device-fidelity/iphone-16-pro-full-ios-mirage-heatmap.png)
