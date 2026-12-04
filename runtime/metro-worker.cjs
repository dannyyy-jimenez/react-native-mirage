const path = require('node:path');
const job = process.env.MIRAGE_METRO_JOB;
const platform = process.env.MIRAGE_METRO_PLATFORM;
const worker = require(require.resolve('metro-transform-worker', {paths: [process.cwd()]}));
const fixtures = path.join(job, 'fixture') + path.sep;

exports.getCacheKey = config => worker.getCacheKey(config) + ':mirage-device-v1:' + platform;
exports.transform = (config, projectRoot, file, data, options, assetUrlPath) => {
  const target = path.resolve(projectRoot, file).startsWith(fixtures)
    ? {...options, platform}
    : options;
  return worker.transform(config, projectRoot, file, data, target, assetUrlPath);
};
