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
Read README, ROADMAP and docs before implementation. Follow the integrated baseline and stacking policy below. Pin dependencies and toolchains. Record decisions, commands, failures and reproducible evidence. Do not modify external production repositories without approval. Open draft PRs for review before merging.

## Quality gates
Every optimization needs before/after measurements. Every fidelity claim needs actual native references. Keep failed fixtures in coverage denominators. Separate cold and warm timings. The installable CLI is part of the integrated runtime. Keep MCP and automated PR integration out of scope unless requested.

## Integrated baseline

Branch from the current cumulative baseline. During review this is
`integration/m1-preview` ([draft #12](https://github.com/dannyyy-jimenez/react-native-mirage/pull/12)).
After it lands, branch from the latest `main`. When a change needs an unmerged
PR, name that dependency and stack on its head or use the integration branch.
Parallel experiments belong on disposable branches until their changes and
evidence are ready for cumulative review. Keep one integration PR open for
this batch.

Every subsequent renderer PR compares against the frozen Milestone 0 baseline,
the latest integrated benchmark, and the native reference for its target
profile. Report isolated and cumulative results separately. Record the exact
Mirage and Fantom revisions, runtime artifact identity, build type, flags,
fixture and reference hashes, and environment. Leave missing comparisons
unmeasured. Use a versioned artifact directory or CI run for each benchmark
and preserve existing evidence.

Keep validated speed, fidelity, geometry, wrapping, feature coverage and
determinism. Surface regressions per fixture and obtain review for trade-offs.
An encoder-only change must produce identical decoded pixels. Keep optional
chrome in its own device mode and regressing typography policies opt-in.
Never attach private fixture identifiers or results to public CI or PRs.

Prioritize native typography parity after integration. Preserve the retained
Release fast-preview result on the comparable 3× fixture (about 31 ms p50
in the canonical run). Measure changes side by side on the same runner and
configuration and document any proposed regression before review.
