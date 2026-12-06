#!/usr/bin/env bash
set -euo pipefail
configuration=Debug
deps_only=false
while (( $# )); do
  case "$1" in
    --configuration)
      configuration=${2:-}
      [[ "$configuration" == Debug || "$configuration" == Release ]] || {
        echo 'Expected Debug or Release after --configuration.' >&2; exit 2
      }
      shift
      ;;
    --deps-only) deps_only=true ;;
    *) echo 'Usage: scripts/build-linux.sh [--configuration Debug|Release] [--deps-only]' >&2; exit 2 ;;
  esac
  shift
done
script_dir=$(dirname "$(realpath "$0")")
source "$script_dir/fantom.env"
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
[[ "$deps_only" == false ]] || exit 0

apply_fantom_patch() {
  local patch="$1"
  if git apply --check "$patch"; then
    git apply "$patch"
  elif ! git apply --reverse --check "$patch"; then
    printf 'Fantom patch %s does not match the pinned checkout.\n' "$(basename "$patch")" >&2
    exit 1
  fi
}
text_experiment="${MIRAGE_NATIVE_TEXT_EXPERIMENT:-off}"
build_patch="$script_dir/patches/fantom-skparagraph-build.patch"
text_patches="$script_dir/../experiments/typography"
backend_patch="$text_patches/skparagraph-backend.patch"
if git apply --reverse --check --quiet "$build_patch"; then
  [[ "$text_experiment" == skparagraph ]] || {
    echo 'Use a checkout without the SkParagraph patches for this build.' >&2
    exit 1
  }
else
  apply_fantom_patch "$script_dir/patches/fantom-build-type.patch"
fi
# The backend is layered on top of the font and policy patches.
if [[ ! -f "$backend_patch" ]] || ! git apply --reverse --check --quiet "$backend_patch"; then
  apply_fantom_patch "$script_dir/patches/fantom-custom-font-weight.patch"
fi
if [[ ${MIRAGE_NATIVE_PNG_EXPERIMENT:-0} == 1 ]]; then
  apply_fantom_patch "$script_dir/patches/fantom-native-png-experiment.patch"
elif git apply --reverse --check --quiet "$script_dir/patches/fantom-native-png-experiment.patch"; then
  echo 'Use an unpatched React Native checkout for the default build.' >&2
  exit 1
fi
case "$text_experiment" in
  off) ;;
  platform) apply_fantom_patch "$text_patches/platform-text-policy.patch" ;;
  baseline) apply_fantom_patch "$text_patches/ios-baseline.patch" ;;
  skparagraph)
    apply_fantom_patch "$build_patch"
    if ! git apply --reverse --check --quiet "$backend_patch"; then
      apply_fantom_patch "$text_patches/platform-text-policy.patch"
      apply_fantom_patch "$backend_patch"
    fi
    apply_fantom_patch "$script_dir/../experiments/effects/raster-policy.patch" ;;
  *) echo 'Expected off, platform, baseline, or skparagraph for MIRAGE_NATIVE_TEXT_EXPERIMENT.' >&2
     exit 2 ;;
esac
export MIRAGE_FANTOM_BUILD_TYPE="$configuration"
export MIRAGE_BUILD_JOBS=${MIRAGE_BUILD_JOBS:-4}
[[ "$MIRAGE_BUILD_JOBS" =~ ^[1-9][0-9]*$ ]] || {
  echo 'MIRAGE_BUILD_JOBS must be a positive integer.' >&2; exit 2
}

export CC=clang-14 CXX=clang++-14 CMAKE_VERSION="$FANTOM_CMAKE_VERSION"
export JAVA_TOOL_OPTIONS="${JAVA_TOOL_OPTIONS:+$JAVA_TOOL_OPTIONS }-XX:ActiveProcessorCount=${MIRAGE_BUILD_JOBS}"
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
./gradlew --no-daemon --max-workers="${MIRAGE_BUILD_JOBS}" \
  -Preact.internal.useHermesNightly=false :private:react-native-fantom:buildFantomTester
tester=private/react-native-fantom/build/tester
grep -Fxq "CMAKE_BUILD_TYPE:STRING=$configuration" "$tester/CMakeCache.txt"
if [[ "$text_experiment" == skparagraph ]]; then
  grep -Eiq '^MIRAGE_ENABLE_SKPARAGRAPH:BOOL=(true|on|1)$' "$tester/CMakeCache.txt"
fi
install -m 755 packages/react-native/ReactAndroid/hermes-engine/build/hermes/lib/libhermesvm.so \
  private/react-native-fantom/build/tester/libhermesvm.so
install -m 755 private/react-native-fantom/build/tester/ReactCommon/jsi/libjsi.so \
  private/react-native-fantom/build/tester/libjsi.so
