# Native PNG performance experiment

The original hosted M1 Release capture at 3x measured 117.01 ms median
host-to-PNG, 100.94 ms in the combined encode and write stage, and
6.79 ms in the screenshot stage. Each figure covers 105 warm requests
for the 1206 × 2622 device fixture. These medians are separate spans
and should be compared individually. [M1 hosted report](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47247415688/artifacts/15797525333)

## Isolated native build

The experiment opt-in `MIRAGE_NATIVE_PNG_EXPERIMENT=1` applies the native
patch at React Native `d1204acd5c8fce70bcb53c76dbf304a78fd22887`. It uses
the pinned CPU Skia build and the existing Release toolchain. Package
metadata records the native patch SHA-256, and the Actions runtime cache
keys separate experimental binaries from default binaries. The default
source build and default PNG settings are unchanged. [Native patch](../scripts/patches/fantom-native-png-experiment.patch)

For the experimental binary, set `MIRAGE_NATIVE_TIMING=1` to report
native phases. `MIRAGE_PNG_LEVEL` accepts a level from 0 to 9.
`MIRAGE_PNG_FILTER` accepts `adaptive`, `sub`, or `none`. Unset both
settings to use Skia's original level 6 and adaptive filter selection.
The settings stay fixed for a tester process. [Pinned encoder configuration](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/include/encode/SkPngEncoder.h)

## Phase boundaries

| Phase | Boundary |
| --- | --- |
| Bitmap allocation and clear | Allocate one premultiplied BGRA CPU bitmap, clear it, and set up its canvas. |
| CPU rasterization | Fantom's native paint traversal and synchronous Skia draws, after canvas setup and before returning the painted bitmap. |
| PNG encode | The Skia encoder call, including internal pixel row conversion, filter selection, compression, and writes to its in-memory stream. |
| Compressed stream materialization | Skia's `detachAsData` allocation and stream block copy. |
| Compressed vector copy | Fantom's copy of the compressed bytes into the screenshot's cached vector. |
| Native PNG file I/O | Prepare the destination directory, then open, write, and close the native file. This measures page-cache writes. |
| Host publication I/O | Separate timings for the host file read and the staged file write plus hard-link publication. |
| Host-to-PNG | External request dispatch to acknowledgement of the published PNG. |

A full 1206 × 2622 BGRA frame holds 12,648,528 pixel bytes before row
padding. Moving the SkBitmap into its screenshot transfers the pixel
reference and metadata. The encoder receives a pixmap view of those same
pixels. The capture-to-encode boundary has no full-frame bitmap copy.
Encoder row conversion stays in the encode span. The two explicit copies
measured after encoding move compressed bytes. [SkBitmap move implementation](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/src/core/SkBitmap.cpp)
· [Skia stream materialization](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/src/core/SkStream.cpp)

## Supplemental deflate-only measurement

The supplemental probe reuses two actual Mirage captures. It measures
Python zlib's default strategy on already prepared scanlines. The
`original filters` cases recover the actual Fantom PNG filter bytes and
filtered rows from its IDAT data. The other cases prepare a fixed Sub or
None filter once. Timings exclude filtering, pixel conversion, PNG
framing, React Native rendering and all file I/O. Compare these figures
within this probe. Native Skia uses a different complete encoding path.

Each cell has 105 measured compressions with rotated setting order and
one warmup per setting. All compressed repeats matched byte for byte
within a setting. Every reconstructed PNG decoded to the input RGBA bytes.
The probe used AMD EPYC 9V74 CPU 0, Linux 6.18.64, Python 3.12.14,
Pillow 12.2.0, and zlib 1.3.2. [Raw measurements](../artifacts/native-png/frame-deflate.json)

| Actual frame | Level and precomputed filters | p50 ms | p95 ms | p99 ms | Reconstructed PNG bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| Device 1206 × 2622 | 6, original | 36.36 | 41.43 | 67.54 | 90,522 |
| Device 1206 × 2622 | 1, original | 12.25 | 14.56 | 17.07 | 144,411 |
| Device 1206 × 2622 | 1, Sub | 12.42 | 14.86 | 20.12 | 157,410 |
| Device 1206 × 2622 | 1, None | 12.04 | 13.65 | 21.92 | 144,929 |
| Device 1206 × 2622 | 0, None | 5.65 | 6.64 | 8.23 | 12,652,199 |
| Primitives 320 × 216 | 6, original | 2.62 | 3.70 | 4.92 | 15,494 |
| Primitives 320 × 216 | 1, original | 0.61 | 0.85 | 1.64 | 19,041 |
| Primitives 320 × 216 | 1, Sub | 0.53 | 0.75 | 1.33 | 16,978 |
| Primitives 320 × 216 | 1, None | 0.47 | 0.68 | 0.85 | 14,793 |
| Primitives 320 × 216 | 0, None | 0.10 | 0.21 | 0.62 | 276,800 |

