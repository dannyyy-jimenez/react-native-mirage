# Merged Milestone 1 baseline

Benchmarked commit `b594dcee7147fc1c8d4dd6c85f3877bcac2904ef`.
All 25 public benchmark scenarios passed with verified integrated Debug and
Release runtimes. The `fast-preview` full-resolution Release signature was
identical to the original canonical output.

At 3× the fast p50/p95/p99 were 36.77/42.52/44.93 ms for 105 timed requests.
The same-run baseline encoding measured 146.17/153.41/164.12 ms.
This runner used AMD EPYC 7763. The prior 31.02 ms p50 used AMD EPYC 9V74.
The merged source relevant to this comparison is unchanged; these numbers
do not isolate a software effect. The comparable fast-fixture goal stays
35 ms p50 with matched environment and fixture inputs.

[Offline report](report.html) · [Environment](environment.json) ·
[Hosted benchmark artifact](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47466138810/artifacts/15908869459)
