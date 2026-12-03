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
