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

## Hosted reproduction

Dispatch the source build for the candidate ref, then pass the successful
run ID to the research matrix. The compare job checks the artifact hash
list, native patch hashes and required experiment flags before opening
the loopback namespace.

```sh
gh workflow run build-runtime.yml --ref research/typography-integration \
  -f configuration=Release -f native_text_experiment=skparagraph \
  -f native_png_experiment=true

gh workflow run fidelity-metrics.yml --ref research/typography-integration \
  -f skparagraph_runtime_run_id=BUILD_RUN_ID -f skparagraph_lpips=true \
  -f typography_research=true
```

The visual archive contains `report.html`, native and Mirage PNGs,
difference views, raw timings, and a selector for the experiment
registry. The compact archive contains the machine-readable summaries.
Keep stage outcomes separate from the recommendation to promote a policy.
A successful run can document an unsuccessful experiment.

| Mode | Role |
| --- | --- |
| A, C0 | Integrated default Fantom and integrated opt-in SkParagraph controls |
| B | Existing experimental font policies |
| Android padding, font leading, iOS width | Isolated metric policies |
| Script-selective and registered-font routes | Isolated dispatch policies |
| Combined | Registered-font route with Android padding and registered-face leading |

## Hosted checkpoint results

The corrected Linux Release runtime came from `fcd62f0` and the matrix
ran `825675b` on one four-core Xeon Platinum 8370C runner. All nine modes
used the same checksummed binary and fast PNG path. All 3,780 timed
requests passed across 36 cells, with 105 requests per cell. All 56
capture groups repeated byte-for-byte. The default verification,
Linux regression suite, and clean consumer install passed.
[Source build](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47576366939)
· [Linux validation](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47579160451)
· [Consumer install](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47579157529)

| Mode | 3× device p50 | Frozen iOS SSIM | Frozen Android SSIM | Multilingual iOS SSIM | Multilingual Android SSIM |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · Default Fantom | 33.54 ms | 0.9427 | 0.9169 | 0.8545 | 0.8494 |
| B · Existing font policies | 34.62 ms | 0.9375 | 0.9088 | 0.9040 | 0.8998 |
| C0 · Existing SkParagraph | 33.14 ms | 0.9316 | 0.9121 | 0.9608 | 0.8817 |
| Android outer padding | 32.92 ms | 0.9316 | 0.9104 | 0.9608 | 0.9359 |
| Registered-face leading | 33.61 ms | 0.9316 | 0.9121 | 0.9720 | 0.8884 |
| iOS width | 33.93 ms | 0.9387 | 0.9121 | 0.9608 | 0.8817 |
| Script-selective dispatch | 33.23 ms | 0.9427 | 0.9169 | 0.9324 | 0.8757 |
| Script and registered-font dispatch | 33.69 ms | 0.9427 | 0.9169 | 0.9608 | 0.8817 |
| Combined candidate | 33.67 ms | 0.9427 | 0.9169 | 0.9720 | 0.9426 |

The comparable device candidate measured 39.19 ms p95 and 40.62 ms p99,
versus 37.40 and 40.03 ms for A. It stayed under the 35 ms median target.
The multilingual candidate sheets measured 45.51 ms p50 on the iOS
profile and 45.55 ms on Android. Their combined paragraph-layout span
was 0.23 ms p50 on each profile. On a separate AMD EPYC 9V74 repeat,
the stock and candidate device medians both rounded to 29.96 ms.
Timing comparisons use the controls from the same machine.

All 27 scored frozen crops per platform are pixel-identical to A,
including the frozen reserved crops. Full-sheet pixel changes were
confined to the historical unsupported RTL crop. Frozen coverage
remains 27 measured and 3 unsupported per platform. Multilingual
mean LPIPS improved from 0.02965 to 0.01718 on iOS and from 0.18274
to 0.05102 on Android versus C0. Exact multilingual line arrays stayed
10 of 10 on iOS and 9 of 10 on Android. Both Android multilingual
holdout crops improved from 0.8780 and 0.8627 to 0.9660 and 0.9427 SSIM.

The Japanese maximum baseline error fell from 5.40 to 0.30 dp on iOS
and from 5.70 to 0.60 dp on Android without changing the line breaks.
Android Japanese bottom ink still differs by 1.33 dp. Android Hebrew
still wraps to two lines against a one-line native reference, and its
bottom ink error increased from 17.33 to 23.67 dp. The advance-width
hypothesis remains separate from this compiled candidate.

Android padding alone regressed frozen Android fidelity against C0.
Script-only routing recovered frozen parity and gave up some same-font
gains. Registered-font routing retained both its frozen and same-font
results, making it complementary to the metric policies. The isolated
iOS width experiment improved frozen iOS against C0 and still trailed A.
Its new intrinsic-width fixture has no matched native reference.

Keep the combined candidate opt-in. It cleared the median latency and
determinism checks while retaining the frozen scored pixels. The
remaining fidelity and coverage gaps preclude a default switch.

Download and extract the visual archive, then open `report.html`.
It includes the experiment registry, suite summaries, raw reference
and capture PNGs, heatmaps, and raw latency measurements.
[Interactive report and raw artifacts](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47579154975/artifacts/15959725004)
· [Compact hosted data](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47579154975/artifacts/15959570270)
· [Checked-in canonical summary](../artifacts/typography/research-integrated-smoke/canonical-summary.json)
· [Local timing repeat](../artifacts/typography/research-integrated-smoke/local-timing-summary.json)
