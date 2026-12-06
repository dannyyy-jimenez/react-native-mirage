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
