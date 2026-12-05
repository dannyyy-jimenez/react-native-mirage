# Mirage

**Native rendering. Without the device.**

Mirage is an experimental Linux-native React Native visual rendering project for agents, developers and CI. The goal is to execute real component code and produce deterministic PNG previews, layout metadata and diagnostics without macOS, a simulator or a browser.

## Priorities

1. Speed: measure cold and warm end-to-end latency and throughput.
2. Fidelity: compare against native reference captures.
3. iOS parity: close measured platform-specific gaps.

## Status

The Milestone 0 experiment renders React Native components into PNGs on Linux
using upstream Fantom, Hermes, Fabric, Yoga and CPU Skia. It includes a
private, pinned production fixture and measured performance. A public iPhone 16 Pro fixture has a full-resolution native comparison. The pinned source built successfully in GitHub Actions on a standard Ubuntu runner.

[iPhone 16 Pro viewport at 3×](artifacts/iphone-16-pro.png) · [Native reference](artifacts/iphone-16-pro-native-ios27.png) · [Device profiles and render modes](DEVICE_PROFILES.md)

## First milestone

Render an external production React Native component into a PNG on Linux, with reproducible build instructions, measured performance and explicit fidelity limitations. Native reference captures are calibration inputs, not runtime dependencies.

See [roadmap](ROADMAP.md), [architecture](docs/ARCHITECTURE.md), [benchmark specification](docs/BENCHMARK_SPEC.md) and [agent instructions](AGENTS.md).

## License

MIT for original Mirage code; upstream and third-party terms remain applicable. Private benchmark code, assets and data must never be committed here.

## Linux experiment

The Milestone 0 branch uses unmodified Fantom at
`d1204acd5c8fce70bcb53c76dbf304a78fd22887`. Fantom provides the host runtime,
CPU Skia rasterizer, PNG encoder, and Metro REPL. Mirage stages fixtures and
orchestrates capture through that REPL.

Build on Linux x86-64 using Docker, or use `scripts/build-linux.sh` directly
with Node 22.14.0, Corepack/Yarn 1.22.22, Clang 14.0.0, OpenJDK 17, the Android SDK
and NDK versions listed in [architecture](ARCHITECTURE.md), and the usual
C++ build utilities. Android SDK components supply the build tools.

```sh
docker build --platform linux/amd64 -t mirage-fantom-m0 .
mkdir -p results
docker run --rm --network none --cap-drop ALL --pids-limit 128 --cpus 4 --memory 6g \
  --mount "type=bind,source=$PWD/results,target=/results" \
  mirage-fantom-m0 ./scripts/render.sh /results/primitives.png primitives
```

An external fixture directory must export a default synchronous
`capture(outputPath)` function from `index.js`. It can import original app
source, set up providers and explicit adapters, and save a Fantom screenshot.
Mount private input read-only and send output to a separate private mount. The
render wrapper stages the fixture in the Fantom workspace so Metro can resolve
it. Use a single-job container for untrusted fixture code and pass no secrets.

See [feature coverage](SUPPORTED_FEATURES.md), [performance](BENCHMARKS.md),
[fidelity](FIDELITY.md), and [production fixture coverage](PRODUCTION_FIXTURES.md).

For the clean GitHub-hosted build, validation artifacts, and draft package
workflow, see the [CI procedure](docs/CI.md).

For repeated captures of a single fixture, [run a persistent Fantom session](docs/PERSISTENT_RENDERING.md).
### Developer CLI with a precompiled runtime

On Linux x86-64, use Node 22.14.0 with Corepack, Git, Python 3, curl, and Ubuntu
22.04's `libicu70` and `libstdc++6` runtime libraries. Installation prepares
the pinned Fantom JavaScript checkout and verifies the release archive SHA-256
and its internal file manifest. Native compilation, the JDK, and Android SDK
are unnecessary for this workflow.

