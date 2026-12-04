const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

function assetPath(directory, value) {
  if (typeof value !== 'string' || value.length === 0) {
    throw new Error('Font manifest paths must be nonempty strings.');
  }
  return path.resolve(directory, value);
}

exports.stageFonts = function stageFonts(filename, job) {
  const manifest = JSON.parse(fs.readFileSync(filename, 'utf8'));
  if (manifest.schemaVersion !== 1 || !Array.isArray(manifest.fonts) || !manifest.fonts.length) {
    throw new Error('Expected a version 1 font manifest with at least one font.');
  }
  const manifestDirectory = path.dirname(path.resolve(filename));
  const stage = path.join(job, 'fonts');
  fs.mkdirSync(stage);
  return manifest.fonts.map((font, index) => {
    if (!font || typeof font.family !== 'string' || !font.family.trim() ||
        typeof font.sha256 !== 'string' || !/^[a-f0-9]{64}$/.test(font.sha256)) {
      throw new Error(`Font ${index + 1} requires its embedded family and lowercase SHA-256.`);
    }
    const fontPath = assetPath(manifestDirectory, font.path);
    const license = assetPath(manifestDirectory, font.license);
    const extension = path.extname(fontPath).toLowerCase();
    if (extension !== '.ttf' && extension !== '.otf') {
      throw new Error(`Font ${index + 1} must be a TTF or OTF face.`);
    }
    const fontBytes = fs.readFileSync(fontPath);
    if (crypto.createHash('sha256').update(fontBytes).digest('hex') !== font.sha256) {
      throw new Error(`Font ${index + 1} failed SHA-256 verification.`);
    }
    const staged = path.join(stage, `${index}${extension}`);
    fs.writeFileSync(staged, fontBytes);
    fs.copyFileSync(license, path.join(stage, `${index}.LICENSE`));
    return staged;
  });
};
