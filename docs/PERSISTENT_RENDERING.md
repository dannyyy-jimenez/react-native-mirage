# Persistent Fantom rendering

The experimental session path keeps Metro and Hermes alive for repeated
captures of a React Native fixture and device profile. Mirage uses Fantom's
warmup and native framing helpers. Each render request mounts a new Fabric
surface and captures a CPU Skia PNG.

## Local request stream

Use the [pinned Linux setup](../README.md#linux-experiment) and run the session
inside a network-isolated worker with loopback for Metro. Pass the output
directory and fixture on startup. Send one JSON object per input line.

```sh
printf '%s\n' '{"id":"first"}' '{"id":"second"}' |
  MIRAGE_PIXEL_DENSITY=3 ./scripts/render.sh --session ./results/session device
```

The session emits a `ready` line with the tester PID and startup timings,
then one response for every request, in order. A successful `rendered`
response includes the request ID, absolute PNG path, pixel size, encoded
byte count, native frame round-trip time, and host render time. An `error`
response includes the ID when valid and an error message. IDs use 1–80
ASCII letters, digits, underscores or hyphens. Each output is atomically
published as `<id>.png`. Assign distinct IDs to new output files.

Closing stdin shuts down the session. Each native frame has a
`MIRAGE_FRAME_TIMEOUT_MS` limit (30,000 ms by default). An expired frame or
failed native transport ends the session. `MIRAGE_TIMEOUT` applies to the
whole session command (180 seconds by default). Increase it for a longer
request stream.

The session accepts the same public and external fixture contracts as a
one-shot render. Module state stays live between captures. Fixtures that
mutate global state require their own reset for deterministic results.

## Update an entry file

After editing the fixture entry, send `{"type":"reload","id":"revision-2"}`.
The response is `unchanged` if its source bytes match the active revision.
Otherwise Mirage atomically restages the entry and requests the same Metro
graph while its watcher indexes the new revision. It verifies the expected
revision in the compiled bundle, then loads it in a replacement Hermes
tester. This clears the old Metro module definitions and application state
in Hermes. Metro and its cached graph stay live. A bundle or evaluation
failure leaves the previous tester available for rendering.

Reload handles the original fixture entry file, including `index.js` in an
external fixture directory. Restart the session for edits to dependencies,
assets, adapters, platform, density, font scale, or other profile settings.
The current Metro HTTP endpoint updates its graph incrementally and serializes
a complete modules-only fixture bundle. Reload requires a new native runtime.

## Reuse a pool

Launch a pool of workers for a fixed fixture and profile. Requests can be
enqueued before previous responses arrive.

```sh
printf '%s\n' '{"id":"first"}' '{"id":"second"}' |
  MIRAGE_PIXEL_DENSITY=3 ./scripts/render.sh --pool 2 ./results/pool device
```

Every worker owns a Metro server, staged fixture, and native tester process.
Workers share the immutable source checkout, transform disk cache, output
directory, and worker's user and network namespace. Keep sessions with
different trust boundaries in separate isolated jobs. The pool offers
process isolation for JavaScript state and makes no security sandbox claims.

The broker dispatches to available workers, reserves active output IDs, and
can return replies out of order. Each reply includes its zero-based input
`sequence`. Route responses by `id` for unique IDs or by `sequence` when
handling a duplicate rejection. Workers publish outputs atomically and
preserve any pre-existing file. Pools accept render requests. Restart a pool
to change a fixture or profile.

## Host timing

The [benchmark driver](../benchmarks/session.cjs) starts the session,
waits for readiness, and sends one request at a time. The host-to-PNG
interval starts immediately before the client dispatches the request and ends
when it receives the response after PNG publication. It includes request
and response transport, surface setup and teardown, raster and encode,
and filesystem publication. The runtime startup span starts at native
process launch and ends at acknowledgement of the configure frame. It
includes warmup bundle loading and evaluation and excludes Metro bundling.

The first render is captured separately. Timed requests reuse the runtime
and loaded fixture. With `MIRAGE_SESSION_PHASES=1`, device-mode responses
also expose surface preparation, synchronous React-to-mount, CPU raster
capture, PNG encoding and write, and surface teardown timings. The sync
span includes reconciliation, Fabric commit, Yoga, and mounting. Separate
native timings for those stages and pure encoding remain unmeasured.
Dynamic props, concurrent requests in one worker, and memory behavior beyond
the measured probe remain open. [Benchmark results](../BENCHMARKS.md#persistent-host-requests)

Run the protocol regression with a prepared Fantom build inside the same
network-isolated worker.

```sh
node --test tests/persistent-session.test.mjs
```
