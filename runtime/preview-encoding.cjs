// SPDX-License-Identifier: MIT

const fs = require('node:fs/promises');
const path = require('node:path');

exports.resolvePreviewEncoding = async function resolvePreviewEncoding(tester, environment) {
  const requested = environment.MIRAGE_PREVIEW_ENCODING ?? 'fast';
  if (requested !== 'fast' && requested !== 'baseline') {
    throw new Error('MIRAGE_PREVIEW_ENCODING must be fast or baseline');
  }
  const metadata = await fs.readFile(path.join(path.dirname(tester), 'build-metadata.txt'), 'utf8')
    .catch(error => {
      if (error.code !== 'ENOENT') throw error;
      return '';
    });
  const controlsAvailable = /^native_png_patch_sha256=[0-9a-f]{64}$/m.test(metadata);
  if (!controlsAvailable) {
    return {environment, settings: {requested, selected: 'baseline', controlsAvailable}};
  }

  const level = environment.MIRAGE_PNG_LEVEL ?? (requested === 'fast' ? '1' : '6');
  const filter = environment.MIRAGE_PNG_FILTER ?? (requested === 'fast' ? 'none' : 'adaptive');
  if (!/^[0-9]$/.test(level)) {
    throw new Error('MIRAGE_PNG_LEVEL must be one digit from 0 to 9');
  }
  if (!['adaptive', 'none', 'sub'].includes(filter)) {
    throw new Error('MIRAGE_PNG_FILTER must be adaptive, none, or sub');
  }
  const custom = environment.MIRAGE_PNG_LEVEL != null || environment.MIRAGE_PNG_FILTER != null;
  return {
    environment: {...environment, MIRAGE_PNG_LEVEL: level, MIRAGE_PNG_FILTER: filter},
    settings: {requested, selected: custom ? 'custom' : requested, controlsAvailable, level: Number(level), filter},
  };
};
