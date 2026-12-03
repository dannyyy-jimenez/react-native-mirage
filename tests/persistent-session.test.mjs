// SPDX-License-Identifier: MIT

import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdtemp, readdir, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createInterface} from 'node:readline';
import {test} from 'node:test';
import {fileURLToPath} from 'node:url';

const project = fileURLToPath(new URL('../', import.meta.url));

test('one Fantom session renders deterministic PNGs and recovers from invalid requests', async context => {
  const directory = await mkdtemp(join(tmpdir(), 'mirage-session-test-'));
  context.after(() => rm(directory, {recursive: true, force: true}));
  const env = {...process.env, MIRAGE_RENDER_MODE: 'device', MIRAGE_PIXEL_DENSITY: '1', MIRAGE_TIMEOUT: '90s'};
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
  assert.deepEqual((await readdir(directory)).sort(), ['first.png', 'second.png']);
  const [firstPng, secondPng] = await Promise.all([readFile(first.output), readFile(second.output)]);
  assert.equal(firstPng.length, first.pngBytes);
  assert.deepEqual(firstPng, secondPng);
});
