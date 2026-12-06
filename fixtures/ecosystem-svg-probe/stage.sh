#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
if [[ $# != 1 ]]; then
  printf 'Usage: %s OUTPUT_FIXTURE_DIRECTORY\n' "$0" >&2
  exit 2
fi
fixture=$1
archive=$(mktemp)
trap 'rm -f -- "$archive"' EXIT
curl --fail --silent --show-error --location \
  https://registry.npmjs.org/react-native-svg/-/react-native-svg-15.11.2.tgz -o "$archive"
printf '%s  %s\n' '710102bf24130023335220598db8a415a23628eb84143bb92eddb2596531f4c1' "$archive" \
  | sha256sum --check --status
mkdir -p -- "$fixture"
tar -xzf "$archive" -C "$fixture" package/src/fabric package/src/lib/extract/types.ts
cp -- "$(dirname "$0")/index.js" "$fixture/index.js"
