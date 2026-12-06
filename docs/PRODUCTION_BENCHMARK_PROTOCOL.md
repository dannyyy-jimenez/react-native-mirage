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
