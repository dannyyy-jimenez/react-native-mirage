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
  Debug and Release persistent performance reports, and comparison diagnostics.
  An explicit dispatch can reuse a prior run's Debug and Release artifacts,
  after verifying their manifests, pinned React Native revision and build modes.
  Private suites run separately in authorized storage.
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
# Validate with the recorded clean builds when native inputs are unchanged.
gh workflow run validate.yml --ref main -f runtime_run_id=47118815099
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

The clean builds ran on standard Ubuntu 22.04 x86-64 with Ubuntu Clang
14.0.0 and GCC 11.4.0 headers. GitHub reported cache misses for the native
packages. The compile interval includes the checkout, JavaScript
dependency setup and Gradle build. The disk samples cover the filesystem
that hosts the source checkout.

| Configuration | Compile step | Disk samples | Peak used | Minimum free |
| --- | ---: | ---: | ---: | ---: |
| Debug | 27m 20s | 165 | 62.04 GiB | 83.14 GiB |
| Release | 28m 29s | 172 | 61.21 GiB | 83.96 GiB |

Both artifacts verified the executable, shared libraries, metadata and
notices against SHA-256 manifests. The downloads below are workflow
artifacts. The versioned GitHub Release workflow stages a draft when
dispatched with a version tag.
[Clean run](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47118815099)
· [Debug](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47118815099/artifacts/15731008551)
· [Release](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47118815099/artifacts/15732425534)
