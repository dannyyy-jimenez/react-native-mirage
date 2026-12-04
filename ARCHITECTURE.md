# Architecture

Mirage uses React Native's private Fantom integration runner at commit
`d1204acd5c8fce70bcb53c76dbf304a78fd22887`. Treat the JS and C++ interfaces as
revision-specific. The upstream Linux workflow tests the native
`fantom_tester` executable on Ubuntu. The Android SDK supplies build
dependencies and CMake/Ninja. Rendering itself happens in a Linux host process.

```mermaid
flowchart LR
  F[Fixture, props, providers, assets] --> M[Metro bundle]
  M --> H[Hermes and JSI]
  H --> R[React and Fabric]
  R --> Y[Yoga and Fantom text measurement]
  Y --> T[Fabric mounting transactions]
  T --> S[CPU Skia paint]
  S --> P[Pixel SHA-256 and PNG]
```

## Runtime and bundles

- The Fantom Jest runner generates an entry point, bundles with Metro and
  optionally compiles Hermes bytecode with the matching `hermesc`. The Metro
  config uses React Native's transformer, disables automatic InitializeCore
  injection, and records native asset file paths. The public test runner and
  upstream REPL request Android platform resolution. Stable native asset
  lookup comes from Fantom's setup and asset resolver. Extensions for external
  projects belong in fixture resolution and allowlisted Metro watch folders.
- The executable initializes a bridgeless React host. `TesterAppDelegate`
  installs the mounting manager, a flushable message queue, a Fantom timer
  registry, and the React Native platform module providers. Hermes evaluates the
  initial bundle and either invokes the test entry point or accepts further
  requests in the same runtime. The native tester and Hermes shared library are
  built together, including debugger support.
- The upstream REPL starts a persistent Metro server and tester, loads a warm-up
  bundle, then evaluates modules-only deltas or transformed snippets. The
  native stdin protocol accepts a decimal byte count followed by the request
  payload. The JS runner handles structured output and persists REPL bindings.
  Reuse this session path when measuring warm work. Module identity, globals,
  timers, active surfaces and caches need explicit lifecycle boundaries across
  independent fixtures. Display metrics are runtime-global, so roots with
  different densities or viewport dimensions also need independent runtimes.
- The OSS `TesterTurboModuleProvider` returns no extra modules. The app
  delegate supplies built-ins such as `NativeFantom`, CPU time, image
  loading and the platform defaults. OSS HTTP and WebSocket paths use stubs.
  Provider dispatch and `StubComponentRegistryFactory` are the extension
  points for required native modules and Fabric components. Report unsupported
  modules and views by name. Approve adapters per fixture, with behavior and
  visual limitations recorded.

## From layout to PNG

- Fabric surfaces receive viewport constraints, layout direction, pixel scale
  and font scale. `YogaLayoutableShadowNode` applies its normal point scale
  rounding and conformance errata, with `YGErrataAll` as the tree default.
  Font scale changes invalidate applicable cached measurement.
- Fantom's `TextLayout.cpp` implements the Fabric text layout manager and
  shares line construction and metrics with painting. FreeType supplies font
  metrics and glyphs with registered DejaVu Sans and Noto Color Emoji defaults.
  HarfBuzz shapes color emoji sequences. Fixture fonts register through
  `NativeFantom.registerFont` before mount. General script shaping,
  decorations and head/middle ellipsis have gaps. Treat generated baselines
  as Fantom behavior until compared with device captures.
- `TesterMountingManager::executeMount` applies the Fabric mutation list to
  an in-memory `StubViewTree`, reports the mount and marks the renderer dirty.
  Skia paints mounted child order and uses Yoga frames. The painter implements
  views, text, text input, PNG images and scroll views, including backgrounds,
  solid borders, rounding, opacity and overflow clips. Image inputs may be
  pinned Metro PNG assets, local PNGs or PNG data URIs. Native chrome, shadows,
  perspective and arbitrary native controls have limited or absent coverage.
- `root.takeScreenshot()` paints the current mounted revision into an immutable
  bitmap. Flush work explicitly before capture and fix animation time. The
  screenshot object hashes dimensions and premultiplied RGBA rows with SHA-256.
  `saveToFile()` lazily encodes and caches PNG bytes. This allows a raster span
  around capture and an encoding span inside `Screenshot::getPNG`, with file
  I/O measured independently.
- Skia's upstream configuration disables GPU, platform font managers,
  low-precision raster stages and floating-point contraction. Fantom applies
  scalar-raster and sprite compositing patches to the prepared Skia copy.
  Reuse the pinned build and fonts to control rounding, blending and layout.
  Measure repeated hashes in the actual pinned environment.

## Linux build graph

The upstream command is `CC=clang CXX=clang++ yarn workspace @react-native/fantom build`.
Use the root lockfile and Node 22.14.0 with Yarn 1.22.22. The upstream Gradle
wrapper pins 9.4.1. Fantom defaults to SDK CMake 3.30.5. Android configuration
pins AGP 9.2.1, compile SDK 37, build-tools 37.0.0 and NDK 28.2.13676358. The CI action
installs Clang without pinning its exact version. The measured CI artifact's
CMake metadata records Clang 14.0.0. The Docker recipe selects that version
from the pinned Ubuntu-based SDK image and checks it before compiling. The tester target
uses C++20 and the upstream Gradle task configures a Debug build.

Gradle stages React Native codegen, Hermes headers and shared library, and the
versioned native dependencies. CMake links ReactCommon, ReactCxxPlatform,
Yoga, the OSS provider, Hermes and BoringSSL. The Skia target bootstraps GN
through Python 3 and builds with Ninja. Upstream CI places `libhermesvm.so`
next to `fantom_tester` and sets `LD_LIBRARY_PATH` to that directory. See
[THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES) for dependency versions and terms.

## Platform adapters and provenance

Keep target module resolution and platform constants paired. A future iOS
profile should provide a coherent target resolution, surface defaults,
measurement backend and asset policy using Fantom's existing extension points.
Text metrics feed Yoga before Fabric commits. Device comparison belongs in a
separate stage with genuine native captures. See [iOS parity](IOS_PARITY.md).

Run external code in isolated workers with explicit viewport, density, locale,
theme, time, assets and props. Keep private source, assets, images and
identifying metadata outside public history. Disable network at rendering
time and bound workers by CPU, memory and time. Report incomplete renders and
unsupported features as separate outcomes.

Upstream source at the audited revision includes the
[Fantom tree](https://github.com/react/react-native/tree/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom),
[rendering documentation](https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/__docs__/rendering.md),
and [Linux CI build action](https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/.github/actions/build-fantom-runner/action.yml).

## Device profile boundary

The versioned [device profile](DEVICE_PROFILES.md) supplies a logical window
and screen separately. Mirage stages the fixture and sets its JavaScript
device metrics before import. Metro resolves and transforms staged fixture
files for the selected platform. Fantom internals keep their Android host
configuration and native modules. The wrapper passes logical constraints,
density and font scale to Fantom, which uses them for Fabric, Yoga and native
pixel capture. The reference app and CPU renderer share the fixture
source. [Native reference](IOS_REFERENCE_CAPTURE.md)
