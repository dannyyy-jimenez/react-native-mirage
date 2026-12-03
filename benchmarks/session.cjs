// SPDX-License-Identifier: MIT

const {spawn} = require('node:child_process');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const readline = require('node:readline');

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

async function measure(output, fixture, requests, configuration) {
  const script = path.resolve(__dirname, '../scripts/render.sh');
  const env = {...process.env};
  if (configuration !== 'current') {
    const key = `MIRAGE_FANTOM_${configuration.toUpperCase()}_DIR`;
    if (!env[key]) throw new Error(`Set ${key} to the corresponding Fantom tester directory`);
    env.MIRAGE_FANTOM_TESTER_DIR = env[key];
  }

  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'mirage-session-bench-'));
  const started = performance.now();
  const child = spawn(script, ['--session', directory, fixture], {
    env, stdio: ['pipe', 'pipe', 'inherit'],
  });
  let processError;
  child.on('error', error => { processError = error; });
  child.stdin.on('error', error => { processError = error; });
  const closed = new Promise(resolve => child.once('close', (code, signal) => resolve({code, signal})));
  const input = readline.createInterface({input: child.stdout, crlfDelay: Infinity});
  const lines = input[Symbol.asyncIterator]();

  async function receive() {
    const {value, done} = await lines.next();
    if (done) throw processError ?? new Error('Fantom session closed before responding');
    return JSON.parse(value);
  }

  try {
    const ready = await receive();
    if (ready.type !== 'ready') throw new Error('Fantom session failed to start');
    record('session_host_startup', performance.now() - started);
    for (const [key, phase] of Object.entries(startupPhases)) record(phase, ready.phases[key]);

    for (let index = 0; index <= requests; index++) {
      const id = String(index);
      const message = JSON.stringify({id}) + '\n';
      const start = performance.now();
      child.stdin.write(message);
      const response = await receive();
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
      }
    }
    child.stdin.end();
    const {code, signal} = await closed;
    if (code !== 0) throw processError ?? new Error(`Fantom session exited with ${signal ?? code}`);
    await fs.copyFile(path.join(directory, requests + '.png'), output);
  } finally {
    child.stdin.end();
    if (child.exitCode == null && child.signalCode == null) child.kill();
    input.close();
    await closed;
    await fs.rm(directory, {recursive: true, force: true});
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
