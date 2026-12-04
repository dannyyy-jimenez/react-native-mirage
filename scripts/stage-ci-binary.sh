#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$(realpath "$0")")/fantom.env"
[[ $# -eq 1 ]] || { echo 'Usage: scripts/stage-ci-binary.sh FANTOM_CI_ARCHIVE.zip' >&2; exit 2; }
upstream=$(realpath -m "${MIRAGE_RN_ROOT:-.build/react-native}")
[[ $(uname -sm) == 'Linux x86_64' ]] || { echo 'The upstream artifact requires Linux x86-64.' >&2; exit 1; }
[[ $(git -C "$upstream" rev-parse HEAD) == "$FANTOM_REVISION" ]] || { echo 'Unexpected Fantom revision.' >&2; exit 1; }
archive=$(realpath -- "$1")
actual=$(sha256sum -- "$archive")
[[ ${actual%% *} == "$FANTOM_CI_ARTIFACT_SHA256" ]] || { echo 'Unexpected Fantom artifact checksum.' >&2; exit 1; }
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
unzip -qj "$archive" fantom_tester libhermesvm.so ReactCommon/jsi/libjsi.so -d "$stage"
tester="$upstream/private/react-native-fantom/build/tester"
install -d "$tester"
install -m 755 "$stage"/{fantom_tester,libhermesvm.so,libjsi.so} "$tester"
