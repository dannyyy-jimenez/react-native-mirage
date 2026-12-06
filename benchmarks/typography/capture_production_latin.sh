#!/usr/bin/env bash
# Run this script from the Mirage checkout with the renderer isolated to loopback.
set -euo pipefail
if [[ $# != 2 || -e "$2" ]]; then
  echo "Usage: $0 LICENSED_FONT_MANIFEST NEW_OUTPUT_DIRECTORY" >&2
  exit 2
fi
runtime=${MIRAGE_RUNTIME_ROOT:?Set MIRAGE_RUNTIME_ROOT to the verified source-build Release package}
digest=$(sha256sum "$runtime/fantom_tester" | cut -d' ' -f1)
if [[ "$digest" != f0db90e16b2e034bad570abab3326d968e7d71ea44aabc61829a7b9bf7c89e14 ]]; then
  echo 'This control uses artifact 15957329031. Preserve its exact runtime identity.' >&2
  exit 2
fi
mkdir -p "$2/fonts"
out=$(realpath "$2")
root=$(pwd)
manifest=$(realpath "$1")
python3 - "$manifest" "$out/fonts" <<'PY'
import json
from pathlib import Path
import shutil
import sys

manifest, output = map(Path, sys.argv[1:])
spec = json.loads(manifest.read_text())
for font in spec["fonts"]:
    for kind in ("path", "license"):
        source = (manifest.parent / font[kind]).resolve(strict=True)
        shutil.copyfile(source, output / source.name)
        font[kind] = source.name
(output / "manifest.json").write_text(json.dumps(spec, indent=2) + "\n")
PY
export MIRAGE_FONT_MANIFEST="$out/fonts/manifest.json"
export MIRAGE_RENDER_MODE=device MIRAGE_PIXEL_DENSITY=3 MIRAGE_PREVIEW_ENCODING=fast
export MIRAGE_FLUSH_NATIVE_EVENTS=1 MIRAGE_TIMEOUT=90s
export MIRAGE_TEST_SKPARAGRAPH_IOS_WIDTH=0 MIRAGE_TEST_SKPARAGRAPH_TRACE=0
export MIRAGE_TEST_TEXT_POLICY=0 MIRAGE_TEST_EXACT_FONT_WEIGHT=0
for profile in iphone-16-pro android-15-reference; do
  export MIRAGE_DEVICE_PROFILE="$root/profiles/$profile.json"
  platform=ios
  if [[ "$profile" == android-15-reference ]]; then platform=android; fi
  for variant in stock selective; do
    if [[ "$variant" == stock ]]; then
      export MIRAGE_TEST_SKPARAGRAPH=0 MIRAGE_TEST_SKPARAGRAPH_ROUTE=0
      export MIRAGE_TEST_SKPARAGRAPH_ANDROID_PADDING=0 MIRAGE_TEST_SKPARAGRAPH_NO_FONT_LEADING=0
    else
      export MIRAGE_TEST_SKPARAGRAPH=1 MIRAGE_TEST_SKPARAGRAPH_ROUTE=complex-or-explicit-font
      export MIRAGE_TEST_SKPARAGRAPH_ANDROID_PADDING=1 MIRAGE_TEST_SKPARAGRAPH_NO_FONT_LEADING=1
    fi
    target="$out/$platform-$variant"
    mkdir "$target"
    printf '%s\n' '{"id":"first"}' '{"id":"repeat"}' |
      scripts/render.sh --session "$target" fixtures/typography/production-latin > "$target/session.jsonl" 2> "$target/capture.log"
    cmp "$target/first.png" "$target/repeat.png"
  done
done
