#!/usr/bin/env bash
set -euo pipefail
out=$1
mkdir -p "$out"
node - "$out/config.json" <<'NODE'
const fs = require('node:fs');
const scenarios = [1, 3].flatMap(density => [0, 1].map(candidate => ({
  name: `same-font iOS ${density}x, candidate ${candidate ? 'on' : 'off'}`,
  argv: [
    'env', 'MIRAGE_RENDER_MODE=device', `MIRAGE_PIXEL_DENSITY=${density}`,
    'MIRAGE_FLUSH_NATIVE_EVENTS=1', 'MIRAGE_WARM_RENDERS=21',
    `MIRAGE_TEST_CENTER_FULL_FONT_METRICS=${candidate}`,
    './scripts/render.sh', '{output}', 'fixtures/typography',
  ],
  samples: 5,
  concurrency: 1,
  timeoutMs: 240000,
  expectedOutput: 'png',
  expectedPngSize: [402 * density, 874 * density],
  cacheState: 'warm',
  cacheDetails: 'Five independent Fantom processes, each with one untimed render and twenty timed retained captures. Metro disk caches persist. Variant runs are sequential.',
  buildConfiguration: 'Same experimental Ubuntu 22.04 Debug Fantom tester, only baseline guard differs',
  requiredPhases: ['warm_end_to_end'],
})));
fs.writeFileSync(process.argv[2], JSON.stringify({scenarios}, null, 2) + '\n');
NODE
node benchmarks/run.mjs "$out/config.json" "$out/results.json"
