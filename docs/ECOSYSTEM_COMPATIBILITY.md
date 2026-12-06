# Public ecosystem compatibility probes

This lane uses independently authored public fixtures and the pinned
Fantom Release runtime. The examples establish Linux geometry and
capability checks. Matched native captures and retained performance
measurements remain unmeasured for these fixtures.

## Safe-area providers

The published `react-native-safe-area-context@5.4.0` provider creates
a native View with `flex: 1` and forwards ordinary View props. The old
Mirage adapter erased an app provider when no style was supplied.
In this synthetic 160 dp row, that put the blue sibling at x=25 dp.
Restoring the provider's flex container moved the sibling to x=120 dp.
The physical top and left insets and additive padding still place both
tiles at the expected coordinates. The internal profile context stays
layout-neutral. The independent viewport regression and both density
checks passed.

Mirage seeds fixed inset and frame values from the profile, explicit
initial metrics, or the parent context. Native inset change events and
safe-area-specific percentage or logical edge parity remain outside
this probe.

[Upstream provider source](https://github.com/th3rdwave/react-native-safe-area-context/blob/v5.4.0/src/SafeAreaContext.tsx)

## Metro assets

The same fixture loads a PNG using a static require with independent
1× and 3× density variants. Fantom's existing asset registration path
selected the expected PNG at both densities. The selected color
remained identical between the baseline and candidate at 3×. This is
local Metro asset support. It leaves network and other image formats
outside the established coverage.

All three retained capture pairs repeated byte-for-byte with fast PNG
and the same runtime. The regression test also checks actual PNG color
samples at both densities.

[Probe images and provenance](../artifacts/ecosystem-compatibility)

## SVG Fabric components

A separate 24 dp synthetic SVG probe uses the exact Fabric leaf modules
from `react-native-svg@15.11.2`. It asks these modules to paint a red
square over white. The iOS and Android profiles returned the same PNG
with all 576 pixels white. The render protocol reported success and
offered no SVG coverage diagnostic. Inspection of the pinned Fabric
registry shows an unimplemented-view fallback for missing descriptors,
which can leave no visible content in Release. A PNG success should
therefore be paired with a known expected paint check for this family.

A direct host view lookup probe separately reported a missing
`RNSVGPath` view config and a render-request error despite a zero host
exit code. The raw package probe defines the coverage classification:
SVG vector painting remains unsupported.

Stage the exact pinned public dependency before entering loopback-only
capture isolation.

```sh
bash fixtures/ecosystem-svg-probe/stage.sh /tmp/mirage-svg-fixture
printf '%s\n' '{"id":"first"}' | env MIRAGE_RENDER_MODE=component \
  MIRAGE_COMPONENT_SIZE=24x24 MIRAGE_PIXEL_DENSITY=1 MIRAGE_PREVIEW_ENCODING=fast \
  scripts/render.sh --session /tmp/mirage-svg-output /tmp/mirage-svg-fixture
```

[Negative PNG evidence](../artifacts/ecosystem-compatibility/svg-unsupported.png) · [Fabric fallback source](https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactCommon/react/renderer/componentregistry/ComponentDescriptorRegistry.cpp)
