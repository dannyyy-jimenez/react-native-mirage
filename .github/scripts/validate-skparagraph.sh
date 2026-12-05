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
python3 benchmarks/typography/skparagraph_matrix.py "$out" "$lato/manifest.json" "$paragraph/manifest.json" "${flags[@]}"
