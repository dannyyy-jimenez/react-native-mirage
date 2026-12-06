// SPDX-License-Identifier: MIT

const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const {createPngPublisher} = require('../runtime/session-png.cjs');

const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aSGUAAAAASUVORK5CYII=', 'base64');

async function checkPublication(mode, job, target, expectedTransport) {
  const outputDirectory = await fs.mkdtemp(path.join(target, 'mirage-png-check-'));
  const publisher = await createPngPublisher(mode, job, outputDirectory);
  try {
    await fs.writeFile(publisher.captureFile, png);
    assert.deepEqual(await publisher.readHeader(publisher.captureFile), {pngSize: [1, 1], pngBytes: png.length});
    const output = path.join(outputDirectory, 'preserve.png');
    await fs.writeFile(output, 'previous output');
    const before = await fs.readdir(outputDirectory);
    await assert.rejects(publisher.publish(publisher.captureFile, output), {code: 'EEXIST'});
    assert.equal(await fs.readFile(output, 'utf8'), 'previous output');
    assert.deepEqual(await fs.readdir(outputDirectory), before);

    const first = path.join(outputDirectory, 'first.png');
    assert.equal(await publisher.publish(publisher.captureFile, first), expectedTransport);
    await fs.rm(publisher.captureFile);
    await fs.writeFile(publisher.captureFile, 'malformed next frame');
    await assert.rejects(publisher.readHeader(publisher.captureFile), /Fantom did not produce a PNG/);
    assert.deepEqual(await fs.readFile(first), png);
    await fs.rm(publisher.captureFile);
    await fs.symlink(first, publisher.captureFile);
    await assert.rejects(publisher.readHeader(publisher.captureFile), {code: 'ELOOP'});
    await fs.rm(publisher.captureFile);
    await publisher.close();
    assert.deepEqual((await fs.readdir(outputDirectory)).sort(), ['first.png', 'preserve.png']);
  } finally {
    await publisher.close();
    await fs.rm(outputDirectory, {force: true, recursive: true});
  }
}

async function main() {
  const base = process.argv[2] ?? os.tmpdir();
  const crossDevice = process.argv[3];
  const job = await fs.mkdtemp(path.join(base, 'mirage-png-job-'));
  try {
    assert.equal(await createPngPublisher(undefined, job, base), null);
    await checkPublication('link', job, base, 'link');
    await checkPublication('direct', job, base, 'link');
    if (crossDevice) {
      assert.notEqual((await fs.stat(base)).dev, (await fs.stat(crossDevice)).dev);
      await checkPublication('link', job, crossDevice, 'copy');
      await checkPublication('direct', job, crossDevice, 'link');
    }
  } finally {
    await fs.rm(job, {force: true, recursive: true});
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
