const fs = require('node:fs/promises');
const os = require('node:os');
const {execFileSync} = require('node:child_process');
const {createRequire} = require('node:module');
const path = require('node:path');

async function main() {
  const project = path.resolve(__dirname, '..');
  const upstream = path.resolve(process.env.MIRAGE_RN_ROOT || '.build/react-native');
  const pins = await fs.readFile(path.join(project, 'scripts/fantom.env'), 'utf8');
  const pin = pins.match(/^FANTOM_REVISION=([0-9a-f]{40})$/m)[1];
  const head = execFileSync('git', ['-C', upstream, 'rev-parse', 'HEAD'], {encoding: 'utf8'}).trim();
  if (head !== pin) throw new Error('Unexpected Fantom revision.');

  const requireUpstream = createRequire(path.join(upstream, 'package.json'));
  const Metro = requireUpstream('metro');
  const {FileStore} = requireUpstream('metro-cache');
  const job = await fs.mkdtemp(path.join(upstream, 'mirage-metro-bench-'));
  const cache = await fs.mkdtemp(path.join(os.tmpdir(), 'mirage-cold-cache-'));
  try {
    await fs.copyFile(path.join(project, 'fixtures/simple.js'), path.join(job, 'simple.js'));
    await fs.copyFile(path.join(project, 'fixtures/capture.js'), path.join(job, 'capture.js'));
    const entry = path.join(job, 'index.js');
    await fs.writeFile(entry, [
      "require('../private/react-native-fantom/runtime/ReplEntryPoint');",
      "require('./simple');",
    ].join('\n'));
    process.chdir(upstream);

    const start = performance.now();
    const config = await Metro.loadConfig({
      config: path.join(upstream, 'private/react-native-fantom/config/metro.config.js'),
      maxWorkers: 2,
    });
    config.cacheStores = [new FileStore({root: path.join(cache, 'transforms')})];
    config.fileMapCacheDirectory = cache;
    const result = await Metro.runBuild(config, {entry, platform: 'android', dev: true, minify: false});
    console.log('MIRAGE_BENCHMARK ' + JSON.stringify({
      phase: 'metro_cold_bundling', durationMs: performance.now() - start,
    }));
    console.log(JSON.stringify({bundleBytes: Buffer.byteLength(result.code)}));
  } finally {
    await fs.rm(job, {recursive: true, force: true});
    await fs.rm(cache, {recursive: true, force: true});
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
