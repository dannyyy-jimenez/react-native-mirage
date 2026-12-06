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
