# Latin typography and static text input controls

This synthetic sheet exercises a form heading and common static text fields
without app source or assets. It uses the integrated `d15e32c` configuration,
its checksummed Linux Release binary, fast PNG, registered OFL Inter and Roboto
faces, and the existing iOS and Android profiles at 3×. Each mode and profile
produced byte-identical repeat PNGs. Linux results matched across the two
profiles within each tested mode, so the full-resolution archive contains
one frame per mode. Paired images use crops of actual renders without scaling.

[Default 1206 × 2622 PNG](../artifacts/typography/production-latin/default-3x.png)
· [Selective 1206 × 2622 PNG](../artifacts/typography/production-latin/selective-3x.png)
· [Android visual comparison](../artifacts/typography/production-latin/android-control.png)
· [Callback and pixel evidence](../artifacts/typography/production-latin/summary.json)

## Font controls

The implicit system family kept the same three lines and callback widths across
the default and selective modes. The two registered faces each kept the same
two line breaks but changed advance measurements. The 600-weight heading
paint also changed visibly for both faces. These are registered variable font
files at their default axes. The experiment neither resolves native variable font
axes nor confirms a match for native weight 600.

| Heading face | Heading lines, default → selective | First line, default → selective |
| --- | ---: | ---: |
| Implicit system family | 3 → 3 | 69.02 → 69.02 dp |
| Inter | 2 → 2 | 114.09 → 109.11 dp |
| Roboto | 2 → 2 | 108.26 → 103.25 dp |

This sheet has no native reference and no timing samples. It shows why
changing the system font or promoting selective dispatch broadly requires
three checks. Keep unqualified content stable, compare qualified content to
matched native screenshots, and confirm that measured advances and explicit
weights do not shift production layouts. Use actual licensed application
fonts whenever available. Inter and Roboto are useful controls here and
have no demonstrated equivalence to either native system font.

[Licensed font source pins](../artifacts/typography/open-fonts/source-pin.json)
· [Registered font constraints](SKPARAGRAPH.md)

## Static TextInput

All six regular placeholder and entered-value crops were pixel-identical
across the two renderer modes. The selective mode emitted the existing
`text-input` legacy fallback. In both modes the implicit-family entered
value painted “Emma” from “Emma Brooks” in a fixed 116 dp field.
The registered faces fit both words in the same width. This is observed
Fantom behavior. Native single-line clipping or scrolling was unmeasured.

Android multiline fields requested top, center, and bottom vertical
alignment. All three painted the same ink box beginning 20 px below the
field's top. Props reach Fantom, but the static painter currently only
distinguishes multiline top from single-line center. Android's native
adapter has independent explicit alignment behavior.

Two auto-width secure fields containing eight synthetic code points measured
53 and 160 dp. The explicit eight-bullet control measured 99 dp. The narrow
secure field painted only three bullet groups, while the wider field and
explicit control each painted eight. Fantom currently measures the original
value and paints a bullet representation separately. This is a measurable
static preview mismatch. It says nothing about editing, selection, caret,
keyboard, or native secure-field behavior.

[Android alignment configuration](https://github.com/facebook/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/packages/react-native/ReactAndroid/src/main/java/com/facebook/react/views/textinput/ReactTextInputManager.kt)
· [Fantom measurement stub](https://github.com/facebook/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/stubs/FantomTextInput.h)
· [Fantom painting stub](https://github.com/facebook/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/tester/src/render/ImageRenderer.cpp)

## Reproduce

Stage the two public font files and their OFL notices from the recorded Google
Fonts pin. Create a version 1 font manifest with the embedded family names
Inter and Roboto and the font SHA-256 values in the evidence. No proprietary
fonts are required. Execute the capture inside a loopback-only namespace,
with `MIRAGE_RUNTIME_ROOT` identifying the verified Release package for
artifact 15957329031 and `MIRAGE_RN_ROOT` the pinned Fantom tree.

```sh
benchmarks/typography/capture_production_latin.sh "$manifest" "$captures"
python3 benchmarks/typography/production_latin_report.py "$captures" "$report"
```

[Verified Release artifact](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47576366939/artifacts/15957329031)
