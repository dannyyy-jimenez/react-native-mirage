# Independent FreeType and RAQM control

Can a second CPU text stack reproduce the frozen Expo specimens with the same licensed fonts? If accurate glyphs still require platform geometry, Mirage can focus on measurement policy while keeping the existing Fabric and Skia pipeline.

The probe shapes and paints through Pillow with RAQM, using FreeType, HarfBuzz and FriBidi. It uses the repository's ICU probe to obtain line-break candidates and grapheme-safe emergency breaks, then greedily fits independently shaped strings. It takes explicit font and direction settings from the fixed single-style fixture subset. Its three independent variants differ only in vertical placement: rounded FreeType metrics, OpenType `hhea` ascent plus descent with half-leading from the font line gap, and the same span without line gap. Two diagnostic oracle variants instead read the frozen native line callbacks to provide line breaks and baselines, or full per-line positioning. The oracle results cannot enter renderer acceptance scores.

No React Native component executes in the independent RAQM path. The current SkParagraph comparison comes from the existing actual React Native captures. This is a narrow diagnostic with six fixed public text crops for each platform. The four other manifest cases, including the two attributed holdouts, are explicitly unsupported by the probe. No benchmark denominators or reference images changed. The probes compare equal-sized original crops at 3× without alignment or image resizing. The contact sheets add labels between the crops.

The probe checks the fixture JS and manifest, native PNG and callback logs, and every font SHA-256 against the frozen native provenance. Actual host versions were Pillow 13.0.0, FontTools 4.61.1, NumPy 2.3.5, RAQM 0.11.0, FreeType 2.14.3, HarfBuzz 14.5.0, FriBidi 1.0.16 and ICU 76.1. These libraries serve only the probe. The runtime dependencies and font files are unchanged.

| Full six-case crop mean SSIM | iOS | Android |
| --- | ---: | ---: |
| Current Mirage SkParagraph | 0.95128 | 0.89301 |
| RAQM and rounded FreeType metrics | 0.98119 | 0.90351 |
| RAQM and hhea span with line gap | 0.95787 | 0.88973 |
| RAQM and hhea span without line gap | 0.98461 | 0.91835 |
| RAQM with native breaks and baselines, diagnostic | 0.98461 | 0.97991 |
| RAQM with native breaks and full positions, diagnostic | 0.96259 | 0.97927 |

- **Japanese line height.** Dropping only the hhea line gap increased Japanese SSIM from 0.79730 to 0.95773 on iOS and 0.79830 to 0.97001 on Android at identical line breaks. M PLUS 1p has a 90-unit hhea line gap at 1,000 UPM. The no-gap step is 27.90 dp at 20 dp font size. It reproduces all three iOS callback baselines exactly and stays within 0.30 dp on Android. With Android's frozen callback baselines, the same raster reaches 0.99857.
- **Android DejaVu.** Hhea alone leaves the first baselines about 6.10 dp above Android for Latin ligatures, combining marks and Arabic. The native break and baseline diagnostic shows that better geometry could improve those pixels without replacing rasterization. The independent variants match only five of six Android line arrays. For Hebrew, RAQM's unwrapped advance is 151.16 dp against the 150 dp crop width. Android fits the line and reports 145.67 dp. A line-gap correction cannot explain that width difference.
- **Independent failed variant.** Directly substituting every native callback X worked poorly for iOS RTL. Arabic dropped from 0.98983 to 0.92072 and Hebrew from 0.99562 to 0.93257 relative to the native-break-and-baseline variant with RAQM right-edge alignment. Callback bounds may account for whitespace that the raster step trims. Do not use these callback values unconditionally as glyph origins.
- **Determinism and scope.** Each crop repeated identically in process. Two independent commands produced byte-identical raw JSON and contact sheets. Host-to-PNG performance, LPIPS, fallback, variable spans, attachments, and Fabric effects remain unmeasured by this probe. ICU candidate enumeration repeatedly reshapes substrings and is not proposed as a production wrapper.

Test dropping hhea line gap as a scoped upstream paragraph metrics policy, using Skia and the unchanged acceptance matrix. Keep platform padding and Android Hebrew width as separate hypotheses. The six-case evidence does not support replacing the whole text stack or adding RAQM as a runtime dependency.

Run with the three checksum-verified fonts staged into a directory.

```sh
python3 benchmarks/typography/raqm_probe.py --fonts <font-directory> --output <report-directory>
```

[Raw per-crop evidence](../../artifacts/typography/research-raqm/raw.json) · [iOS comparison sheet](../../artifacts/typography/research-raqm/ios-crop-comparison.png) · [Android comparison sheet](../../artifacts/typography/research-raqm/android-crop-comparison.png) · [RAQM](https://github.com/HOST-Oman/libraqm)
