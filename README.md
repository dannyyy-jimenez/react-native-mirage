# Mirage

**Native rendering. Without the device.**

Mirage is an experimental Linux-native React Native visual rendering project for agents, developers and CI. The goal is to execute real component code and produce deterministic PNG previews, layout metadata and diagnostics without macOS, a simulator or a browser.

## Priorities

1. Speed: measure cold and warm end-to-end latency and throughput.
2. Fidelity: compare against native reference captures.
3. iOS parity: close measured platform-specific gaps.

## Status

Pre-POC. Fantom is the candidate foundation; no working renderer or benchmark results are claimed yet. Reuse upstream Hermes, Fabric, Yoga and CPU Skia wherever feasible. Metro is allowed. C++ is the initial integration language; Rust or Go may be introduced when justified.

## First milestone

Render an external production React Native component into a PNG on Linux, with reproducible build instructions, measured performance and explicit fidelity limitations. Native reference captures are calibration inputs, not runtime dependencies.

See [roadmap](ROADMAP.md), [architecture](docs/ARCHITECTURE.md), [benchmark specification](docs/BENCHMARK_SPEC.md) and [agent instructions](AGENTS.md).

## License

MIT for original Mirage code; upstream and third-party terms remain applicable. Private benchmark code, assets and data must never be committed here.
