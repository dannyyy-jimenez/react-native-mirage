# Persistent Fantom rendering

The experimental session path reuses a single Metro server and Hermes runtime
for a fixed React Native fixture and device profile. Mirage loads one Fantom
warmup bundle and one fixture delta, then sends small render frames through
the native tester's existing interactive protocol. Each frame mounts a new
Fabric surface and captures a CPU Skia PNG.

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
one-shot render. Its fixture, inputs encoded in that fixture, platform,
density, font scale and other profile settings are fixed for the lifetime
of the session. Restart the session to pick up edits or switch fixtures.
Use a separate isolated session per trust boundary. Module state stays
live between requests, so fixtures that mutate global state require
their own reset before deterministic results can be expected.

## Host timing

The [benchmark driver](../benchmarks/session.cjs) starts the session,
waits for readiness, and sends one request at a time. The host-to-PNG
interval starts immediately before the client writes the request and ends
when it receives the response after PNG publication. It includes request
and response transport, surface setup and teardown, raster and encode,
and filesystem publication. The runtime startup span starts at native
process launch and ends at acknowledgement of the configure frame. It
includes warmup bundle loading and evaluation and excludes Metro bundling.

The first render is captured separately. Timed requests reuse the runtime
and loaded fixture. Render requests currently carry an output identifier,
and the host sends an internally constructed native frame. Dynamic props,
incremental source edits, concurrent requests in one worker,
independent native paint/encode timings, and long-running memory behavior
remain open. See the [benchmark results](../BENCHMARKS.md#persistent-host-requests).

Run the protocol regression with a prepared Fantom build inside the same
network-isolated worker.

```sh
node --test tests/persistent-session.test.mjs
```
