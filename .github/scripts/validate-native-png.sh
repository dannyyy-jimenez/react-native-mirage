#!/usr/bin/env bash
set -euo pipefail
out=$(realpath -m -- "${1:?expected evidence directory}")
node benchmarks/run.mjs benchmarks/native-png.json "$out/results.json" 2>&1 | tee "$out/benchmark.log"
python3 benchmarks/check-native-png.py "$out/results.json" "$out/png" 2>&1 | tee "$out/pixels.log"
