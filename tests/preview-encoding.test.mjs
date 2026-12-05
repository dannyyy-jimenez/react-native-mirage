// SPDX-License-Identifier: MIT

import assert from 'node:assert/strict';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {test} from 'node:test';
import {inflateSync} from 'node:zlib';
import {spawnSession} from '../runtime/session-client.cjs';

const experimental = process.env.MIRAGE_FANTOM_RELEASE_DIR;
const legacy = process.env.MIRAGE_BASELINE_RELEASE_DIR;
const profile = (requested, selected, controlsAvailable, options = {}) =>
  ({requested, selected, controlsAvailable, ...options});

const scenarios = [
  ['patched default', experimental, {}, profile('fast', 'fast', true, {level: 1, filter: 'none'}), 0],
  ['patched baseline', experimental, {MIRAGE_PREVIEW_ENCODING: 'baseline'},
    profile('baseline', 'baseline', true, {level: 6, filter: 'adaptive'}), null],
  ['explicit native overrides', experimental, {MIRAGE_PNG_LEVEL: '1', MIRAGE_PNG_FILTER: 'sub'},
    profile('fast', 'custom', true, {level: 1, filter: 'sub'}), 1],
  ['unpatched fallback', legacy, {}, profile('fast', 'baseline', false), null],
];

function scanlineFilters(png, width, height) {
  const chunks = [];
  for (let offset = 8; offset < png.length;) {
    const size = png.readUInt32BE(offset);
    if (png.toString('ascii', offset + 4, offset + 8) === 'IDAT') {
      chunks.push(png.subarray(offset + 8, offset + 8 + size));
    }
    offset += size + 12;
  }
  const rows = inflateSync(Buffer.concat(chunks));
  const stride = width * 4 + 1;
  assert.equal(rows.length, stride * height);
  const filters = new Set();
  for (let offset = 0; offset < rows.length; offset += stride) filters.add(rows[offset]);
  return filters;
}

for (const [name, runtime, overrides, expectedEncoding, fixedFilter] of scenarios) {
  test(name, async context => {
    assert.ok(runtime, 'Set both MIRAGE_FANTOM_RELEASE_DIR and MIRAGE_BASELINE_RELEASE_DIR');
    const directory = await mkdtemp(join(tmpdir(), 'mirage-encoding-test-'));
    context.after(() => rm(directory, {recursive: true, force: true}));
    const env = {...process.env};
    for (const key of ['MIRAGE_PREVIEW_ENCODING', 'MIRAGE_PNG_LEVEL', 'MIRAGE_PNG_FILTER', 'MIRAGE_DEVICE_PROFILE']) {
      delete env[key];
    }
    const worker = spawnSession(directory, 'device', {
      ...env, ...overrides, MIRAGE_FANTOM_TESTER_DIR: runtime,
      MIRAGE_RENDER_MODE: 'device', MIRAGE_PIXEL_DENSITY: '3',
    });
    let abort = true;
    try {
      assert.deepEqual((await worker.ready()).pngEncoding, expectedEncoding);
      const rendered = await worker.send({id: 'capture'});
      assert.equal(rendered.type, 'rendered', rendered.message);
      assert.deepEqual(rendered.pngSize, [1206, 2622]);
      const filters = scanlineFilters(await readFile(rendered.output), ...rendered.pngSize);
      if (fixedFilter == null) {
        assert.ok(filters.size > 1, 'expected adaptive filtering on the public device fixture');
      } else {
        assert.deepEqual(filters, new Set([fixedFilter]));
      }
      abort = false;
    } finally {
      await worker.close(abort);
    }
  });
}
