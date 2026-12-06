# Static TextInput prototype

The [same-binary public form controls](PRODUCTION_TYPOGRAPHY.md) showed two
separate rendering defects. On Android, requested top, center, and bottom
alignment all paint at the same multiline offset. On both profiles, Fantom
uses the original value to measure secure fields and draws bullet glyphs into
the resulting box. Two equal-count synthetic secure values therefore
produced different widths and one visibly clipped five bullets.

The [experimental patch](../experiments/typography/static-text-input.patch)
moves the existing static preview text selection into a single helper used
by paint. With `MIRAGE_TEST_STATIC_TEXT_INPUT=1`, Yoga measurement also uses
that text, and Android painting honors explicit top, center, and bottom
alignment. Without the flag, the original measurement and alignment
policies apply. This experiment retains the existing TextInput fallback
outside SkParagraph.

The patch applies after the integrated SkParagraph patch stack at
`d15e32c`. The shared text selection helper compiled and passed five
standalone C++ checks. The full Fantom runtime was not rebuilt for this
prototype, so its image fidelity, determinism and execution cost remain
unmeasured. Test it with the existing fixture and a separate native
reference before enabling the flag in any default preview.

The helper retains Fantom's current code-point masking. Static preview
behavior does not validate real secure entry, placeholder styling defaults,
editing, caret placement, keyboard behavior, or selection.
