#!/usr/bin/env bash
set -euo pipefail
out=$(realpath -m -- "${1:?expected evidence directory}")
mkdir -p "$out"
node benchmarks/run.mjs benchmarks/native-png.json "$out/results.json" 2>&1 | tee "$out/benchmark.log"
python3 benchmarks/check-native-png.py "$out/results.json" "$out/png" 2>&1 | tee "$out/pixels.log"
if [[ $# -ge 2 ]]; then
  node --test tests/preview-encoding.test.mjs 2>&1 | tee "$out/preview-encoding.log"
  python3 benchmarks/public-png-suite.py "$2" "$out/public-suite" 2>&1 | tee "$out/public-suite.log"
fi
