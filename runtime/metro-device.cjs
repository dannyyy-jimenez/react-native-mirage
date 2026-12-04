const path = require('node:path');
const root = process.cwd();
const job = process.env.MIRAGE_METRO_JOB;
const platform = process.env.MIRAGE_METRO_PLATFORM;
const config = require(path.join(root, 'private/react-native-fantom/config/metro.config.js'));
const original = config.resolver.resolveRequest;
config.transformerPath = require.resolve("./metro-worker.cjs");
const fixtures = path.join(job, 'fixture') + path.sep;
config.resolver.resolveRequest = (context, name, target) => {
  if (context.originModulePath.startsWith(fixtures)) {
    if (name === 'react-native-safe-area-context') {
      return {type: 'sourceFile', filePath: path.join(job, 'mirage-safe-area.js')};
    }
    return context.resolveRequest(context, name, platform);
  }
  return original ? original(context, name, target) : context.resolveRequest(context, name, target);
};
