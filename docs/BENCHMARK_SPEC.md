# Benchmark specification

## Suites
Public synthetic primitives and authorized private external production suites. Pin commits and fixture inputs; target 15–20 representative components per external suite with approximately 20% holdout. Keep private source, assets, screenshots and identifying metadata outside this repository. Use equivalent fixtures across backends and report unsupported cases.

## Speed
Measure cold bundle, incremental bundle, runtime startup, reconciliation, Fabric commit, Yoga layout, mounting, rasterization, PNG encoding and end-to-end latency where instrumentation permits. Report p50/p95/p99, sample counts, warmups, hardware, OS, toolchain, build mode, cache state, peak RSS, CPU and concurrency. Avoid double-counting nested spans. Record failures and timeouts.

For retained workers measure at least 100 host-to-PNG requests per scenario at each target density and configuration. Use larger samples to characterize p99. Record host dispatch separately from in-runtime spans and track resource growth during sustained requests. Preserve the small-canvas baseline separately.

Initial aspirational targets: simple warm render p50 <=100 ms; complex warm render p95 <=500 ms; startup <=3 s excluding bundling; simple throughput >=10/s. Establish baseline first; these are not results.

## Fidelity
Compare actual native iOS and Android references using matching component state, viewport, density, fonts, locale, assets, theme and OS/RN versions. Record capture provenance. Normalize color space and dimensions explicitly; do not hide geometry differences through alignment or resizing.

Report SSIM, LPIPS (pinned model), pixel differences, bounding box and baseline deviations, line breaks, solid fills, image cropping and repeat pixel hashes. Use side-by-side images and heatmaps. Report coverage and failure rates separately; missing native references mean unmeasured fidelity. Never fabricate reference captures.

Initial supported-primitive targets: SSIM >=0.98, geometry and baseline deviation <=1 dp, exact line breaks and solid fills, identical decoded pixel hashes across repeated renders in a pinned environment. Track perceptual metrics without inventing thresholds. Report per-fixture and aggregate results; avoid cherry-picking.

## Comparators
Unmodified Fantom, Mirage, React Native Web/Playwright and rn-quick-render where feasible; native iOS/Android are ground truth. Compare equivalent scope and document differences.

## Results
Machine-readable JSON plus human-readable report: revision, environment, fixture ID, backend, input configuration, status, timings, memory, fidelity metrics, warnings and artifact references. Public reports contain only approved non-sensitive material. See [current baseline](../BENCHMARKS.md) and [fidelity results](../FIDELITY.md).

## Native parity experiments

Freeze the native PNG bytes, fixture definitions, profile, crop rectangles,
and manifest used for the M1 baseline. Use equivalent inputs to score previous
and updated Mirage. When an experiment requires different input fonts or a
different native React Native version, capture a separate controlled dataset
and report results alongside the unchanged baseline.

Run the paired comparator separately for iOS and Android:

```sh
python3 benchmarks/fidelity/parity_delta.py previous/captures.json \
  updated/captures.json results/ios --platform ios
```

The tool checks unchanged native PNGs and region definitions, preserves
unsupported and failed statuses, and produces a five-panel image for each
measured region with native, previous, updated, and both native-reference
heatmaps. Add `--lpips` in the pinned LPIPS environment to include perceptual
deltas. Include repeat captures in both manifests to report pixel determinism.

The frozen public regression cohort comprises column flex, rounded borders,
letter spacing, right alignment, image contain, and loading state. Keep
these cases out of iterative tuning and report them separately. This cohort
comes from the published suite and has known baseline results. A blind
holdout requires separate fixtures whose renders are withheld until evaluation.
