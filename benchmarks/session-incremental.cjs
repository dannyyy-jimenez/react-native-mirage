// SPDX-License-Identifier: MIT

const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const {spawnSession} = require('../runtime/session-client.cjs');

function record(phase, durationMs) {
  assert.ok(Number.isFinite(durationMs) && durationMs >= 0, phase);
  console.log('MIRAGE_BENCHMARK ' + JSON.stringify({phase, durationMs}));
}

const source = color => `
  const React = require('react');
  const {View} = require('react-native');
  module.exports.default = () => React.createElement(View, {style: {flex: 1, backgroundColor: '${color}'}});
`;

async function measure(output, updates) {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'mirage-incremental-bench-'));
  const fixture = path.join(root, 'fixture');
  const entry = path.join(fixture, 'index.js');
  const captures = path.join(root, 'captures');
  const color = ['#173F5F', '#ED553B'];
  const hashes = [];
  let worker;
  let abort = true;
  try {
    await fs.mkdir(fixture);
    await fs.writeFile(entry, source(color[0]));
    worker = spawnSession(captures, fixture, {
      ...process.env, MIRAGE_RENDER_MODE: 'component', MIRAGE_COMPONENT_SIZE: '80x64',
      MIRAGE_PIXEL_DENSITY: '1', MIRAGE_FANTOM_TESTER_DIR: process.env.MIRAGE_FANTOM_RELEASE_DIR,
    });
    const ready = await worker.ready();
    record('metro_fixture_bundle', ready.phases.fixtureBundleMs);
    let testerPid = ready.testerPid;
    let revision = ready.revision;
    const unchanged = await worker.send({type: 'reload', id: 'unchanged'});
    assert.equal(unchanged.type, 'unchanged');
    if (process.env.MIRAGE_VERIFY_RELOAD_FAILURE === '1') {
      await fs.writeFile(entry, 'exports.default = (');
      const failed = await worker.send({type: 'reload', id: 'invalid'});
      assert.equal(failed.type, 'error');
      assert.equal((await worker.send({id: 'after-failure'})).type, 'rendered');
      await fs.writeFile(entry, source(color[0]));
    }
    let last;
    for (let index = 0; index <= updates; index++) {
      if (index) {
        await fs.writeFile(entry, source(color[index % 2]));
        const start = performance.now();
        const reply = await worker.send({type: 'reload', id: `reload-${index}`});
        assert.equal(reply.type, 'reloaded', reply.message);
        assert.notEqual(reply.testerPid, testerPid);
        assert.notEqual(reply.revision, revision);
        testerPid = reply.testerPid;
        revision = reply.revision;
        record('session_reload_host', performance.now() - start);
        record('metro_incremental_bundling', reply.metroIncrementalMs);
        record('session_reload_runtime', reply.fixtureRuntimeMs);
      }
      last = await worker.send({id: `render-${index}`});
      assert.equal(last.type, 'rendered', last.message);
      assert.deepEqual(last.pngSize, [80, 64]);
      const hash = createHash('sha256').update(await fs.readFile(last.output)).digest('hex');
      const variant = index % 2;
      hashes[variant] ??= hash;
      assert.equal(hash, hashes[variant]);
      if (index) assert.notEqual(hashes[0], hashes[1]);
    }
    await fs.copyFile(last.output, output);
    abort = false;
  } finally {
    try {
      if (worker) await worker.close(abort);
    } finally {
      await fs.rm(root, {recursive: true, force: true});
    }
  }
}

const [output, count] = process.argv.slice(2);
const updates = Number(count);
if (!output || !Number.isSafeInteger(updates) || updates < 1 || updates > 100) {
  console.error('Usage: node benchmarks/session-incremental.cjs OUTPUT.png UPDATE_COUNT');
  process.exitCode = 2;
} else {
  measure(output, updates).catch(error => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
