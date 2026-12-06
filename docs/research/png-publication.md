# Retained PNG publication experiment

The retained renderer originally reads the native PNG into a Node buffer, writes
a second temporary file, then publishes that file with a no-clobber hard link.
This experiment tests whether moving less data in the host improves end-to-end
latency. The byte stream and native PNG settings stay unchanged.

- A uses the existing buffered path.
- B reads a 24-byte validated PNG header and links the native capture directly
  when the output shares its filesystem. Across filesystems it stages a
  kernel copy and publishes it with the same no-clobber link.
- C tells the native tester to write in a private staging directory under the
  output directory. A no-clobber link publishes that same file across ordinary
  mounts without copying its payload.

The recorded public fixture used the verified pinned Release binary in all
three modes. Nine single-worker sessions ran serially in interleaved order,
with one warmup followed by 35 measured 1206 × 2622 renders in each session.
Hermes and Metro were retained. The CPU was an AMD EPYC 9V74. Fast encoding
selected level 1 and no filter. The Fantom job and caller output were on
different devices, overlay and tmpfs respectively. Consequently the measured
B mode used the cross-device copy path. Same-filesystem B correctness was
tested independently. The measured startup reused the already populated disk
caches and is distinct from cold dependency setup.

| Variant | Warm host-to-PNG p50 | p95 | p99 | Host publication p50 | Native file I/O p50 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · buffered | 29.97 ms | 55.97 ms | 63.31 ms | 0.249 ms | 0.184 ms |
| B · cross-device copy | 29.63 ms | 58.54 ms | 63.73 ms | 0.435 ms | 0.150 ms |
| C · direct output staging | 30.08 ms | 57.73 ms | 67.10 ms | 0.048 ms | 0.124 ms |

All nine sessions passed, each with 35 timed outputs. The last PNG from each
session had the identical encoded SHA-256, so their decoded pixels also match.
The timing harness did not hash earlier frames. The auxiliary filesystem test
checks exact bytes, same-device links, cross-device copies, published file
preservation, symlink rejection, malformed files, and ordinary stage cleanup.
Peak RSS between individual sessions varied enough to leave the memory effect
unresolved.

Direct staging cut the publication subphase by about 0.20 ms. End-to-end
results leave both speed and memory benefits unproven. In the same run, C
had slightly slower median and tails than A, and B's cross-device stage
took longer than the existing buffered publication. Retain the current
default. Revisit direct staging only if a workload shows meaningful
publication cost on its actual filesystem. A hard termination can leave a
private direct-staging directory under the output directory. Integration
would need parent-owned cleanup and validation of errno fallback on the
supported output filesystems.

This public synthetic control leaves production throughput, concurrent
workers, and same-device B latency unmeasured. Exact binary hashes, raw
samples, separate startup metrics and host memory observations are recorded.

```sh
node tests/verify-session-png.cjs /tmp /dev/shm
MIRAGE_PREVIEW_ENCODING=fast MIRAGE_NATIVE_TIMING=1 MIRAGE_RSS_INTERVAL=10 \
  node benchmarks/run.mjs artifacts/research/png-publication/config.json /tmp/png-publication.json
```

The timing command expects an isolated Linux loopback namespace, the pinned
upstream checkout, and a verified Release runtime. Set `MIRAGE_RN_ROOT`,
`MIRAGE_RUNTIME_ROOT`, and `MIRAGE_FANTOM_RELEASE_DIR` accordingly. Set
`TMPDIR` on a different filesystem from the native checkout to reproduce
the measured cross-device behavior.

[Summary](../../artifacts/research/png-publication/summary.json) · [Raw samples](../../artifacts/research/png-publication/raw.json.gz) · [Exact benchmark configuration](../../artifacts/research/png-publication/config.json)

The timing harness removed its temporary outputs after verification. The
preserved image below comes from a previous real Linux render of the same
fixture. Its PNG bytes match all nine timed final-frame SHA-256 values.

[Byte-identical reference output](../../artifacts/research/png-publication/output-by-hash.png)
