# iPhone 16 Pro reference capture

The portrait profile is 402 × 874 logical points at 3× scale, with a 1206 ×
2622 pixel full-screen image. Use top 62, right 0, bottom 34 and left 0 points
as safe-area defaults for a full-screen provider, yielding 402 × 778 points
inside the safe area. Capture-time insets come from the app's actual
`SafeAreaProvider` frame and system state. The 54-point status bar height is
a separate measurement. [Apple display specifications](https://support.apple.com/en-us/121031),
[iPhone 16 Pro simulator measurements](https://useyourloaf.com/blog/iphone-16-screen-sizes/)

## Capture status

No native fixture screenshot was captured in the Cloud session. The Expo
connector requires a linked project UUID or `@owner/slug`. The public
fixture harness has no linked Expo project in this workspace. The connector's
automation screenshot returns a 0.3-scale preview. Native pixel comparisons
need a full-resolution PNG from the simulator controller. The Cloud shell
has no Expo token or cached session and could not install EAS CLI because
the package registry proxy connection failed. Native fidelity remains
unmeasured.

## Capture procedure

Use a reference app built with the same React Native source and shared fixture.
If an Expo SDK uses a different React Native version, record it in provenance
and treat the screenshot as a separate comparator. Use the checked-in public
fixture without visual substitutions.

1. Set the iPhone 16 Pro simulator to portrait, default text size, matching
   appearance and locale. Confirm the simulator model and runtime build. Log
   window and screen dimensions, pixel density, font scale, safe-area
   provider frame and measured insets from the rendered app. Record the
   application, fixture and RN revisions.
2. In an authenticated, linked public fixture project, run
   `npx --yes eas-cli@latest simulator:availability --json` and
   `npx --yes eas-cli@latest simulator:devices --platform ios`. Use the
   catalog's exact iPhone 16 Pro identifier. Launch the matching simulator
   build on the hosted device. An EAS simulator build or native build may
   be produced independently from the Linux renderer.
3. Verify the fixture test ID is mounted and the UI is stable, then capture
   the unscaled PNG. Check the capture dimensions and optionally record the
   fixture's bounds for a fixed, disclosed crop. Keep the original and
   avoid resampling. Full-screen comparisons with system UI score an
   additional feature beyond the React Native content. Compare the same
   content rectangle when the renderer omits system UI.
4. Stop the session and clear its local generated credentials. Record the
   reference PNG hash, PNG dimensions, capture settings and any crop in
   the fidelity result alongside the platform profile.

```sh
# Run after the matching app is installed, open and showing the fixture.
npx --yes eas-cli@latest simulator:exec npx agent-device@latest screenshot native-ios.png --pixel-density 3
npx --yes eas-cli@latest simulator:stop
```

A local Apple toolchain can collect the same baseline through
`xcrun simctl io <device-udid> screenshot native-ios.png` once the same
fixture is mounted.
