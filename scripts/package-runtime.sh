#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 1 ]] || { echo 'Usage: scripts/package-runtime.sh OUTPUT_DIRECTORY' >&2; exit 2; }
script_dir=$(dirname "$(realpath "$0")")
source "$script_dir/fantom.env"
upstream=$(realpath "${MIRAGE_RN_ROOT:-.build/react-native}")
output=$(realpath -m -- "$1")
tester="$upstream/private/react-native-fantom/build/tester"
[[ $(git -C "$upstream" rev-parse HEAD) == "$FANTOM_REVISION" ]]
configuration=$(sed -n 's/^CMAKE_BUILD_TYPE:STRING=//p' "$tester/CMakeCache.txt")
[[ "$configuration" == Debug || "$configuration" == Release ]]
[[ ! -e "$output" ]] || { echo 'Runtime output directory must be new.' >&2; exit 1; }
install -d "$output/licenses"
install -m 755 "$tester"/{fantom_tester,libhermesvm.so,libjsi.so} "$output"
install -m 644 "$upstream/LICENSE" "$output/licenses/React-Native-LICENSE"
install -m 644 "$script_dir/../THIRD_PARTY_NOTICES" "$output/licenses/Mirage-THIRD_PARTY_NOTICES"
{
  printf 'react_native_revision=%s\nconfiguration=%s\n' "$FANTOM_REVISION" "$configuration"
  patch="$script_dir/patches/fantom-custom-font-weight.patch"
  text_experiment="${MIRAGE_NATIVE_TEXT_EXPERIMENT:-off}"
  if [[ "$text_experiment" != skparagraph ]]; then
    git -C "$upstream" apply --reverse --check "$patch"
  fi
  printf 'custom_font_weight_patch_sha256=%s\n' "$(sha256sum "$patch" | cut -d' ' -f1)"
  if grep -Eiq '^MIRAGE_ENABLE_SKPARAGRAPH:BOOL=(true|on|1)$' "$tester/CMakeCache.txt"; then
    [[ "$text_experiment" == skparagraph ]]
    printf 'text_backend=skparagraph-capable\n'
    for entry in \
      "skparagraph_build:$script_dir/patches/fantom-skparagraph-build.patch" \
      "native_text_policy:$script_dir/../experiments/typography/platform-text-policy.patch" \
      "skparagraph_backend:$script_dir/../experiments/typography/skparagraph-backend.patch"; do
      printf '%s_patch_sha256=%s\n' "${entry%%:*}" "$(sha256sum "${entry#*:}" | cut -d' ' -f1)"
    done
    effects_patch="$script_dir/../experiments/effects/raster-policy.patch"
    git -C "$upstream" apply --reverse --check "$effects_patch"
    printf 'production_effects_patch_sha256=%s\n' "$(sha256sum "$effects_patch" | cut -d' ' -f1)"
    dpkg-query --show --showformat='icu_package=${Package} ${Version}\n' libicu-dev
    printf 'skia_revision=3f8fc145ba678f3bd47af50f8fb51bcde474ef9c\n'
    printf 'harfbuzz_revision=8d1b000a3edc90c12267b836b4ef3f81c0e53edc\n'
  else
    [[ "$text_experiment" != skparagraph ]]
    printf 'text_backend=fantom\n'
  fi
  if [[ ${MIRAGE_NATIVE_PNG_EXPERIMENT:-0} == 1 ]]; then
    patch="${script_dir}/patches/fantom-native-png-experiment.patch"
    git -C "$upstream" apply --reverse --check "$patch"
    printf 'native_png_patch_sha256=%s\n' "$(sha256sum "$patch" | cut -d' ' -f1)"
  fi
  printf 'native_runtime_requires=Ubuntu 22.04 glibc/libstdc++ and libicu70 or ABI-compatible equivalents\n'
  uname -sm
  cat /etc/os-release
  readelf -p .comment "$tester/fantom_tester"
  LD_LIBRARY_PATH="$output" ldd "$output/fantom_tester"
} > "$output/build-metadata.txt"
! grep -Fq 'not found' "$output/build-metadata.txt" || {
  cat "$output/build-metadata.txt" >&2
  exit 1
}
python3 - "$upstream" "$output/licenses" <<'PY'
from pathlib import Path, PurePosixPath
import os
import sys
import tarfile

upstream, output = map(Path, sys.argv[1:])
roots = [
    upstream / "private/react-native-fantom/build/downloads",
    upstream / "packages/react-native/ReactAndroid/build/downloads",
    upstream / "packages/react-native/ReactAndroid/hermes-engine/build/downloads",
]
if downloads := os.environ.get("REACT_NATIVE_DOWNLOADS_DIR"):
    roots.append(Path(downloads))
archives = {archive.resolve() for root in roots if root.is_dir()
            for archive in root.glob("*.tar.gz")}
for archive in sorted(archives):
    with tarfile.open(archive, "r:gz") as source:
        for member in source:
            path = PurePosixPath(member.name)
            if (not member.isfile() or path.is_absolute() or ".." in path.parts
                    or not path.name.upper().startswith(("LICENSE", "LICENCE", "COPYING",
                                                         "COPYRIGHT", "NOTICE", "OFL"))):
                continue
            destination = output / "native-dependencies" / archive.name / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.extractfile(member).read())
for name in ("dejavu-fonts-ttf", "@expo-google-fonts/noto-color-emoji"):
    package = upstream / "node_modules" / name
    for file in package.iterdir() if package.is_dir() else ():
        if file.is_file() and file.name.upper().startswith(("LICENSE", "COPYING", "OFL")):
            destination = output / "fonts" / name / file.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(file.read_bytes())
PY
(
  cd "$output"
  find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
)
