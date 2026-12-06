# Physical-size advance microbenchmark

Two sequential local runs executed the same public DejaVu Sans corpus
on one pinned logical CPU of an AMD EPYC 9V74. The corpus uses the
unchanged Android reference callback strings, including the plain
holdout. SHA-256 checks bind the font and corpus in both result files.
Each run records 24 batches per variant, with 200 corpus passes per
batch. The order rotates between batches. There are 1,600 shapes or
16,200 individual advance lookups per batch. Both runs use the host
HarfBuzz 10.2.0, FreeType 2.13.3, and Python/ctypes.

| Mode | Unit | Run 1 p50 / p95 (µs) | Run 2 p50 / p95 (µs) |
| --- | --- | ---: | ---: |
| HarfBuzz OpenType, warm font | Shape | 2.321 / 2.486 | 2.334 / 2.532 |
| Physical normal target, warm hb_ft font | Shape | 2.709 / 2.945 | 2.698 / 2.891 |
| Physical monochrome target, warm hb_ft font | Shape | 2.703 / 2.958 | 2.694 / 2.929 |
| Physical monochrome target, fresh hb_ft font per line | Shape | 17.701 / 19.854 | 18.092 / 19.815 |
| Direct physical monochrome FT_Get_Advance | Glyph advance | 1.537 / 1.589 | 1.568 / 1.612 |
| Python memoized physical monochrome advance | Glyph advance | 0.0457 / 0.0462 | 0.0452 / 0.0499 |

[Run 1 raw batches](advance-cost-run-1.json) · [Run 2 raw batches](advance-cost-run-2.json)

The shaping loops share buffer setup costs and reuse a single buffer.
Warm modes use a stable hb_font_t per size and hinting target. The host
hb_ft bridge caches advances per hb_font_t and tests the cache before
calling FT_Get_Advance. The fresh-font variant creates, configures and
destroys an hb_font_t for each line, discarding that cache but retaining
the size-fixed FT_Face. FreeType internals, module and memory caches,
and the host filesystem page cache are not reset. Warm and fresh
monochrome widths were equal for all eight lines. The direct calls reuse
the same FreeType faces after warmup. The Python memo has 60 entries
keyed by size and glyph ID for the single configured face and target.
Its fixed-point total equals the direct total. [Host hb_ft cache](https://github.com/harfbuzz/harfbuzz/blob/10.2.0/src/hb-ft.cc#L446-L488)

The warm physical modes were within 0.4 µs per shape of warm OpenType
in both runs. The fresh-font result mixes construction, destruction and
advance cache effects. The direct and memoized rows include different
foreign-call overheads, so their ratio is not an estimate of a native
speedup. This corpus is small and repeated, and each reported quantile
uses only 24 batch averages. There is no build, render, or acceptance
timing in this experiment.

The pinned Mirage SkShaper path uses its own glyph advance callbacks
through SkFont and does not use the host hb_ft bridge above. A future
advance-only render experiment should preserve and measure the existing
Skia strike caching before adding another cache. Measure misses with
varying fonts, density, and text runs, and preserve the font identity,
size, variations, and advance policy in any new cache key.
[Pinned SkShaper width callbacks](https://github.com/google/skia/blob/3f8fc145ba678f3bd47af50f8fb51bcde474ef9c/modules/skshaper/src/SkShaper_harfbuzz.cpp#L122-L169)

```sh
python3 benchmarks/typography/advance_cost.py /path/to/DejaVuSans.ttf /tmp/advance-cost.json
```
