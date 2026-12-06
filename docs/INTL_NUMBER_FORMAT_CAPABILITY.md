# Intl.NumberFormat capability

An application module may construct a formatter while Metro evaluates it.
A host that cannot construct that formatter may fail before the corresponding
component returns a React tree. A screenshot can also contain a React error
boundary or incomplete content while the renderer still reports a capture.
Check the runtime diagnostics alongside image validity.

The synthetic `fixtures/production/intl-number-format` component logs a
structured capability record for the documented `en-US` USD control. It
distinguishes a missing API, a constructor or formatting error, and an
unexpected display value. It installs no polyfill.

Run it with the verified Release tester and a device profile in the same
network namespace used for production-fidelity validation.

```sh
MIRAGE_DEVICE_PROFILE=profiles/iphone-16-pro.json \
  scripts/render.sh /tmp/mirage-intl-capability.png fixtures/production/intl-number-format
```

A fixture-only formatting adapter can keep a local unsupported host
experiment runnable. Such an adapter needs a fixed locale and a narrow tested
contract. It carries no production claim about ICU data, other currencies,
numbering systems, rounding modes or general internationalization.

On the merged-equivalent CPU Release runtime, the synthetic 3× probe
rendered a valid framebuffer and reported `unavailable`. This observation
qualifies the tested host binary.
[Observed probe record](../artifacts/production-intl/baseline.json)
