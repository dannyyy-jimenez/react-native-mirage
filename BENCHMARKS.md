# Performance benchmarks

The initial render baseline is unmeasured. The runner was exercised with real Linux processes to verify telemetry parsing, CPU and RSS accounting, concurrent dispatch, timeout handling, and missing PNG reporting. The render sample count is zero. [Initial status](benchmarks/initial-status.json)

## Run

Build Fantom and the public fixtures using the repository setup instructions. From the repository root, run this command with Node.js 22 or later and a Linux C++17 compiler.

```sh
node benchmarks/run.mjs benchmarks/render-process.json /tmp/mirage-process-results.json
```

The checked-in config invokes the renderer for the simple and primitives fixtures. It runs ten attempts per scenario as an initial smoke baseline. Increase the sample count to at least 100 per scenario for tail analysis and record the build flags, upstream revision, machine or container limits, and cache state. Every invocation receives a fresh temporary path. Only the JSON report and PNG file hashes are retained by the runner. Run private fixtures from their authorized external workspace and keep their configuration, reports, and outputs there.

Each scenario declares its command as an `argv` array and sets `expectedOutput` to `png` or `none`. The runner substitutes `{output}` with the temporary PNG path and `{index}` with the sample index. It also accepts `cwd`, `timeoutMs`, `concurrency`, `warmupInvocations`, and `requiredPhases`. Warmups run before timed attempts and are retained separately. A failure exits nonzero after report creation. A PNG pass checks the file signature and IHDR header. The fidelity harness separately decodes pixels and tests image equality.

## Measured quantities

| Quantity | Measurement boundary |
| --- | --- |
| Invocation wall latency | Monotonic time from spawning the Linux process supervisor through command exit. It includes startup, subprocess launches, command I/O, and any bundling performed by the command. |
| Peak RSS | Linux `wait4` accounting in KiB for the timed process tree as reported by the kernel. It describes the largest individual process RSS, and aggregate concurrent memory requires separate cgroup accounting. |
| CPU time and utilization | Linux `wait4` user and system CPU time for the command and descendants accounted by the kernel. Utilization divides CPU time by wall time using one logical core as 100%. External daemons require separate measurement. |
| Concurrent throughput | Successful command invocations divided by the batch wall interval, including dispatch and output validation. It equals render throughput when each successful invocation produces one render. |
| Phase timing | Optional backend telemetry emitted on stdout. The report shows zero observations and null percentiles for uninstrumented phases. |

Nearest-rank p50, p95 and p99 use successful observations. The report retains attempted counts, warmup records, failures with diagnostics, and hardware and tool versions. In concurrent scenarios throughput uses the full batch interval, including failed attempts. Keep unsuccessful counts alongside every percentile when publishing results.

## Cold and warm measurements

The checked-in config starts a fresh renderer invocation per sample. Its mixed cache label means that Metro and filesystem caches can persist across process launches. For cold Metro results, use an isolated empty Metro cache and restart the bundler for each measured bundle, with the cache preparation outside the timed span. For incremental Metro results, keep a Metro instance running, warm its cache once, and apply the same recorded source change sequence.

The warm render target requires a retained Fantom runtime and an instrumented interval from render request through PNG completion. A command adapter can own a persistent session across repeated render requests within one invocation and emit one `warm_end_to_end` observation per request. Record warmups and steady-state sample count in the adapter and keep process-envelope latency distinct from per-request latency. Compare identical workloads at concurrency 1 and at higher concurrency after verifying independent output paths and safe cache sharing.

Use a monotonic backend clock to emit telemetry lines with this format.

```text
MIRAGE_BENCHMARK {"phase":"rasterization","durationMs":3.4}
```

The supported protocol names are `metro_cold_bundling`, `metro_incremental_bundling`, `runtime_initialization`, `react_reconciliation`, `fabric_commit`, `yoga_layout`, `mounting_transaction`, `rasterization`, `png_encoding`, and `warm_end_to_end`. The runner accepts additional names. Native hooks for the phase metrics require integration work. Phase spans can nest or overlap, so read them individually and use the measured wall interval for the total.

## Targets

| Target | Initial measurement |
| --- | --- |
| Simple warm render p50 ≤ 100 ms | Unmeasured |
| Complex warm render p95 ≤ 500 ms | Unmeasured |
| Runtime startup ≤ 3 s, excluding bundling | Unmeasured |
| Simple throughput ≥ 10 renders/s | Unmeasured |

After verifying a renderer and obtaining the first baseline, instrument the Fantom startup and capture boundaries. Use compositor and encoder timings to size the work, then add retained-runtime and incremental Metro measurement.
