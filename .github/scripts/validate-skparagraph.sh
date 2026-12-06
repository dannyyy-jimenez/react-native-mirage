#!/usr/bin/env bash
set -euo pipefail
[[ $# == 3 ]] || { echo 'Expected evidence, Lato and paragraph font directories' >&2; exit 2; }
out=$(realpath -m -- "$1")
lato=$(realpath -- "$2")
paragraph=$(realpath -- "$3")
export MIRAGE_RUNTIME_ROOT="${MIRAGE_FANTOM_RELEASE_DIR:?Expected verified Release artifact}"
export MIRAGE_PREVIEW_ENCODING=fast MIRAGE_RENDER_MODE=device
mkdir -p "$out"
flags=()
if [[ ${SKPARAGRAPH_LPIPS:-0} == 1 ]]; then flags+=(--lpips); fi
if [[ ${SKPARAGRAPH_RESEARCH:-0} == 1 ]]; then
  for feature in ANDROID_PADDING NO_FONT_LEADING IOS_WIDTH ROUTE; do
    grep -aFq "MIRAGE_TEST_SKPARAGRAPH_$feature" "$MIRAGE_RUNTIME_ROOT/fantom_tester" || {
      printf 'Research runtime does not contain %s\n' "$feature" >&2
      exit 1
    }
  done
  flags+=(--research)
fi
effects_status=0
if [[ ${MIRAGE_PRODUCTION_RESEARCH:-0} == 1 ]]; then
  effect_flags=()
  if [[ ${SKPARAGRAPH_LPIPS:-0} == 1 ]]; then effect_flags+=(--lpips); fi
  python3 benchmarks/fidelity/effects_matrix.py "$out/effects" --runtime "$MIRAGE_RUNTIME_ROOT" --timings "${effect_flags[@]}" || effects_status=$?
  flags+=(--production)
fi
python3 benchmarks/typography/skparagraph_matrix.py "$out" "$lato/manifest.json" "$paragraph/manifest.json" "${flags[@]}"
exit "$effects_status"
