// SPDX-License-Identifier: MIT

const {randomUUID} = require('node:crypto');
const {constants} = require('node:fs');
const fs = require('node:fs/promises');
const path = require('node:path');

async function readHeader(file) {
  const header = Buffer.alloc(24);
  const input = await fs.open(file, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
  try {
    const stat = await input.stat();
    if (!stat.isFile() || stat.size < 45) throw new Error('Fantom did not produce a PNG');
    const {bytesRead} = await input.read(header, 0, header.length, 0);
    if (bytesRead !== header.length ||
        header.readBigUInt64BE() !== 0x89504e470d0a1a0an ||
        header.toString('ascii', 12, 16) !== 'IHDR') {
      throw new Error('Fantom did not produce a PNG');
    }
    return {pngSize: [header.readUInt32BE(16), header.readUInt32BE(20)], pngBytes: stat.size};
  } finally {
    await input.close();
  }
}

async function publish(file, output) {
  try {
    await fs.link(file, output);
    return 'link';
  } catch (error) {
    if (error.code !== 'EXDEV') throw error;
  }

  const staging = path.join(path.dirname(output), `.mirage-${randomUUID()}`);
  await fs.copyFile(file, staging, constants.COPYFILE_EXCL);
  try {
    await fs.link(staging, output);
    return 'copy';
  } finally {
    await fs.rm(staging, {force: true});
  }
}

async function createPngPublisher(mode, job, outputDirectory) {
  if (mode === undefined || mode === 'buffer') return null;
  if (mode !== 'link' && mode !== 'direct') {
    throw new Error('MIRAGE_EXPERIMENT_PNG_PUBLICATION must be buffer, link, or direct');
  }
  const directory = mode === 'direct'
    ? await fs.mkdtemp(path.join(outputDirectory, '.mirage-session-'))
    : null;
  return {
    captureFile: path.join(directory ?? job, 'capture.png'),
    readHeader,
    publish,
    async close() {
      if (directory) await fs.rm(directory, {recursive: true, force: true});
    },
  };
}

module.exports = {createPngPublisher};