```sh
# From the Mirage checkout. Alternatively download the CLI tarball from CI.
npm pack

# In the consumer project.
npm install /path/to/react-native-mirage-0.1.0-dev.0.tgz

# After a reviewed version is published, substitute its release tag.
npx --no-install mirage install --version v0.1.0

# Or install a trusted archive and its accompanying SHA-256 file.
npx --no-install mirage install --archive /path/to/mirage-runtime-linux-x86_64.tar.gz \
  --checksum /path/to/mirage-runtime-linux-x86_64.tar.gz.sha256

npx --no-install mirage render --fixture device --output results/device.png \
  --layout results/device.json --diagnostics results/device.diagnostics.json

npx --no-install mirage render --fixture /path/to/fixture --output results/component.png \
  --profile profiles/iphone-16-pro.json --mode component --size 320x240
```

The fixture directory contains an `index.js` that default-exports a React
component. It may import app source copied into the fixture directory and use
explicit providers or native module adapters. `--layout` writes Fantom's
mounted Fabric tree and reports a missing layout if its metrics are unavailable.
The CLI reports Fantom's missing or unsupported image errors and lists the
coverage limits on successful captures. Pass `--diagnostics` to write a JSON
report with the render status and diagnostic codes. See [device profiles](DEVICE_PROFILES.md)
and [supported features](SUPPORTED_FEATURES.md).

The default paths are `.build/react-native` for the pinned checkout and
`.build/runtimes` for verified packages. Set `MIRAGE_RN_ROOT` to reuse a pinned
checkout and `MIRAGE_RUNTIME_HOME` to share an installed runtime between
Mirage clones. Rendering private or untrusted fixture code still requires an
isolated environment with loopback available for Metro.

### Run the exact upstream CI build

The initial captures and timings use the Debug runner produced by React Native's
Ubuntu CI. Prepare the pinned checkout and JS dependencies, then stage the
`fantom-runner-binary` ZIP. The staging script verifies its SHA-256 and extracts
the tester, Hermes and JSI. This binary needs the Ubuntu 22.04 ICU 70 runtime
(`libicu70`) and standard C++ runtime libraries.

```sh
./scripts/build-linux.sh --deps-only
gh api repos/react/react-native/actions/artifacts/15689092005/zip > /tmp/fantom-runner-binary.zip
./scripts/stage-ci-binary.sh /tmp/fantom-runner-binary.zip
./scripts/render.sh results/primitives.png primitives
```

Run external fixture code in the isolated container or in an equivalent network-denied worker.

The initial local Docker source build exhausted the Cloud workspace's disk
quota. GitHub Actions has since completed clean Debug and Release source builds
on standard Ubuntu. The original upstream CI binary ran the unchanged production fixture on Debian 13 and in an offline
Ubuntu 24.04 container. Independent captures matched byte for byte.
[Upstream Ubuntu CI run](https://github.com/react/react-native/actions/runs/47040398688)

## Integrated preview draft

The combined runtime includes the installable CLI and retained Fantom
worker, with the frozen native-fidelity suite as a regression check.

```sh
printf '%s\n' '{"id":"first"}' '{"id":"second"}' | \
  mirage session --fixture ./my-fixture --output ./preview-pngs
```

The command uses the installed Linux runtime and emits one JSON-lines
response per request. Packaged runtimes with encoder controls default to
Level 1 / None for sessions. Select `--encoding baseline` for the upstream
PNG settings. Runtimes without the encoder patch continue using their native
settings. Use `mirage render` for one-shot PNG, Fabric layout
metadata, and diagnostics.

[Consolidated offline fidelity report](artifacts/integrated-fidelity/report.html)
contains native, previous, current, and diff images for declared cases on both
platforms. The color overlay uses blue where native is darker and orange where
Mirage is darker. It annotates measured text bounds and baselines where present.
It covers the integrated default system-font renderer. The optional modeled
chrome and matched-font typography experiments have their own captures. Download and open it locally. Its two JSON documents preserve
unsupported rows and flag LPIPS inherited from matching decoded pixels.
