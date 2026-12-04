# Production fixture coverage

Discovery identified 45 candidate fixtures across three applications, with
nine held back from development. Coverage includes primitives, composed
components, cards, forms, lists, complex layouts, loading and error states,
and typography. The fixture inventory, pinned revisions, dependency graphs,
adapters, source, assets, captures and identifying performance results stay
in the authorized private workspace.

Two unchanged components from eligible React Native 0.79 source suites
rendered into PNGs on Linux with the pinned Fantom runtime. The fixtures
provided synthetic inputs and explicit adapters for the imports they
needed. Other imported features failed explicitly if used. The source files
matched their pinned Git blobs. Independent Debian captures and an Ubuntu
capture with networking disabled produced identical PNG bytes for one
fixture.

## Runtime evidence

The eligible source suites use Expo SDK 53. Their checked-in build settings
preserve the SDK's default New Architecture configuration. Fantom's runtime
version is pinned separately from the source suites. The captures verified
the live Fabric UIManager binding, and one probe recorded nine mounting
operations before producing a byte-identical screenshot. Native builds of the
private apps and native fidelity for the private captures remain unmeasured.
[Expo SDK 53 New Architecture guide](https://github.com/expo/expo/blob/sdk-53/docs/pages/guides/new-architecture.mdx)

The public test fixtures use synthetic inputs and independent source. For
the external fixture contract, see [Linux experiment](README.md#linux-experiment).
