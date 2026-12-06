// SPDX-License-Identifier: MIT

const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const {spawnSession} = require('../runtime/session-client.cjs');

const startupPhases = {
  metroStartupMs: 'metro_server_startup',
  warmupBundleMs: 'metro_warmup_bundle',
  runtimeStartupMs: 'runtime_initialization',
  fixtureBundleMs: 'metro_fixture_bundle',
  fixtureLoadMs: 'session_fixture_load',
};

function record(phase, durationMs) {
  if (!Number.isFinite(durationMs) || durationMs < 0) {
    throw new Error(`Invalid duration for ${phase}`);
  }
  console.log('MIRAGE_BENCHMARK ' + JSON.stringify({phase, durationMs}));
}

async function recordRss(metric, pid, afterRequest) {
  const status = await fs.readFile(`/proc/${pid}/status`, 'utf8');
  const value = Number(status.match(/^VmRSS:\s*(\d+)\s+kB$/m)?.[1]);
  if (!Number.isSafeInteger(value)) throw new Error(`VmRSS unavailable for ${metric}`);
  console.log('MIRAGE_BENCHMARK_GAUGE ' + JSON.stringify({metric, value, afterRequest}));
}

async function measure(output, fixture, requests, configuration) {
  const env = {...process.env};
  const rssInterval = Number(env.MIRAGE_RSS_INTERVAL ?? 0);
  if (!Number.isSafeInteger(rssInterval) || rssInterval < 0) {
    throw new Error('MIRAGE_RSS_INTERVAL must be a nonnegative integer');
  }
  if (configuration !== 'current') {
    const key = `MIRAGE_FANTOM_${configuration.toUpperCase()}_DIR`;
    if (!env[key]) throw new Error(`Set ${key} to the corresponding Fantom tester directory`);
    env.MIRAGE_FANTOM_TESTER_DIR = env[key];
  }

  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'mirage-session-bench-'));
  const started = performance.now();
  const worker = spawnSession(directory, fixture, env);
  let abort = true;
  try {
    const ready = await worker.ready();
    record('session_host_startup', performance.now() - started);
    for (const [key, phase] of Object.entries(startupPhases)) record(phase, ready.phases[key]);

    let batchStart;
    for (let index = 0; index <= requests; index++) {
      if (index === 1) batchStart = performance.now();
      const id = String(index);
      const start = performance.now();
      const response = await worker.send({id});
      const durationMs = performance.now() - start;
      if (response.type !== 'rendered' || response.id !== id ||
          response.output !== path.join(directory, id + '.png')) {
        throw new Error(`Fantom session request ${id} failed: ${response.message ?? response.type}`);
      }
      if (index === 0) {
        record('session_first_host_to_png', durationMs);
      } else {
        record('session_host_to_png', durationMs);
        record('session_frame_round_trip', response.frameMs);
        record('session_host_render', response.renderMs);
        for (const [phase, duration] of Object.entries(response.phases ?? {})) record(phase, duration);
      }
      if (rssInterval && (index % rssInterval === 0 || index === requests)) {
        await recordRss('tester_rss_kib', ready.testerPid, index);
        await recordRss('metro_host_rss_kib', ready.hostPid, index);
      }
    }
    record('session_retained_batch', performance.now() - batchStart);
    await fs.copyFile(path.join(directory, requests + '.png'), output);
    abort = false;
  } finally {
    try {
      await worker.close(abort);
    } finally {
      await fs.rm(directory, {recursive: true, force: true});
    }
  }
}

const [output, fixture, repetitions, configuration = 'current'] = process.argv.slice(2);
const requests = Number(repetitions);
if (!output || !fixture || !Number.isSafeInteger(requests) || requests < 1 || requests > 1000 ||
    !['current', 'debug', 'release'].includes(configuration)) {
  console.error('Usage: node benchmarks/session.cjs OUTPUT.png FIXTURE WARM_REQUESTS [current|debug|release]');
  process.exitCode = 2;
} else {
  measure(output, fixture, requests, configuration).catch(error => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
