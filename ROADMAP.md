# Roadmap

The Linux render proof and the public iOS viewport comparison are available in the Milestone 0 draft. Clean Debug and Release source builds passed on standard hosted Ubuntu. The public draft omits private fixture metadata and is ready for review after hosted validation.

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

## M2 — Fidelity and iOS parity
Expand the full-resolution iOS and Android reference suite to at least 30 public synthetic fixtures. Compare app content independently of system chrome. Prioritize typography, text baselines, pixel rounding, layout, images, SVG, borders, clipping and shadows. Record runtime-version and Fantom host-module differences.

## M3 — Developer and agent tooling
After Milestone 0, start a minimal CLI around precompiled runtimes, external fixtures, device profiles, assets, providers, PNGs, layout metadata and machine-readable diagnostics. MCP, dashboards and automated PR comments can follow once the CLI and runtime are reliable.

## Review
Each milestone requires reproducible artifacts and a draft PR with limitations, benchmark evidence and unresolved issues.

## Cumulative review

M0 is merged. The cumulative integration draft includes runtime, CLI, fidelity,
fast encoding, optional chrome and guarded text work. Native raster controls
are evidence for future changes. Further optimization PRs should use this
baseline or explicitly stack on an unmerged dependency. After review and
merge, the new main commit becomes the target. [PR disposition and benchmark policy](docs/INTEGRATION.md)
