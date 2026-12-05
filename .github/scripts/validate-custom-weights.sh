#!/usr/bin/env bash
set -euo pipefail
[[ $# == 2 ]] || { echo 'Expected output and staged font directories' >&2; exit 2; }
out=$1
fonts=$2
mkdir -p "$out"
fixture=fixtures/typography/custom-weights
export MIRAGE_RUNTIME_ROOT="$MIRAGE_FANTOM_RELEASE_DIR"
export MIRAGE_RENDER_MODE=device MIRAGE_PREVIEW_ENCODING=fast MIRAGE_FLUSH_NATIVE_EVENTS=1
export MIRAGE_FONT_MANIFEST="$fonts/manifest.json"
for mode in legacy candidate repeat; do
  legacy=0
  [[ $mode != legacy ]] || legacy=1
  MIRAGE_TEST_LEGACY_FONT_WEIGHT=$legacy scripts/render.sh "$out/$mode.png" "$fixture" > "$out/$mode.log" 2>&1
done
cmp "$out/candidate.png" "$out/repeat.png"
python - "$fonts" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
manifest = json.loads((root / 'manifest.json').read_text())
for style in ('Medium', 'SemiBold'):
    font = next(font for font in manifest['fonts'] if font['path'] == f'Lato-{style}.ttf')
    (root / f'{style}.json').write_text(json.dumps({**manifest, 'fonts': [font]}))
PY
for style in Medium SemiBold; do
  MIRAGE_FONT_MANIFEST="$fonts/$style.json" \
    scripts/render.sh "$out/$style.png" "$fixture" > "$out/$style.log" 2>&1
done
python benchmarks/typography/custom_weights.py "$out" --native artifacts/typography/custom-weights/ios.png
unset MIRAGE_FONT_MANIFEST MIRAGE_FLUSH_NATIVE_EVENTS
node - "$out/retained-config.json" "$fonts/manifest.json" "$fixture" <<'NODE'
const fs = require('node:fs');
const {scenarios} = JSON.parse(fs.readFileSync('benchmarks/persistent-device.json', 'utf8'));
const base = scenarios.find(scenario => scenario.argv.includes('MIRAGE_PIXEL_DENSITY=3') &&
  scenario.argv.at(-1) === 'release');
if (!base) throw new Error('Missing the frozen 3× Release benchmark configuration');
const variants = [false, true].flatMap(custom =>
  ['legacy', 'candidate'].map((name, index) => {
    const argv = [...base.argv];
    if (custom) {
      argv[argv.indexOf('device')] = process.argv[4];
      argv.unshift('env', 'MIRAGE_FONT_MANIFEST=' + process.argv[3]);
    }
    return {
      ...base,
      name: base.name + ', ' + (custom ? 'Lato fixture, ' : 'canonical device fixture, ') + name,
      argv: ['env', 'MIRAGE_TEST_LEGACY_FONT_WEIGHT=' + (1 - index), ...argv],
    };
  }));
fs.writeFileSync(process.argv[2], JSON.stringify({scenarios: variants}, null, 2) + '\n');
NODE
node benchmarks/run.mjs "$out/retained-config.json" "$out/retained.json"
python benchmarks/fidelity/integrated.py "$out/frozen" --verify-encoding-only
