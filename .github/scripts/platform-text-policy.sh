#!/usr/bin/env bash
set -euo pipefail
out=$1
for mode in previous updated; do
  if [[ $mode == updated ]]; then
    export MIRAGE_TEST_TEXT_POLICY=1
  else
    unset MIRAGE_TEST_TEXT_POLICY
  fi
  dir="$out/$mode/control"
  mkdir -p "$dir"
  cp artifacts/typography/{ios,android}.{png,log} "$dir/"
  for platform in ios android; do
    profile=profiles/iphone-16-pro.json
    if [[ $platform == android ]]; then profile=profiles/android-15-reference.json; fi
    MIRAGE_DEVICE_PROFILE="$profile" MIRAGE_RENDER_MODE=device MIRAGE_FLUSH_NATIVE_EVENTS=1 \
      scripts/render.sh "$dir/mirage-$platform.png" fixtures/typography > "$dir/mirage-$platform.log"
  done
  python3 benchmarks/typography/report.py "$dir" "$out/$mode/control-comparison"
done
for platform in ios android; do
  python3 benchmarks/fidelity/parity_delta.py \
    "$out/previous/control-comparison/$platform/captures.json" \
    "$out/updated/control-comparison/$platform/captures.json" \
    "$out/deltas-$platform" --platform "$platform"
done
