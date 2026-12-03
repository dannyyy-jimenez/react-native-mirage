# Roadmap

All milestones are proposed, not completed.

## M0 — Feasibility
- Audit Fantom source, screenshot support, dependencies and licenses; pin revision and toolchain.
- Build on Ubuntu with CPU rendering; provide reproducible scripts and Dockerfile.
- Render synthetic primitives and at least one unmodified external production component (fixtures/adapters allowed).
- Establish upstream baseline, collect PNGs and timings, and document limitations.
- Inventory authorized external benchmark suites; keep their content private.
- Build fidelity comparison harness; report unmeasured metrics when native references are unavailable.

Exit: real external component PNG on Linux, measured end-to-end latency, reproducible instructions and explicit fidelity limitations.

## M1 — Speed and coverage
Persistent runtime, incremental bundling, assets, custom fonts, provider fixtures, instrumentation and concurrency. Benchmark before optimizing.

## M2 — Fidelity and iOS parity
Calibrate against pinned iOS/Android reference captures. Prioritize text measurement, pixel rounding, layout, image cropping, borders, clipping and shadows. Add platform adapters based on measured gaps.

## M3 — Developer and agent tooling
Stable CLI, machine-readable diagnostics, visual diffs, CI/PR previews and MCP. Label previews as headless approximations rather than device screenshots.

## Review
Each milestone requires reproducible artifacts and a draft PR with limitations, benchmark evidence and unresolved issues.
