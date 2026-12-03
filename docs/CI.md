# Linux runtime CI

The GitHub Actions runtime build targets Linux x86-64 on the standard Ubuntu
22.04 runner. It compiles the pinned upstream code and the checked-in build
adjustments. The runtime artifact contains the Fantom executable, Hermes and
JSI shared libraries, a build record, and SHA-256 checksums.

## Build and validate

- **Build Fantom runtime** supports Debug, Release, or both. Select the clean
  input for a source build that bypasses the CI native output cache. Cache keys
  include the pinned source and build inputs, compiler, architecture and
  configuration. A cache hit stages the native binaries for downstream jobs.
- **Validate** runs for PRs targeting main and uses the reusable runtime build.
  It uploads the public synthetic renders, viewport and determinism checks,
  benchmark data, and comparison diagnostics. Private suites run separately
  in authorized storage.
- **Prepare Linux runtime release** is dispatched from main with an existing
  version tag on main. It verifies the tag, reuses the Release build, verifies
  checksums, and stages a versioned archive in a draft GitHub release.
  Review the upstream notices, linked-library requirements, and validation
  results before publishing the draft.

Once the workflows are available on the default branch, a maintainer
can request an uncached build or stage assets for an existing version tag.

```sh
gh workflow run build-runtime.yml --ref main -f configuration=both -f clean=true
gh workflow run release.yml --ref main -f version=v0.1.0
```

The source workflows pin the Android command-line tools and install only the
required platform, Build Tools, NDK and CMake into a job-specific SDK
directory. The compiler step samples disk usage every ten seconds. The
diagnostics artifact retains those samples and available native build logs.

The precompiled archive supplies the native runtime. The renderer still uses
the matching React Native checkout and locked Metro dependencies. The release
workflow does not change compatibility claims.

## Build evidence

Use the recorded GitHub Actions run, configuration, cache state, compiler
metadata, disk report, and artifact checksum when reviewing build success.
A successful render with a previous CI binary establishes runtime behavior.
A clean build of the pinned sources is tracked separately.
