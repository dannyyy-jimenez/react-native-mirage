// SPDX-License-Identifier: MIT

import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdtemp, readdir, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createInterface} from 'node:readline';
import {test} from 'node:test';
import {fileURLToPath} from 'node:url';
import {spawnPool} from '../runtime/session-client.cjs';

const project = fileURLToPath(new URL('../', import.meta.url));

test('one Fantom session renders deterministic PNGs and recovers from invalid requests', async context => {
  const directory = await mkdtemp(join(tmpdir(), 'mirage-session-test-'));
  context.after(() => rm(directory, {recursive: true, force: true}));
  const env = {...process.env, MIRAGE_RENDER_MODE: 'device', MIRAGE_PIXEL_DENSITY: '1',
    MIRAGE_TIMEOUT: '90s', MIRAGE_SESSION_PHASES: '1'};
  delete env.MIRAGE_DEVICE_PROFILE;
  const child = spawn(join(project, 'scripts', 'render.sh'), ['--session', directory, 'device'], {
    cwd: project, env, stdio: ['pipe', 'pipe', 'inherit'],
  });
  const closed = new Promise((resolve, reject) => {
    child.once('error', reject);
    child.once('close', (code, signal) => resolve({code, signal}));
  });
  child.stdin.on('error', () => {});
  child.stdin.end([
    '{"id":"first"}', '{', '{"id":"first"}', '{"id":"second"}', '',
  ].join('\n'));

  const messages = [];
  for await (const line of createInterface({input: child.stdout})) {
    messages.push(JSON.parse(line));
  }
  assert.deepEqual(await closed, {code: 0, signal: null});
  assert.deepEqual(messages.map(message => message.type), ['ready', 'rendered', 'error', 'error', 'rendered']);
  const [ready, first, malformed, duplicate, second] = messages;
  assert.ok(Number.isSafeInteger(ready.testerPid) && ready.testerPid > 0);
  assert.ok(ready.phases.runtimeStartupMs > 0);
  assert.equal(malformed.id, null);
  assert.equal(duplicate.id, first.id);
  assert.equal(first.output, join(directory, 'first.png'));
  assert.equal(second.output, join(directory, 'second.png'));
  assert.deepEqual(first.pngSize, [402, 874]);
  assert.deepEqual(second.pngSize, [402, 874]);
  for (const phase of ['surface_prepare', 'sync_render_and_mount', 'rasterization', 'png_encode_and_write', 'surface_teardown']) {
    assert.ok(second.phases[phase] >= 0, phase);
  }
  assert.deepEqual((await readdir(directory)).sort(), ['first.png', 'second.png']);
  const [firstPng, secondPng] = await Promise.all([readFile(first.output), readFile(second.output)]);
  assert.equal(firstPng.length, first.pngBytes);
  assert.deepEqual(firstPng, secondPng);
});

test('pool correlates concurrent replies and reserves output ids', async context => {
  const directory = await mkdtemp(join(tmpdir(), 'mirage-pool-test-'));
  context.after(() => rm(directory, {recursive: true, force: true}));
  const env = {...process.env, MIRAGE_RENDER_MODE: 'device', MIRAGE_PIXEL_DENSITY: '1', MIRAGE_TIMEOUT: '90s'};
  delete env.MIRAGE_DEVICE_PROFILE;
  const pool = spawnPool(2, directory, 'device', env);
  let abort = true;
  try {
    const ready = await pool.ready();
    assert.equal(new Set(ready.workers.map(worker => worker.testerPid)).size, 2);
    pool.write({id: 'first'});
    pool.write({id: 'first'});
    pool.write({id: 'other'});
    const replies = [await pool.receive(), await pool.receive(), await pool.receive()];
    replies.sort((a, b) => a.sequence - b.sequence);
    assert.deepEqual(replies.map(reply => [reply.sequence, reply.id, reply.type]), [
      [0, 'first', 'rendered'], [1, 'first', 'error'], [2, 'other', 'rendered'],
    ]);
    assert.deepEqual((await readdir(directory)).sort(), ['first.png', 'other.png']);
    assert.deepEqual(await readFile(replies[0].output), await readFile(replies[2].output));
    abort = false;
  } finally {
    await pool.close(abort);
  }
});
