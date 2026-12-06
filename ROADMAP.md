# Roadmap

Milestones 0 and 1 are merged. The current baseline includes the CPU Fantom
runtime, retained sessions and worker pooling, the installable CLI, and the
canonical native comparison suite. [Integration review](https://github.com/dannyyy-jimenez/react-native-mirage/pull/12)

## M0 — Feasibility
- Audit Fantom source, screenshot support, dependencies and licenses; pin revision and toolchain.
- Build Debug and Release on standard GitHub-hosted Ubuntu runners. Record a clean source build, executable checksums, disk usage, and public validation results. Stage a versioned Release archive for review.
- Render synthetic primitives and at least one unmodified external production component (fixtures/adapters allowed).
- Establish upstream baseline, collect PNGs and timings, and document limitations.
- Keep private fixture metadata, source and results outside the public repository. Review cleanup of previously published history separately.
- Build fidelity comparison harness; report unmeasured metrics when native references are unavailable.

Exit includes a real external component PNG, measured rendering, a clean hosted source build, reviewed privacy remediation, and explicit fidelity limitations. [CI procedure](docs/CI.md)

## M1 — Speed and coverage
Keep Hermes and Metro alive across host requests. Measure dispatch, incremental bundling, invalidation, isolation, memory growth, and pooling. Compare Debug and Release at 1×, 2×, and 3× using at least 100 requests per scenario. Track host-to-PNG latency separately from in-runtime timings.

## M2 — Native rendering parity and production compatibility

1. Start with typography. Measure explicit font faces and fallback,
   platform-specific line metrics, shaping, wrapping, attributed text and
   editable fields. Use licensed fonts, frozen native references, and
   independent holdouts. Evaluate SkParagraph before expanding the native
   layout implementation.
2. Improve raster and native control behavior where the unchanged native
   fixtures expose a measurable gap. Preserve matched primitives and emit
   structured coverage diagnostics.
3. Exercise eligible unchanged production components and screens under
   their providers. Keep fixture source, images, and measurements private.
4. Publish cumulative performance, geometry, native fidelity, coverage and
   evidence from a pinned runtime. Preserve the M0 and M1 artifacts.

The initial gates are iOS mean SSIM ≥ 0.98, Android mean SSIM ≥ 0.97,
no supported case below 0.95, text bounds and baselines within 1 dp,
exact supported wrapping, all 30 public cases supported, deterministic pixels,
and full-resolution retained p50 ≤ 35 ms on the comparable fast fixture.
The M1 baseline remains 31.02 ms, 0.9427 iOS SSIM and 0.9169 Android SSIM
with 27 of 30 cases measured per platform.

## Future tooling

Defer MCP, dashboards and automated PR comments while native rendering and
production compatibility mature.

## Review
Each milestone requires reproducible artifacts and a draft PR with limitations, benchmark evidence and unresolved issues.

## Cumulative review

Use the latest `main` for new work. Explicitly stack on any required unmerged
PR. Archive experimental and cumulative measurements separately.
[Historical PR disposition](docs/INTEGRATION.md) · [Canonical M1 evidence](artifacts/canonical/fe0d91a/README.md)

## Parallel typography checkpoint

Run the roadmap implementation alongside native-source research, hybrid
dispatch, numerical experiments and independent architecture exploration.
Treat each as a hypothesis until frozen and reserved cases confirm it.
Benchmark individual switches and their cumulative interaction against
the same controls, then prepare one draft with the measured trade-offs.
[Protocol and experiment registry](docs/TYPOGRAPHY_RESEARCH.md)

## Production fidelity and compatibility

Measure unchanged private production components and screens alongside the
frozen public control. Prioritize render success, native dependencies, and
effects and typography common in those workflows. Preserve complex-script
regressions as tracked limitations. Review isolated experiments and their
interactions before recommending defaults.
[Production fidelity protocol](docs/PRODUCTION_BENCHMARK_PROTOCOL.md)