The actual default 3x Mirage PNG is 97,373 bytes. An uncompressed BGRA
buffer would be about 130 times that size. Level 0 is an uncompressed
PNG approximation for studying the size tradeoff. A raw transport
would additionally require explicit pixel format, alpha, stride and
lifetime contracts. This experiment keeps PNG output.

```sh
python3 benchmarks/frame-deflate.py --zlib-version 1.3.2 --samples 105 \
  --output /tmp/mirage-frame-deflate.json artifacts/iphone-16-pro.png artifacts/primitives.png
```

## Hosted native measurement

The isolated Release build and full benchmark passed on Ubuntu 22.04,
AMD EPYC 9V74, Linux 6.8.0-1073-azure, Node 22.14.0, four available CPUs
with affinity 0–3, and about 16 GiB memory. Release used Clang 14.0.0.
Each setting used three independent sessions with one warmup and 35
timed requests per session. Metro disk and filesystem page caches
persisted across sessions. All 15 sessions and 525 timed requests
passed. [Hosted validation](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47298750482)
· [Verified archive](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47298750482/artifacts/15824379595)

| Native settings | Host p50 ms | Host p95 ms | Host p99 ms | Encoder p50 ms | Encoder p95 ms | PNG bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Default, level 6 adaptive | 108.34 | 114.63 | 130.42 | 93.16 | 97.20 | 97,373 |
| Level 1 adaptive | 86.09 | 91.27 | 92.69 | 69.94 | 70.75 | 144,615 |
| Level 1 Sub | 32.05 | 37.09 | 38.67 | 16.09 | 16.33 | 157,638 |
| Level 1 None | 31.54 | 36.55 | 38.05 | 15.42 | 15.66 | 145,133 |
| Level 0 None | 60.42 | 70.63 | 78.08 | 19.03 | 24.30 | 12,671,687 |

The encoder accounts for 93.16 ms of the 108.34 ms default median
host interval in the new measurement. This explains the earlier
117.01 ms host interval and 100.94 ms combined PNG stage on the other
hosted runner. Native paint and the explicit copies and file operations
were much shorter in this compressed configuration. Compare the
settings below on the same hosted runner and build.

| Native or host phase p50 ms | Default | Level 1 None | Level 0 None |
| --- | ---: | ---: | ---: |
| Bitmap allocation and clear | 0.882 | 0.843 | 0.830 |
| CPU rasterization | 4.560 | 4.561 | 4.571 |
| Native PNG encoding | 93.161 | 15.415 | 19.028 |
| Compressed stream materialization | 0.010 | 0.015 | 1.227 |
| Compressed vector copy | 0.003 | 0.003 | 0.796 |
| Native PNG file I/O | 0.191 | 0.219 | 7.724 |
| Host PNG read I/O | 0.213 | 0.222 | 2.444 |
| Host PNG publication I/O | 0.242 | 0.277 | 8.650 |

The fastest tested setting was level 1 with filtering disabled. It
reduced median host latency by 71% with a 49% larger PNG. Level 1 with
the original adaptive filters saved less time. Fixed Sub and None
eliminate adaptive filter selection and also change the data presented
to zlib, so their timings cover both effects. The level 0 PNG was
almost 12.7 MB and the extra copying and file I/O raised host latency
to 60.42 ms. These results favor opt-in level 1 None for latency on
this fixture. A raw output path has no demonstrated benefit for the
current file-based pipeline. The standard renderer's default remains
level 6 adaptive.

All five settings decoded to the same RGBA bytes as the Milestone 0
PNG. The patched default also matched its encoded SHA-256. Two captured
PNG repeats and the three measured session finals matched bytes within
each setting. The fixed Sub and None outputs used their requested
filters on every scanline. [Raw samples](../artifacts/native-png/hosted-results.json)
· [Pixel verification](../artifacts/native-png/hosted-pixel-checks.json)
· [Actual level 1 capture](../artifacts/native-png/level1-none.png)

The archive digest is
`sha256:0a925c619d3e7b537cbac4e3c0b88abfa7b29d1266224b81ba66778132842ff4`.
The metadata identifies patch SHA-256
`1e5ac7ad4c68bf0825fdb6695671767157798737dd0e71bb453082ff9fcea98d`.
[Instrumented Release build](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47298750482/artifacts/15825056615)

Reproduce inside a loopback-only Linux worker with the pinned upstream
JavaScript checkout, ICU 70, and the instrumented Release artifact
unzipped into `MIRAGE_FANTOM_RELEASE_DIR`.

```sh
mkdir -p /tmp/mirage-native-png
bash .github/scripts/validate-native-png.sh /tmp/mirage-native-png
```
