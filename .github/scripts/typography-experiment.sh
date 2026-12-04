#!/usr/bin/env bash
set -euo pipefail
out=$1
native="$out/native"
mkdir -p "$native"
for name in structure typography components; do
  cp "artifacts/fidelity-suite/captures/ios-$name.png" "$native/$name.png"
done
cp artifacts/fidelity-suite/captures/ios-typography-metrics.json "$native/typography-metrics.json"
for mode in previous updated; do
  if [[ $mode == updated ]]; then
    export MIRAGE_TEST_CENTER_FULL_FONT_METRICS=1
  else
    unset MIRAGE_TEST_CENTER_FULL_FONT_METRICS
  fi
  dir="$out/$mode/control"
  mkdir -p "$dir"
  cp artifacts/typography/ios.{png,log} "$dir/"
  MIRAGE_RENDER_MODE=device MIRAGE_FLUSH_NATIVE_EVENTS=1 \
    scripts/render.sh "$dir/mirage-ios.png" fixtures/typography > "$dir/mirage-ios.log"
  python3 benchmarks/typography/report.py "$dir" "$out/$mode/control-comparison"
  python3 benchmarks/fidelity/suite.py "$out/$mode/fixture-suite" --ios "$native"
done
python3 benchmarks/fidelity/parity_delta.py \
  "$out/previous/fixture-suite/captures.json" "$out/updated/fixture-suite/captures.json" \
  "$out/frozen-reference-deltas" --platform ios
