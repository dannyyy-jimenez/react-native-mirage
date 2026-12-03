#!/usr/bin/env bash
set -euo pipefail
usage() { printf '%s\n' 'Usage: scripts/render.sh OUTPUT.png [simple|primitives|/path/to/self-contained-fixture-directory]' >&2; exit 2; }
[[ $# -ge 1 && $# -le 2 ]] || usage
project=$(dirname "$(dirname "$(realpath "$0")")")
source "$project/scripts/fantom.env"
output=$(realpath -m -- "$1")
[[ "$output" == *.png ]] || usage
upstream=$(realpath -m "${MIRAGE_RN_ROOT:-.build/react-native}")
case "${2:-primitives}" in
  simple|primitives) fixture="$project/fixtures/${2:-primitives}.js" ;;
  *) fixture=$(realpath -- "$2"); [[ -f "$fixture/index.js" ]] || usage ;;
esac
[[ $(git -C "$upstream" rev-parse HEAD) == "$FANTOM_REVISION" ]] || { echo 'Unexpected Fantom revision.' >&2; exit 1; }
tester="$upstream/private/react-native-fantom/build/tester"
[[ -x "$tester/fantom_tester" && -f "$tester/libhermesvm.so" ]] || { echo 'Run scripts/build-linux.sh first.' >&2; exit 1; }
mkdir -p -- "$(dirname "$output")"
job=$(mktemp -d "$upstream/mirage-job-XXXXXXXX")
publish=''
export __FANTOM_RUN_ID__="${job##*/}"
cleanup() {
  rm -rf -- "$job" "$upstream/private/react-native-fantom/.out/js-builds/$__FANTOM_RUN_ID__"
  if [[ -n "$publish" ]]; then rm -f -- "$publish"; fi
}
trap cleanup EXIT
if [[ -d "$fixture" ]]; then
  cp -R -- "$fixture" "$job/fixture"
else
  mkdir -- "$job/fixture"
  cp -- "$fixture" "$job/fixture/index.js"
  cp -- "$project/fixtures/capture.js" "$job/fixture/capture.js"
fi
# Always capture to the private job directory, then publish on success.
node - "$job" <<'NODE'
const fs = require('node:fs');
const path = require('node:path');
const job = process.argv[2];
const repetitions = Number(process.env.MIRAGE_WARM_RENDERS ?? 1);
if (!Number.isSafeInteger(repetitions) || repetitions < 1 || repetitions > 1000) {
  throw new Error('MIRAGE_WARM_RENDERS must be an integer between 1 and 1000.');
}
fs.writeFileSync(path.join(job, 'entry.js'), `
  const capture = require('./fixture').default;
  const output = ${JSON.stringify(path.join(job, 'capture.png'))};
  capture(output);
  for (let i = 1; i < ${repetitions}; i++) {
    const start = performance.now();
    capture(output);
    const durationMs = performance.now() - start;
    console.log('MIRAGE_BENCHMARK ' + JSON.stringify({phase: 'warm_end_to_end', durationMs}));
  }
`);
NODE
cd "$upstream"
export FANTOM_FORCE_OSS_BUILD=1 LC_ALL=C.UTF-8 TZ=UTC
export LD_LIBRARY_PATH="$tester"
timeout --kill-after=5s "${MIRAGE_TIMEOUT:-180s}" node private/react-native-fantom/repl/index.js "$job/entry.js"
[[ -s "$job/capture.png" ]] || { echo 'Fantom did not produce a PNG.' >&2; exit 1; }
publish=$(mktemp "$(dirname "$output")/.mirage-capture-XXXXXXXX")
cp -- "$job/capture.png" "$publish"
chmod 644 "$publish"
mv -fT -- "$publish" "$output"
