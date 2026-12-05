#!/usr/bin/env bash
set -euo pipefail
usage() {
  printf '%s\n' 'Usage: scripts/render.sh OUTPUT.png [FIXTURE]' '       scripts/render.sh --session OUTPUT_DIRECTORY [FIXTURE]' '       scripts/render.sh --pool WORKERS OUTPUT_DIRECTORY [FIXTURE]' >&2
  exit 2
}
session=0
pool=''
if [[ ${1:-} == --pool ]]; then
  [[ $# -ge 3 ]] || usage
  pool=$2
  shift 2
fi
if [[ ${1:-} == --session ]]; then session=1; shift; fi
[[ $# -ge 1 && $# -le 2 ]] || usage
project=$(dirname "$(dirname "$(realpath "$0")")")
source "$project/scripts/fantom.env"
output=$(realpath -m -- "$1")
if [[ -n "$pool" && $session == 0 ]]; then
  exec node "$project/runtime/pool.cjs" "$pool" "$output" "${2:-primitives}"
fi
[[ $session == 1 || "$output" == *.png ]] || usage
upstream=$(realpath -m "${MIRAGE_RN_ROOT:-.build/react-native}")
case "${2:-primitives}" in
  simple|primitives|device) fixture="$project/fixtures/${2:-primitives}.js" ;;
  *) fixture=$(realpath -- "$2"); [[ -f "$fixture/index.js" ]] || usage ;;
esac
[[ $(git -C "$upstream" rev-parse HEAD) == "$FANTOM_REVISION" ]] || { echo 'Unexpected Fantom revision.' >&2; exit 1; }
default_tester="$upstream/private/react-native-fantom/build/tester"
tester=$(realpath -m -- "${MIRAGE_RUNTIME_ROOT:-$default_tester}")
if [[ $session == 1 ]]; then
  tester=$(realpath -m -- "${MIRAGE_FANTOM_TESTER_DIR:-$tester}")
fi
if [[ $session == 0 && "$tester" != "$default_tester" ]] &&
   ! grep -qF 'process.env.MIRAGE_FANTOM_EXECUTABLE' "$upstream/private/react-native-fantom/repl/runRepl.js"; then
  echo 'An external Fantom tester requires runtime/fantom-runtime-path.patch in the pinned React Native checkout.' >&2
  exit 1
fi
[[ -x "$tester/fantom_tester" && -f "$tester/libhermesvm.so" ]] || { echo 'Fantom runtime is missing. Install the precompiled runtime or run scripts/build-linux.sh.' >&2; exit 1; }
if [[ ${MIRAGE_TEST_EXACT_FONT_WEIGHT:-0} == 1 ]] &&
   ! grep -aFq MIRAGE_TEST_EXACT_FONT_WEIGHT "$tester/fantom_tester"; then
  echo 'The staged Fantom runtime does not include the experimental exact custom-font matcher.' >&2
  exit 1
fi
if [[ ${MIRAGE_TEST_TEXT_POLICY:-0} == 1 ]] &&
   ! grep -aFq MIRAGE_TEST_TEXT_POLICY "$tester/fantom_tester"; then
  echo 'The staged Fantom runtime does not include the experimental platform text policy.' >&2
  exit 1
fi
if [[ ${MIRAGE_TEST_CENTER_FULL_FONT_METRICS:-0} == 1 ]] &&
   ! grep -aFq MIRAGE_TEST_CENTER_FULL_FONT_METRICS "$tester/fantom_tester"; then
  echo 'The staged Fantom runtime does not include the experimental baseline correction.' >&2
  exit 1
fi
if [[ ${MIRAGE_TEST_SKPARAGRAPH:-0} == 1 ]] &&
   ! grep -aFq MIRAGE_TEST_SKPARAGRAPH "$tester/fantom_tester"; then
  echo 'The staged Fantom runtime does not include the experimental SkParagraph backend.' >&2
  exit 1
fi
if [[ $session == 1 ]]; then mkdir -p -- "$output"; else mkdir -p -- "$(dirname "$output")"; fi
job=$(mktemp -d "$upstream/mirage-job-XXXXXXXX")
publish=''
export __FANTOM_RUN_ID__="${job##*/}"
cleanup() {
  rm -rf -- "$job" "$upstream/private/react-native-fantom/.out/js-builds/$__FANTOM_RUN_ID__"
  if [[ -n "$publish" ]]; then rm -f -- "$publish"; fi
}
trap cleanup EXIT
if [[ ${2:-} == device || -n ${MIRAGE_RENDER_MODE:-} || -n ${MIRAGE_DEVICE_PROFILE:-} || -n ${MIRAGE_PIXEL_DENSITY:-} ]]; then
  export MIRAGE_RENDER_MODE="${MIRAGE_RENDER_MODE:-device}"
  export MIRAGE_DEVICE_PROFILE="${MIRAGE_DEVICE_PROFILE:-$project/profiles/iphone-16-pro.json}"
  export MIRAGE_METRO_JOB="$job"
  cp -- "$project/runtime/run-device.js" "$job/mirage-device.js"
  cp -- "$project/runtime/chrome-assets/MirageClock.ttf" "$project/runtime/chrome-assets/"{wifi-ios,battery-ios}.png "$job/"
  cp -- "$project/runtime/device-chrome.js" "$job/mirage-device-chrome.js"
  cp -- "$project/runtime/safe-area.js" "$job/mirage-safe-area.js"
fi
if [[ -d "$fixture" ]]; then
  cp -R -- "$fixture" "$job/fixture"
else
  mkdir -- "$job/fixture"
  cp -- "$fixture" "$job/fixture/index.js"
  cp -- "$project/fixtures/capture.js" "$job/fixture/capture.js"
fi
# Always capture to the private job directory, then publish on success.
node - "$job" "$project" "$session" <<'NODE'
const fs = require('node:fs');
const path = require('node:path');
const job = process.argv[2];
const repetitions = Number(process.env.MIRAGE_WARM_RENDERS ?? 1);
if (!Number.isSafeInteger(repetitions) || repetitions < 1 || repetitions > 1000) {
  throw new Error('MIRAGE_WARM_RENDERS must be an integer between 1 and 1000.');
}
const resolved = process.env.MIRAGE_METRO_JOB != null
  ? require(path.join(process.argv[3], 'runtime/device-profile.cjs')).loadProfile(
    process.env.MIRAGE_DEVICE_PROFILE, process.env.MIRAGE_PIXEL_DENSITY,
    process.env.MIRAGE_RENDER_MODE, process.env.MIRAGE_COMPONENT_SIZE)
  : null;
const setup = resolved == null
  ? "require('./fixture').default"
  : `require('./mirage-device').createCapture(${JSON.stringify(resolved)}, () => require('./fixture').default, ${process.env.MIRAGE_FLUSH_NATIVE_EVENTS === '1'})`;
if (resolved) {
  fs.writeFileSync(path.join(job, 'platform'), resolved.profile.platform);
  if (process.env.MIRAGE_TEST_TEXT_POLICY === '1') {
    fs.writeFileSync(path.join(job, 'text-scale'), String(resolved.profile.pixelDensity));
  }
} else if (process.env.MIRAGE_TEST_TEXT_POLICY === '1') {
  throw new Error('The experimental text policy requires a device profile.');
}
const fontManifest = process.env.MIRAGE_FONT_MANIFEST;
const fonts = fontManifest ? require(path.join(process.argv[3], 'runtime/font-manifest.cjs')).stageFonts(fontManifest, job) : [];
const registerFonts = fonts.length ? `
  const NativeFantom = require('../packages/react-native/src/private/testing/fantom/specs/NativeFantom').default;
  for (const font of ${JSON.stringify(fonts)}) NativeFantom.registerFont(font);
` : '';
const session = process.argv[4] === '1';
fs.writeFileSync(path.join(job, 'entry.js'), session ? `
  ${registerFonts}
  globalThis.__mirageCapture = ${setup};
` : `
  ${registerFonts}
  const capture = ${setup};
  const output = ${JSON.stringify(path.join(job, 'capture.png'))};
  capture(output, undefined, ${process.env.MIRAGE_REPORT_LAYOUT === '1'});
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
export LD_LIBRARY_PATH="$tester${MIRAGE_RUNTIME_LIBRARY_PATH:+:$MIRAGE_RUNTIME_LIBRARY_PATH}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
if [[ -n ${MIRAGE_RUNTIME_ROOT:-} ]]; then
  export MIRAGE_FANTOM_EXECUTABLE="$tester/fantom_tester"
fi
preload=()
if [[ -f "$job/platform" ]]; then
  export MIRAGE_METRO_PLATFORM=$(cat "$job/platform")
  if [[ -f "$job/text-scale" ]]; then
    export MIRAGE_TEST_TEXT_PLATFORM="$MIRAGE_METRO_PLATFORM"
    export MIRAGE_TEST_TEXT_SCALE=$(cat "$job/text-scale")
  fi
  preload=(--require "$project/runtime/metro-device.cjs")
fi
if [[ $session == 1 ]]; then
  timeout --kill-after=5s "${MIRAGE_TIMEOUT:-180s}" node "${preload[@]}" "$project/runtime/session.cjs" "$job" "$tester/fantom_tester" "$output" "$fixture"
  exit 0
fi
timeout --kill-after=5s "${MIRAGE_TIMEOUT:-180s}" node "${preload[@]}" private/react-native-fantom/repl/index.js "$job/entry.js"
[[ -s "$job/capture.png" ]] || { echo 'Fantom did not produce a PNG.' >&2; exit 1; }
publish=$(mktemp "$(dirname "$output")/.mirage-capture-XXXXXXXX")
cp -- "$job/capture.png" "$publish"
chmod 644 "$publish"
mv -fT -- "$publish" "$output"
