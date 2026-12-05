# Parallel typography research

All five lanes begin from integrated Mirage
`2abfd47d107d6001f9b38b870d66719de60cab6b`. The roadmap defines the
primary hypothesis. Independent lanes can propose or test different
hypotheses. Use isolated worktrees, commit each runnable experiment,
and preserve failed experiments and raw public evidence. Submit one
cumulative draft after integration. Keep private evidence outside Git.

## Common comparison protocol

- Use two controls from integrated main. A is default Fantom with fast PNG.
  C0 is the existing opt-in SkParagraph with its default metrics. Preserve
  B (legacy platform policy and the existing Lato weight control) as a
  historical comparator. Give each new behavior an explicit flag so C0
  can be run in the same candidate binary when feasible.
- Pin the Fantom revision, build configuration, binary SHA-256, flags,
  profiles, font checksums, fixture inputs, and original native PNGs.
  Keep the frozen 30-case suites, matched-font specimens, Lato controls,
  ten multilingual specimens, and reserved cases. Do not tune to the
  reserved cases or change their reference bytes or crops.
- Use fixed crop SSIM and pinned CPU LPIPS with the existing matrix,
  alongside exact line arrays, ink edges, matched-line baseline errors,
  unsupported counts and decoded repeat hashes. Keep failed, unsupported
  and unmeasured entries visible. Keep additional fixtures separate
  from the frozen and reserved comparisons.
- Compare retained host-to-PNG latency on one idle runner with a single
  checksummed Release artifact when flags permit. Serialize timing
  workloads. Use three fresh sessions per cell, each with one warmup and
  35 measured requests, preserving affinity, density, encoder and cache
  policy. Record p50/p95/p99, failures and RSS. Report cold or scanned
  startup separately. Label measurements from any other environment
  exploratory and do not infer speedups between different machines.
- Acceptance keeps the comparable 3× host-to-PNG p50 at or below 35 ms
  and retains existing CPU-only Linux, Fabric compatibility and
  determinism gates. Compare fidelity to A, C0, and native, recording
  regressions even when an experiment improves a targeted specimen.
  Evidence from text metrics or a replayed selection can guide
  implementation. It does not establish rendered fidelity or speed.
- Reserve the final held-out and complete suite runs for the cumulative
  candidate. Use full native references unchanged and keep private
  production captures, inventory and scores in authorized storage.

## Experiment registry

The [machine-readable registry](../benchmarks/typography/research_registry.json)
records the five lanes, evidence, and unsuccessful approaches. The hosted
research report embeds the registry and its public artifacts next to the
actual renderer comparison. The numerical advance prototype remains on its
own branch. The combined candidate tests registered-font dispatch with
Android outer padding and the registered-face line metric policy. It
leaves the isolated iOS width policy off.
