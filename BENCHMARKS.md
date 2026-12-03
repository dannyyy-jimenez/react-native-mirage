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

## Device profile density

The public `device` fixture used the iPhone 16 Pro portrait profile with a
402 × 874 logical viewport and density overrides of 1x, 2x, and 3x. These
are Linux CPU-rendering measurements using the upstream CI Debug tester
and the Mirage fixture platform transform. The run used Debian 13,
Node 24.22.3, and the AMD EPYC runner described above. CPU affinity was
0–3 and Metro used a loopback-only network namespace.

| Density | PNG pixels | Fresh processes passed / attempted | p50 ms | p95 ms | p99 ms | p95 peak RSS KiB | p95 CPU (% of one core) | Successful process renders/s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1x | 402 × 874 | 5 / 5 | 5,542 | 7,158 | 7,158 | 420,868 | 108.0 | 0.165 |
| 2x | 804 × 1,748 | 5 / 5 | 7,133 | 7,594 | 7,594 | 431,256 | 108.9 | 0.142 |
| 3x | 1,206 × 2,622 | 5 / 5 | 5,375 | 6,738 | 6,738 | 432,736 | 105.8 | 0.176 |

Each fresh sample starts Metro and Fantom with existing disk caches.
At five samples, p95 and p99 both select the sample maximum. These
process-level timings include startup and bundling and vary across runs.

| Density | Retained processes passed / attempted | Timed requests | p50 ms | p95 ms | p99 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1x | 3 / 3 | 90 | 22.55 | 30.18 | 40.31 |
| 2x | 3 / 3 | 90 | 59.20 | 75.31 | 102.71 |
| 3x | 3 / 3 | 90 | 116.70 | 138.22 | 188.40 |

Each retained runtime completed one warmup and 30 timed requests. Each
request creates and mounts a surface, rasterizes it, encodes and writes
the PNG, then destroys the surface. The retained p50 at 3x was 5.18 times
the 1x p50. These timings exclude Metro, runtime startup, and host request
dispatch. Individual rasterization and PNG encoding times were unmeasured
for this fixture.

All eight final PNGs per density matched byte for byte across fresh and
retained processes. Encoded sizes were 31,373 bytes at 1x, 64,310 bytes at
2x, and 97,373 bytes at 3x. The 3x hash also matched the checked-in capture. The density timing run used the initial iOS 18.0 version label. Updating that label to the measured simulator iOS 27.0 left the fixture PNG byte-identical.
[Raw samples](artifacts/device-density.json) · [3x capture](artifacts/iphone-16-pro.png)

```sh
node benchmarks/run.mjs benchmarks/device-density.json /tmp/mirage-device-density.json
```

## Run

Build Fantom and the public fixtures using the repository setup instructions. From the repository root, run this command with Node.js 22 or later and a Linux C++17 compiler.

```sh
node benchmarks/run.mjs benchmarks/render-process.json /tmp/mirage-process-results.json
```

The checked-in config invokes the renderer for the simple and primitives fixtures. It runs ten attempts per scenario as an initial smoke baseline. Increase the sample count to at least 100 per scenario for tail analysis and record the build flags, upstream revision, machine or container limits, and cache state. Every invocation receives a fresh temporary path. Only the JSON report and PNG file hashes are retained by the runner. Run private fixtures from their authorized external workspace and keep their configuration, reports, and outputs there.

Each scenario declares its command as an `argv` array and sets `expectedOutput` to `png` or `none`. The runner substitutes `{output}` with the temporary PNG path and `{index}` with the sample index. It also accepts `cwd`, `timeoutMs`, `concurrency`, `warmupInvocations`, and `requiredPhases`. Warmups run before timed attempts and are retained separately. A failure exits nonzero after report creation. A PNG pass checks the file signature and IHDR header. Set `expectedPngSize` to `[width, height]` to require those pixel dimensions. The fidelity harness separately decodes pixels and tests image equality.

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

