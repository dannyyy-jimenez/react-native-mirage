# Selective paragraph dispatch

## Hypotheses

The default backend is still more faithful on the frozen system-style
suite. SkParagraph improves registered-font shaping, cluster handling and
bidirectional layout on the fixed multilingual specimens. A whole-paragraph
decision can keep Fabric measurement and painting on the same implementation
while avoiding a global backend replacement.

- **H** sends explicit right-to-left layout, script-sensitive text, marks
  and grapheme controls to SkParagraph. Western scripts with ordinary
  punctuation stay on the established path. The predicate uses upstream
  ICU properties and rejects malformed UTF-8 from the simple-text class.
- **H2** additionally sends paragraphs requesting a family name found in
  Fantom's font registry to SkParagraph. A system alias with no registered
  face stays on the established path. This separates an explicitly available
  font from the platform's implicit default metrics.

Both modes require `MIRAGE_TEST_SKPARAGRAPH=1`. Set
`MIRAGE_TEST_SKPARAGRAPH_ROUTE=complex` for H or
`MIRAGE_TEST_SKPARAGRAPH_ROUTE=complex-or-explicit-font` for H2. An unset
route retains the original all-paragraph policy when SkParagraph is enabled.
Both modes preserve existing unsupported-feature fallbacks. Diagnostics
report use of the simple-text and explicit-registered-font routes without
including specimen text or font paths.

Routing is evaluated against the whole attributed paragraph and is
independent of the constraint width. A per-run shaper graft is another
option, but fallback, bidi ordering and line breaks cross style-run
boundaries. Mixing legacy measurements with a shaped paint run can make
width and cluster information disagree. None of the present variants does
that. Runtime font registration is expected to settle before a frame's
measure and paint passes.

## Evidence before native runtime validation

The extracted C++ router compiled with `-Werror` against ICU 70.1.
Thirteen Unicode inputs and fifteen registered-family, route and explicit
direction checks passed. The harness only substitutes the Fabric containers
and registry. The Fantom implementation still needs the source build.

The table reconciles existing A and C0 measurements. It does not contain
hybrid-rendered images. The frozen replay takes A for measured crops because
the only non-Western case in frozen JSX is historically unsupported RTL.
That unsupported case stays in the frozen denominator. The multilingual
replay selects each archived crop's score using its unchanged native
logical line text and the fixture's specified registered family. Independent
fixed-position crops make this a useful screen for the hypotheses, though
it cannot establish that routing preserves the complete layout. The
original report retains all native, A and C0 images.

| Frozen suite | A SSIM | C0 SSIM | H replay | H2 replay |
| --- | ---: | ---: | ---: | ---: |
| iOS | 0.94269 | 0.93156 | 0.94269 | 0.94269 |
| Android | 0.91694 | 0.91207 | 0.91694 | 0.91694 |

| Multilingual cohort | A SSIM | C0 SSIM | H replay | H2 replay |
| --- | ---: | ---: | ---: | ---: |
| iOS | 0.85450 | 0.96082 | 0.93242 | 0.96082 |
| Android | 0.84935 | 0.88168 | 0.87570 | 0.88168 |

Both replay routes retain C0's exact line arrays in the multilingual
cohort at 10/10 on iOS and 9/10 on Android. H sacrifices Western iOS
improvements on the registered controls, including the archived plain
holdout. The same plain text route stays useful for applications relying
on implicit platform fonts. H2 is the stronger experiment to benchmark
against A and C0, including its interaction with new paragraph metrics.
Before any default decision, check actual frozen pixels, explicit font
behavior on both platforms, reserved specimens, text controls and retained
latency on the same runner. No runtime speed or baseline-alignment gain
is inferred from the replay.

Reproduce the native route unit and score replay with the SHA-256-verified
compact artifact and matching ICU 70 headers and library.

```sh
python3 benchmarks/typography/route_counterfactual.py skparagraph-summary.zip \
  --icu-headers /path/to/icu-70/include \
  --icu-library /path/to/libicuuc.so.70 \
  --output route-counterfactual.json
```

[Original images and report](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47560139776/artifacts/15949279405) · [Compact score archive](https://github.com/dannyyy-jimenez/react-native-mirage/actions/runs/47560139776/artifacts/15949334304) · [Replay data](../artifacts/typography/research-hybrid/route-counterfactual.json)
