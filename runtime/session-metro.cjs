// SPDX-License-Identifier: MIT

const {createHash} = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const {setTimeout: sleep} = require('node:timers/promises');

exports.fixtureSource = async filename => {
  const source = (await fs.stat(filename)).isDirectory() ? path.join(filename, 'index.js') : filename;
  const bytes = await fs.readFile(source);
  return {bytes, revision: createHash('sha256').update(bytes).digest('hex')};
};

exports.stageSource = async (job, {bytes, revision}) => {
  const entry = path.join(job, 'fixture', 'index.js');
  const next = entry + '.next';
  await fs.writeFile(next, Buffer.concat([
    bytes, Buffer.from(`\n;globalThis.__mirageFixtureRevision = "${revision}";\n`),
  ]));
  await fs.rename(next, entry);
};

exports.fixtureBundle = async (job, revision, timeoutMs) => {
  const relative = path.relative(process.cwd(), job).split(path.sep).map(encodeURIComponent).join('/');
  const url = new URL(`http://localhost:${process.env.__FANTOM_METRO_PORT__}/${relative}/entry.bundle`);
  url.search = new URLSearchParams({
    platform: 'android', dev: 'true', minify: 'false', modulesOnly: 'true', runModule: 'true',
  });
  const expires = performance.now() + timeoutMs;
  // A GET on the same entry/options uses Metro's existing dependency graph.
  // Wait for the watcher to index the published revision before accepting it.
  while (performance.now() < expires) {
    const remainingMs = Math.max(1, Math.ceil(expires - performance.now()));
    const response = await fetch(url, {signal: AbortSignal.timeout(remainingMs)});
    const bundle = await response.text();
    if (!response.ok && response.status !== 404) {
      let message;
      try { message = JSON.parse(bundle)?.message; } catch {}
      throw new Error(`Metro fixture bundle failed (${response.status}): ${message ?? bundle}`);
    }
    if (response.ok && bundle.includes(revision)) return bundle;
    await sleep(25);
  }
  throw new Error('Metro did not bundle the staged fixture revision before the deadline');
};
