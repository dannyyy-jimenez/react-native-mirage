# Agent instructions

## Mission
Execute real React Native component code on Linux and produce deterministic PNG previews, layout trees and diagnostics. Priorities: speed, fidelity, iOS parity.

## Constraints
- No macOS, simulator, physical device, browser or GPU required for normal rendering. Native reference captures may be collected separately.
- Prefer upstream Fantom, Hermes, Fabric, Yoga and Skia. Verify capabilities at a pinned revision; do not assume internal APIs are stable.
- Metro is permitted. Start with C++; Rust, Go and TypeScript are acceptable when justified by measured benefits.
- Never generate imagined screenshots or fabricate benchmarks. Report unsupported and approximated behavior explicitly.
- Keep private application code, assets, screenshots, credentials and identifying benchmark metadata out of this public repository. Use authorized local external suites and synthetic public fixtures.
- Preserve upstream licenses; audit dependencies and font redistribution rights.
- Treat component execution as untrusted: isolate jobs, disable network by default, avoid secrets, and constrain CPU, memory and time.

## Workflow
Read README, ROADMAP and docs before implementation. Coordinate independent workstreams on separate branches. Pin dependencies and toolchains. Record decisions, commands, failures and reproducible evidence. Do not modify external production repositories without approval. Open draft PRs; do not merge without review.

## Quality gates
Every optimization needs before/after measurements. Every fidelity claim needs actual native references. Keep failed fixtures in coverage denominators. Separate cold and warm timings. Do not introduce production CLI, MCP or PR integrations until the rendering POC is demonstrated.
