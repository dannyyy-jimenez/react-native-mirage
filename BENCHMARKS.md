# Performance benchmarks

The initial baseline uses upstream Fantom's Ubuntu CI Debug build at
`d1204acd5c8fce70bcb53c76dbf304a78fd22887` (Clang 14.0.0), with no native
Mirage patches. Measurements ran on Debian 13 x86-64, Linux 6.18.64, Node
24.22.3, and an AMD EPYC 9V74 Cloud worker limited to four logical CPUs
and 16 GiB of cgroup memory. Fantom and Metro ran in a network namespace
with loopback only. The benchmark runner uses nearest-rank percentiles.

| Scenario | Passed / attempted | p50 ms | p95 ms | p99 ms | p95 peak RSS KiB | p95 CPU (% of one core) | Successful process renders/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple, new Metro and runtime | 10 / 10 | 5,116 | 5,928 | 5,928 | 453,712 | 113.5 | 0.192 |
| Primitives, new Metro and runtime | 10 / 10 | 5,757 | 6,386 | 6,386 | 445,468 | 112.6 | 0.174 |
| Simple, two concurrent workers | 6 / 6 | 5,645 | 6,742 | 6,742 | 456,124 | 110.2 | 0.335 |

Fresh processes share Metro's disk caches and the OS page cache. Ten samples
are an initial smoke baseline. The p95 and p99 coincide at this sample size.
RSS values are per invocation, not aggregate memory of concurrent workers.
[Fresh-process samples](artifacts/render-process.json) · [Concurrent samples](artifacts/render-concurrent.json)

The cold Metro-only probe used a new process, two Metro workers, empty
transform and file-map caches, and the existing OS page cache. All five
bundles succeeded. The bundle span measured **8,910 ms p50**, **9,527 ms p95**
and **9,527 ms p99**. The p95 peak RSS was 622,872 KiB and p95 CPU utilization
was 232.3% of one core. [Cold Metro samples](artifacts/metro-cold.json)

| Retained-runtime request | Measured requests | p50 ms | p95 ms | p99 ms |
| --- | ---: | ---: | ---: | ---: |
| Simple | 90 | 5.25 | 6.93 | 14.38 |
| Primitives | 90 | 11.87 | 16.08 | 19.01 |

Each of three processes per fixture completed one warmup and 30 timed
requests. The retained-runtime interval covers root construction, rendering,
mounting, CPU capture, PNG write, and root teardown. It excludes startup and
the host-side request boundary. The primitives fixture also checks a second
in-memory screenshot and registers its custom font per request. The JSON's
phase distributions include the first render for phases emitted by the
fixture. The `warm_end_to_end` distribution excludes that warmup.
[Retained-runtime samples](artifacts/render-warm.json)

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
| Simple warm render p50 ≤ 100 ms | 5.25 ms for the in-runtime interval |
| Complex warm render p95 ≤ 500 ms | Unmeasured for a complex production fixture. The public primitives sample measured 16.08 ms. |
| Runtime startup ≤ 3 s, excluding bundling | Unmeasured. Fresh invocations include Metro and startup. |
| Simple throughput ≥ 10 renders/s | Fresh-process concurrency of two measured 0.335 renders/s. Retained-worker throughput including host dispatch remains unmeasured. |

The public fixtures emit a synchronous React-to-mount span, a screenshot
capture span, and a combined PNG encode/write span. The React-to-mount span
includes reconciliation, Yoga and the Fabric transaction. Independent native
timings for those stages, incremental Metro bundling, and pure encode and
runtime startup still require instrumentation. Prioritize a retained worker
request path and native startup instrumentation before optimizing rasterization.
