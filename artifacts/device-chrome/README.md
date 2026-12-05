# Modeled chrome capture

Both Mirage PNGs are original 1206 × 2622 captures. The comparison images show
the top and bottom strips at half size. Native frames and the structure sheet
fixture come from [the M1-B fidelity branch at 85e4f7b](https://github.com/dannyyy-jimenez/react-native-mirage/tree/85e4f7b7e5a1458bb21e0373809d2d48d1a6a06b).
For reproduction, stage its `Sheet.js`, `suite.json`, and `asset.js` in a fixture
directory and export the sheet from `index.js`. Render that fixture with each
preset in [Device Profiles](../../DEVICE_PROFILES.md).

Mean absolute RGB channel error on a 0–255 scale against the corresponding
native reference, including app background in the chrome strips:

| Region | Transparent Mirage | Modeled Mirage |
| --- | ---: | ---: |
| iOS top 62 dp | 7.508 | 1.358 |
| iOS bottom 34 dp | 0.000 | 0.000 |
| Android top 24 dp | 6.026 | 4.456 |
| Android bottom 24 dp | 6.588 | 3.385 |

App pixels between those bands matched the transparent baseline exactly for
both captures. Separate Mirage renders matched PNG bytes. Native Android and
Mirage used different clock values. The historical fidelity dataset remains
unchanged.

The [iOS clock and Wi-Fi crops](ios-clock-wifi-comparison.png) compare the
native reference, the initial model, and the revised model. Mean absolute
RGB channel error fell from 46.74 to 18.05 for the clock and from
42.46 to 14.95 for Wi-Fi.

The [Wi-Fi and battery crops](ios-wifi-battery-comparison.png) show the next
latest revision. Mean absolute RGB error fell from 11.66 to 2.35 for Wi-Fi
and from 0.98 to 0.68 for the full-battery glyph. The clock pixels stayed identical.