The Milestone 0 public fixtures emit a synchronous React-to-mount span, a screenshot
capture span, and a combined PNG encode/write span. The React-to-mount span
includes reconciliation, Yoga and the Fabric transaction. Independent native
timings for those stages, incremental Metro bundling, and pure encoding still
require instrumentation. The persistent experiment below measures host requests
and startup through the native configure acknowledgement.

## Persistent host requests

An external Node client sent newline JSON requests to the persistent session.
The clock starts before the client writes a request and ends on its response,
after the PNG is atomically published. The previous retained-runtime results
time an in-runtime loop. The host timings below include transport and file
publication. Each cell used three independent sessions, one first capture
per session, and 35 timed warm requests per session. All 18 sessions passed.
[Protocol and timing boundaries](docs/PERSISTENT_RENDERING.md)

| Build | Density | Warm requests | Host p50 ms | Host p95 ms | Host p99 ms | Native startup p50 ms | Full ready p50 ms | Peak RSS p95 KiB | CPU p95 (% of one core) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Debug | 1x | 105 | 25.99 | 30.51 | 34.32 | 113.32 | 5,577 | 438,132 | 115.1 |
| Debug | 2x | 105 | 62.15 | 75.05 | 85.28 | 126.95 | 5,299 | 410,104 | 110.1 |
| Debug | 3x | 105 | 143.64 | 233.31 | 293.11 | 114.94 | 6,002 | 422,028 | 102.2 |
| Release | 1x | 105 | 20.05 | 36.23 | 40.84 | 180.26 | 6,456 | 438,056 | 109.7 |
| Release | 2x | 105 | 59.39 | 88.41 | 111.56 | 122.12 | 5,547 | 405,016 | 112.0 |
| Release | 3x | 105 | 121.97 | 166.77 | 214.84 | 159.35 | 5,454 | 428,760 | 112.2 |

The measurements use the clean Ubuntu 22.04 Debug and Release builds
compiled with Clang 14.0.0. They ran on the Debian 13 Cloud worker, AMD
EPYC 9V74, Linux 6.18.64, Node 24.22.3, with affinity 0–3, a four-CPU
quota, 16 GiB memory limit, and loopback-only networking. Metro disk and
OS page caches persist between sessions. Full readiness starts at host
process launch and includes both Metro bundles. Native startup covers the
tester spawn, evaluation of the warmup bundle, and configure acknowledgement.
Peak RSS and CPU describe the complete session, including startup and all
requests. Per-phase values and first-capture samples are in the raw report.
All final captures matched the earlier device density PNG hashes.
[Build provenance](docs/CI.md#build-evidence) · [Raw samples](artifacts/persistent-device.json)

With the pinned JavaScript checkout and native runtime archives prepared,
set `MIRAGE_FANTOM_DEBUG_DIR` and `MIRAGE_FANTOM_RELEASE_DIR` to the
unpacked artifact directories. Run within a network-isolated worker and
provide the ICU 70 runtime libraries on the loader path if needed.

```sh
node benchmarks/run.mjs benchmarks/persistent-device.json /tmp/mirage-persistent-device.json
```

### Two independent workers

A matched 3x Release test scheduled two sessions sequentially, then scheduled
two sessions in parallel on the same four-CPU worker. Each session used a
separate Metro server, tester, and output directory. The batch rate counts
all 72 PNGs, including both first captures, divided by the batch wall time.
Batch time includes worker startup, fixture loading, all captures, and exit.

| Concurrent workers | Sessions passed / attempted | Warm requests | Host p50 ms | Host p95 ms | Host p99 ms | Batch seconds | Captures/s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2 / 2 | 70 | 117.49 | 151.15 | 169.65 | 19.81 | 3.63 |
| 2 | 2 / 2 | 70 | 141.47 | 184.45 | 212.84 | 12.14 | 5.93 |

The two-worker batch finished faster and individual requests took longer.
These are smoke tests with two sessions per cell. An idle pool, queueing
under sustained arrivals, and aggregate concurrent memory remain unmeasured.
All final PNG hashes matched the serial matrix. [Raw samples](artifacts/persistent-concurrency.json)

```sh
node benchmarks/run.mjs benchmarks/persistent-concurrency.json /tmp/mirage-persistent-concurrency.json
```
