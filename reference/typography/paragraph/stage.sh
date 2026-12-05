#!/usr/bin/env bash
set -euo pipefail
[[ $# == 1 ]] || { echo 'Usage: stage.sh APP_DIRECTORY' >&2; exit 2; }
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
fixture="$here/../../../fixtures/typography/paragraph"
mkdir -p -- "$1/fonts"
app=$(cd -- "$1" && pwd)
cp -- "$here/"{App.js,index.js,app.json,package.json} "$app/"
cp -- "$fixture/index.js" "$app/Paragraph.js"
cp -- "$fixture/cases.json" "$app/cases.json"

cd "$app/fonts"
revision=4662aa00aa3cbe69de11428b65ead922c2ab9683
google="https://raw.githubusercontent.com/google/fonts/$revision/ofl"
download() { curl -fsSL --retry 3 "$1" -o "$2"; }
download "$google/mplus1p/MPLUS1p-Regular.ttf" MPLUS1p-Regular.ttf
download "$google/mplus1p/OFL.txt" MPLUS1p-OFL.txt
download "$google/notoemoji/NotoEmoji%5Bwght%5D.ttf" NotoEmoji.ttf
download "$google/notoemoji/OFL.txt" NotoEmoji-OFL.txt
archive=$(mktemp)
trap 'rm -f -- "$archive"' EXIT
download 'https://registry.npmjs.org/dejavu-fonts-ttf/-/dejavu-fonts-ttf-2.37.3.tgz' "$archive"
tar -xOf "$archive" package/ttf/DejaVuSans.ttf > DejaVuSans.ttf
tar -xOf "$archive" package/LICENSE > DejaVu-LICENSE
shasum -a 256 -c "$here/font-files.sha256"
cp -- "$here/font-files.sha256" "$app/font-files.sha256"
python3 - "$here/font-files.sha256" <<'PY'
import json
from pathlib import Path
import sys

checksums = {name: digest for digest, name in map(str.split, Path(sys.argv[1]).read_text().splitlines())}
entries = [
    ("DejaVu Sans", "DejaVuSans.ttf", "DejaVu-LICENSE"),
    ("M PLUS 1p", "MPLUS1p-Regular.ttf", "MPLUS1p-OFL.txt"),
    ("Noto Emoji", "NotoEmoji.ttf", "NotoEmoji-OFL.txt"),
]
fonts = [
    {"family": family, "path": name, "sha256": checksums[name], "license": notice}
    for family, name, notice in entries
]
Path("manifest.json").write_text(json.dumps({"schemaVersion": 1, "fonts": fonts}, indent=2) + "\n")
PY
