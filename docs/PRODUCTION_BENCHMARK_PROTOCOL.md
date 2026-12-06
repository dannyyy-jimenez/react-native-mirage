# Production fidelity control

Use Mirage d15e32c7dad9ca550672e42c359e6188b53e9151, its pinned Fantom,
Release, fast PNG level 1/no filter, and existing device profiles.
The default renderer is the control. Treat qualified paragraph routing,
platform metrics and exact weights as separate opt-in configurations.
Preserve all native references, fixtures, crops and holdouts.

Freeze a manifest per suite before comparing. Record fixture state, app
revision, profile, asset and font hashes, runtime digest and flags. Score
native captures at matching resolution and state. Report full-screen
and component SSIM, CPU LPIPS, geometry and regional differences where
matched references exist. Retain failures and unsupported cases in the
suite denominator. For timing, serialize paired variants on the same
idle machine, record cold startup and warm request distributions, sample
counts, peak RSS, throughput and decoded repeat hashes. Keep exploratory
microbenchmarks separate. Use the comparable 3× retained fixture for the
35 ms median target.

Keep all production material, identifiers and run data in private local
storage. Only independently authored synthetic cases may enter public
CI. Never upload private app material to an external reference service.

## Offline evidence

Run `python3 benchmarks/production/report.py manifest.json output-dir`
and open the generated `report.html`. The manifest declares `visibility`
as `public` or `private`, a `title`, a `provenance` string, and `cases`.
Each case has a `label` and an ordered list of `variants`. Each variant
has a `label` and `status`, with optional `metrics`, `reason`, and
relative `png`, `heatmap`, `layout`, and `raw` files. Use explicit
entries for failed renders and unmeasured native references. Keep private
manifests and complete report directories outside public worktrees.

## Compiled checkpoint

The Linux Release candidate built from `e72ff56` passed clean consumer
installation. Its tester SHA-256 is
`fb36df8daa6e49f263a768d97f96952b81e10e0cb98c7bbe9d5eb634065f5b28`.
On the same local AMD EPYC 9V74 host, three fresh sessions per arm
completed 105 measured 3× retained requests per configuration. Runtime
startup used warm disk caches.

| Configuration | p50 | p95 | p99 |
| --- | ---: | ---: | ---: |
| Default control | 30.00 ms | 62.61 ms | 66.49 ms |
| Qualified paragraph routing | 29.44 ms | 48.35 ms | 58.58 ms |
| Qualified routing and contained-image coverage | 29.39 ms | 61.53 ms | 63.16 ms |

Peak RSS, startup, throughput and batch timing are preserved alongside these
percentiles. The combined arm met the local 35 ms median target. Its
slower tail versus qualified routing merits a longer repeat before any
default change.
[Local measurements](../artifacts/production-research/local-timing.json)

The compiled, matched iOS raster replay improved four targeted crops.
All 19 untargeted holdouts kept identical decoded pixels. Safe-area
provider regressions are covered on 1× and 3× profiles. A generic SVG
leaf still misses its expected drawing despite successful PNG output.
[Raster pairs and raw measurements](../artifacts/effects/paired-release)
[Experiment registry](../benchmarks/production/registry.json)

Prioritize deterministic generic SVG drawing and Intl support for
production compatibility. Continue static TextInput geometry work with
matched native controls. Keep paragraph routing, grouped clipping and
contained-image coverage opt-in while wider regressions and Android
effects remain under evaluation. Obtain matching private native
captures within an approved private environment before quantifying
production visual fidelity.

## Canonical hosted run

GitHub Actions run 47606240839 measured Mirage `2170c40` with the
checksummed Linux Release tester above. It completed 2,940 retained
requests across the public matrix and raster arms with zero failed
sessions. All 30 matrix capture pairs and all eight raster capture
pairs reproduced their encoded PNGs. The 19 untargeted raster
holdouts matched decoded pixels.

| Retained 3× device, 105 requests per arm | p50 | p95 | p99 |
| --- | ---: | ---: | ---: |
| Same-run default | 28.90 ms | 39.92 ms | 42.98 ms |
| Qualified paragraph routing | 24.62 ms | 30.87 ms | 36.23 ms |
| Combined experimental candidate | 25.15 ms | 31.44 ms | 36.09 ms |

The first hosted run reported 35.58 ms for the candidate and 36.03 ms
for its default on different hardware. The local run above measured
29.39 ms. The 35 ms median target passed on two measured hosts and
missed on the first hosted run. These results are separate runs.

Frozen content SSIM remained 0.9427 on iOS and 0.9169 on Android, with
27/30 measured and three explicit unsupported cases per platform.
Mean content LPIPS remained 0.0691 and 0.1320, respectively. The
registered-font paragraph configuration scored 0.9720 iOS and 0.9426
Android on the separate multilingual crops. It matched 10/10 and 9/10
line breaks, respectively. Maximum measured baseline deviation was
0.84 dp iOS and 2.76 dp Android. The image coverage flag preserved
these measurements. The broad fidelity targets remain unmet.

The first hosted run's standalone raster setup stopped before drawing
because the checked-out REPL lacked the external tester path patch.
CI now applies that existing patch for independently launched render
repeats. No runtime rebuild or benchmark threshold change was needed.
[First run measurements](../artifacts/production-research/hosted-checkpoint.json)
[Canonical metrics](../artifacts/production-research/canonical-summary.json)
[Canonical interactive archive](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47606240839/artifacts/15969908280)
