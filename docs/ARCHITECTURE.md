# Architecture (proposed)

## Pipeline
Component fixture + providers -> Metro bundle/assets -> Hermes/JSI -> React/Fabric -> Yoga + text measurement -> mounting transactions -> CPU Skia -> PNG + layout metadata + diagnostics.

Fantom is the candidate runtime, not yet a validated standalone dependency. Inspect its actual screenshot implementation and build graph before deciding how to package it. Prefer pinned upstream source plus minimal patches over a divergent fork.

## Boundaries
- Runtime: JS execution, native module registration, scheduling and lifecycle.
- Layout: production Fabric/Yoga; platform measurement adapters must participate before final layout.
- Rasterization: deterministic offscreen CPU rendering; no display server.
- Platform adapters: platform resolution, fonts, text measurement, pixel rounding, image and view semantics.
- Fixtures: explicit props, providers, assets, viewport, density, locale, theme and clock.
- Diagnostics: unsupported properties/modules, approximations, missing assets and render errors.
- Benchmarks: independent runner and reference comparison; no dependency on private code in public CI.

## Determinism and isolation
Pin runtime, toolchain, fonts, assets, locale, density, random seeds and time. Control asynchronous work and animation frames. Isolate untrusted component code in constrained jobs without secrets or network access by default. Define a settled-render contract; timeouts are errors, not successful screenshots.

## Open questions
Standalone build feasibility; RN version compatibility; external Metro resolution; native module shims; screenshot export; iOS text parity; dependency redistribution. Resolve through experiments, not speculative abstractions.

No iOS pixel parity is claimed. Native reference capture is separate from Linux execution.
