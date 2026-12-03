# Production fixture coverage

Discovery identified 15 candidate fixtures per application. Each suite reserves three holdouts. Coverage includes primitives, composed components, cards, forms, lists, complex layouts, loading and error states, and typography. Fixture definitions, adapters, source paths, assets and production-derived captures belong in the authorized external workspace.

| Suite | Pinned source | React Native | React | Expo | Metro |
| --- | --- | --- | --- | --- | --- |
| Tickets Four Mobile | [563dec81](https://github.com/dannyyy-jimenez/ticketsfour-app/commit/563dec81edb56d6790aa388341633e722986b899) | 0.79.6 | 19.0.0 | 53.0.22 | 0.82.5 |
| La Bodega Customers | [6e923b7c](https://github.com/La-Bodega-Ltd/la-bodega-customers/commit/6e923b7c2731081afabef105f7d2f9085d152443) | 0.73.4 | 18.2.0 | 50.0.14 | 0.80.8 |
| La Bodega App | [83a3d680](https://github.com/La-Bodega-Ltd/la-bodega-app/commit/83a3d680b862e211b139f72a6c3fc60d7f0eac1e) | 0.74.5 | 18.2.0 | 51.0.38 | 0.80.12 |

The first private fixture uses original app code and styles from a pinned revision, synthetic inputs, and a theme hook adapter. The fixture's optional link and image branches fail explicitly if exercised. Source was verified against the pinned Git blobs. The first fixture rendered successfully into a PNG on Linux using the pinned
Fantom binary. Two fresh Debian invocations and a network-disabled Ubuntu
container produced identical PNG bytes. Detailed inventory, captures and
performance are retained in the authorized private workspace.

## SDK 53 and Fabric

Tickets Four Mobile's pinned `main` and La Bodega Customers' pinned SDK 53
branch both resolve React Native 0.79.6, React 19.0.0 and Metro 0.82.5. The
Customers branch resolves Expo 53.0.17. Its branch name is `feature/51-sdk`.
The `main` snapshot above remains the inventory baseline for Customers.
[Customers SDK 53 pin](https://github.com/La-Bodega-Ltd/la-bodega-customers/commit/37eb3a08d51e02332c68198629d5fa47254f641b)

Expo SDK 53 enables the New Architecture by default. The two SDK 53
revisions have no tracked native project directories and their app config
and EAS profiles contain no New Architecture opt-out. This establishes the
expected Expo prebuild configuration. Device builds and deployed binaries
remain unverified. [Expo SDK 53 New Architecture guide](https://github.com/expo/expo/blob/sdk-53/docs/pages/guides/new-architecture.mdx) · [Android template](https://github.com/expo/expo/blob/sdk-53/templates/expo-template-bare-minimum/android/gradle.properties) · [iOS Podfile template](https://github.com/expo/expo/blob/sdk-53/templates/expo-template-bare-minimum/ios/Podfile)

A second production fixture uses the unchanged Customers layout component
and its styles from the SDK 53 branch, with synthetic children and fail-on-use
adapters for unused imports. The Linux Fantom capture succeeded after the entry
verified that `nativeFabricUIManager.createNode` was present. A separate probe
recorded nine mounting operations from the fixture's surface and produced the
same PNG bytes. Both fixtures run original source against the pinned Fantom
runtime and are scoped to supported core React Native views. The source app
dependency versions are recorded independently from the renderer's runtime
version.

The accessible La Bodega App branch listing exposed only `main` at the
React Native 0.74.5 revision above. No SDK 53 upgrade branch was available
there. Its inventory remains historical and it is ineligible for the
React Native 0.76+ benchmark suite. La Bodega Customers' SDK 53 branch is
a separate verified candidate.
