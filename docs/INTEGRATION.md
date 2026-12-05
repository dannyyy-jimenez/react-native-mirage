# Cumulative Mirage baseline

Use the integration draft as the current benchmark target. After approval and
merge, use its merged commit on `main` and publish the benchmark run tied to
that commit. Existing PRs remain historical evidence; the combined draft is
the review and merge vehicle.

| PR | Base at review | Disposition in the integration draft |
| --- | --- | --- |
| #1 | main | Merged M0. Preserve original references and measurements. |
| #2 | M0 draft | Superseded by #5. Do not apply or merge separately. |
| #3 | M0 draft | Superseded by #6. Do not apply or merge separately. |
| #4 | M0 draft | Superseded by #7. Do not apply or merge separately. |
| #5 | main | Installable CLI, clean consumer, and runtime distribution included. |
| #6 | main | Frozen iOS and Android references, case coverage and viewer included. |
| #7 | main | Persistent protocol, incremental Metro, worker pool and measurements included. |
| #8 | main | Optional model-specific status and gesture chrome included. Transparent profiles remain the benchmark default. |
| #9 | #7 | Fast lossless persistent previews included on capable Release packages. |
| #10 | #6 | Font manifests and evidence included. Both compiled text candidates require explicit build and runtime flags. |
| #11 | #6 | Raster controls and findings included. This PR measured raster differences and made no painter changes. |
| #12 | main | Single cumulative review draft. |

The canonical public run exercises Debug and Release, hosted and retained
benchmark scenarios at 1×, 2× and 3×, the packed CLI, directly comparable
M0 fixtures, and the frozen M1 regional native suites. The M0 reference
covers the original device fixture. Later regions have a frozen M1
comparison and do not have invented M0 values. LPIPS is recomputed with
the pinned model or inherited only when decoded inputs are identical.

The default fidelity run uses transparent system chrome and the original
font policy. Use `--profile ios.iphone16Pro` or `--profile android.reference15`
for modeled chrome. For an isolated typography build, set
`MIRAGE_NATIVE_TEXT_EXPERIMENT=platform` or `baseline` in a separate clean
checkout. Then set `MIRAGE_TEST_TEXT_POLICY=1` or
`MIRAGE_TEST_CENTER_FULL_FONT_METRICS=1`, respectively. Official distribution
and canonical benchmark runs leave both guards off.

Run private fixtures separately in an isolated Linux worker using the exact
public runtime artifact and integrated checkout. Keep fixture materials,
measurements and screenshots in private storage.
