#!/usr/bin/env bash
set -euo pipefail
[[ $# -eq 0 || ( $# -eq 1 && $1 == --deps-only ) ]] || {
  echo 'Usage: scripts/build-linux.sh [--deps-only]' >&2
  exit 2
}
source "$(dirname "$(realpath "$0")")/fantom.env"
[[ $(uname -s) == Linux ]] || { echo 'Linux is required.' >&2; exit 1; }
upstream=$(realpath -m "${MIRAGE_RN_ROOT:-.build/react-native}")
if [[ ! -e "$upstream/.git" ]]; then
  git init "$upstream"
  git -C "$upstream" remote add origin https://github.com/react/react-native.git
  git -C "$upstream" fetch --depth 1 origin "$FANTOM_REVISION"
  git -C "$upstream" checkout --detach FETCH_HEAD
fi
cd "$upstream"
[[ $(git rev-parse HEAD) == "$FANTOM_REVISION" ]] || { echo 'Unexpected Fantom revision.' >&2; exit 1; }
export LC_ALL=C.UTF-8 TZ=UTC
# The REPL executes source bundles on Hermes. Gradle builds the pinned host VM
# separately. Skip the upstream preinstall hook that selects a floating npm tag.
corepack yarn install --ignore-scripts --frozen-lockfile --non-interactive
[[ ${1:-} != --deps-only ]] || exit 0

export CC=clang-14 CXX=clang++-14 CMAKE_VERSION="$FANTOM_CMAKE_VERSION"
export JAVA_TOOL_OPTIONS="${JAVA_TOOL_OPTIONS:+$JAVA_TOOL_OPTIONS }-XX:ActiveProcessorCount=${MIRAGE_BUILD_JOBS:-4}"
compiler_version=$("$CC" --version)
[[ "$compiler_version" == *'clang version 14.0.0'* ]] || {
  echo "Expected Clang 14.0.0 (found $compiler_version)." >&2
  exit 1
}
printf '%s\n' "$compiler_version"
# ReactAndroid's codegen task invokes a yarn executable.
if ! command -v yarn >/dev/null; then
  shims=$(mktemp -d)
  trap 'rm -rf -- "$shims"' EXIT
  corepack enable --install-directory "$shims" yarn
  export PATH="$shims:$PATH"
fi
./gradlew --no-daemon :private:react-native-fantom:buildFantomTester
install -m 755 packages/react-native/ReactAndroid/hermes-engine/build/hermes/lib/libhermesvm.so \
  private/react-native-fantom/build/tester/libhermesvm.so
install -m 755 private/react-native-fantom/build/tester/ReactCommon/jsi/libjsi.so \
  private/react-native-fantom/build/tester/libjsi.so
