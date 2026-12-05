#!/usr/bin/env bash
set -euo pipefail
[[ $# == 1 ]] || { echo 'Usage: stage-lato.sh FONT_DIRECTORY' >&2; exit 2; }
here=$(dirname "$(realpath "$0")")
mkdir -p "$1"
cd "$1"
revision=4662aa00aa3cbe69de11428b65ead922c2ab9683
while read -r digest name; do
  curl --fail --silent --show-error --location --retry 3 \
    "https://raw.githubusercontent.com/google/fonts/$revision/ofl/lato/$name" -o "$name"
  printf '%s  %s\n' "$digest" "$name" | sha256sum --strict -c
done < "$here/lato-files.sha256"
python3 - "$here/lato-files.sha256" <<'PY'
import json
from pathlib import Path
import sys

checksums = Path(sys.argv[1]).read_text().splitlines()
fonts = [
    {"family": "Lato", "path": name, "sha256": digest, "license": "OFL.txt"}
    for digest, name in (line.split() for line in checksums)
    if name.endswith(".ttf")
]
Path("manifest.json").write_text(json.dumps({"schemaVersion": 1, "fonts": fonts}, indent=2) + "\n")
PY
