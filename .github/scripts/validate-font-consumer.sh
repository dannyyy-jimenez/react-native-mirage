#!/usr/bin/env bash
set -euo pipefail

project=${1:?expected Mirage checkout}
consumer=${2:?expected clean consumer directory}
cd "$consumer"
mkdir -p font-fixture fonts results/font
cp "$project/fixtures/typography/font-manifest/index.js" font-fixture/
source=.build/react-native/node_modules/dejavu-fonts-ttf
cp "$source/ttf/DejaVuSerif.ttf" "$source/LICENSE" fonts/
node --input-type=module <<'NODE'
import {readFileSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const manifest = {schemaVersion: 1, fonts: [{
  family: 'DejaVu Serif', path: 'DejaVuSerif.ttf', license: 'LICENSE',
  sha256: createHash('sha256').update(readFileSync('fonts/DejaVuSerif.ttf')).digest('hex'),
}]};
writeFileSync('fonts/manifest.json', JSON.stringify(manifest));
manifest.fonts[0].sha256 = '0'.repeat(64);
writeFileSync('fonts/bad.json', JSON.stringify(manifest));
NODE

cli=./node_modules/.bin/mirage
flags=(--fixture font-fixture --mode component --size 320x90 --density 2)
"$cli" render "${flags[@]}" --output results/font/fallback.png
"$cli" render "${flags[@]}" --font-manifest fonts/manifest.json --output results/font/registered.png
printf '%s\n' '{"id":"first"}' '{"id":"repeat"}' | "$cli" session "${flags[@]}" \
  --font-manifest fonts/manifest.json --output results/font/session > results/font/session.jsonl
jq -es 'map(.type)==["ready","rendered","rendered"] and .[0].pngEncoding.selected=="fast"' \
  results/font/session.jsonl >/dev/null
cmp results/font/session/{first,repeat}.png

if "$cli" render "${flags[@]}" --font-manifest fonts/bad.json --output results/font/bad.png \
    --diagnostics results/font/rejection.json; then
  echo 'Invalid font hash unexpectedly rendered.' >&2
  exit 1
fi
test ! -e results/font/bad.png
jq -e '.status == "failed" and any(.diagnostics[]; .code == "INVALID_FONT_MANIFEST")' \
  results/font/rejection.json >/dev/null
python3 - <<'PYTHON'
from pathlib import Path
from PIL import Image, ImageDraw

root = Path('results/font')
fallback, registered, retained = [
    Image.open(root / name).convert('RGBA')
    for name in ('fallback.png', 'registered.png', 'session/first.png')
]
assert fallback.size == registered.size == retained.size == (640, 180)
assert fallback.tobytes() != registered.tobytes()
assert registered.tobytes() == retained.tobytes()
image = Image.new('RGB', (1284, 204), '#eef1f4')
for x, text, frame in zip((0, 644), ('Fallback', 'Registered DejaVu Serif'),
                          (fallback, registered), strict=True):
    ImageDraw.Draw(image).text((x + 6, 5), text, fill='black')
    image.paste(frame, (x, 24))
image.save(root / 'comparison.png')
PYTHON
