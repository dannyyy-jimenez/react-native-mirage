// SPDX-License-Identifier: MIT

const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const {spawnPool} = require('../runtime/session-client.cjs');

function record(phase, durationMs) {
  console.log('MIRAGE_BENCHMARK ' + JSON.stringify({phase, durationMs}));
}

async function measure(output, workerCount, requests) {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'mirage-pool-bench-'));
  const started = performance.now();
  const pool = spawnPool(workerCount, directory, 'device', {
    ...process.env, MIRAGE_FANTOM_TESTER_DIR: process.env.MIRAGE_FANTOM_RELEASE_DIR,
  });
  let abort = true;
  const inFlight = new Map();
  const exercised = new Set();
  let next = 0;
  function submit() {
    const id = String(next++);
    inFlight.set(id, performance.now());
    pool.write({id});
  }
  async function receive(timed) {
    const response = await pool.receive();
    const start = inFlight.get(response.id);
    assert.equal(response.type, 'rendered', response.message);
    assert.ok(start != null);
    inFlight.delete(response.id);
    assert.ok(Number.isInteger(response.worker) && response.worker >= 0 && response.worker < workerCount);
    assert.deepEqual(response.pngSize, [1206, 2622]);
    exercised.add(response.worker);
    if (timed) record('pool_host_to_png', performance.now() - start);
    return response.output;
  }

  try {
    const ready = await pool.ready();
    record('pool_host_startup', performance.now() - started);
    assert.equal(ready.workers.length, workerCount);
    assert.equal(new Set(ready.workers.map(worker => worker.testerPid)).size, workerCount);
    assert.equal(new Set(ready.workers.map(worker => worker.hostPid)).size, workerCount);
    for (let i = 0; i < workerCount; i++) submit();
    while (inFlight.size) await receive(false);
    assert.equal(exercised.size, workerCount);
    let last;
    const warmStart = performance.now();
    while (next < requests + workerCount || inFlight.size) {
      while (next < requests + workerCount && inFlight.size < workerCount) submit();
      last = await receive(true);
    }
    record('pool_warm_batch', performance.now() - warmStart);
    await fs.copyFile(last, output);
    abort = false;
  } finally {
    try {
      await pool.close(abort);
    } finally {
      await fs.rm(directory, {recursive: true, force: true});
    }
  }
}

const [output, poolSize, count] = process.argv.slice(2);
const workers = Number(poolSize);
const requests = Number(count);
if (!output || ![1, 2].includes(workers) || !Number.isSafeInteger(requests) || requests < 2 || requests > 1000) {
  console.error('Usage: node benchmarks/session-pool.cjs OUTPUT.png WORKERS REQUESTS');
  process.exitCode = 2;
} else {
  measure(output, workers, requests).catch(error => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
