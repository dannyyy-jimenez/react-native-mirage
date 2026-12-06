// SPDX-License-Identifier: MIT

const {spawn} = require('node:child_process');
const {randomUUID} = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const readline = require('node:readline');

const upstream = process.cwd();
const fantom = path.join(upstream, 'private/react-native-fantom');
require(path.join(upstream, 'scripts/shared/babelRegister')).registerForMonorepo();
const {buildWarmupBundle} = require(path.join(fantom, 'repl/replBundling'));
const {startMetroServer, stopMetroServer} = require(path.join(fantom, 'repl/replMetro'));
const {isCI, isOSS} = require(path.join(fantom, 'runner/EnvironmentOptions'));
const {default: getHostPlatform} = require(path.join(fantom, 'runner/getHostPlatform'));
const {fixtureSource, stageSource, fixtureBundle} = require('./session-metro.cjs');
const {resolvePreviewEncoding} = require('./preview-encoding.cjs');
const {createPngPublisher} = require('./session-png.cjs');
const nativePhasePrefix = 'MIRAGE_NATIVE_PHASE ';
const nativeTiming = process.env.MIRAGE_NATIVE_TIMING === '1';

function openTester(executable, bundle, timeoutMs, env) {
  // Fantom's --interactive tester accepts UTF-8 source frames prefixed with
  // their byte length. Frame ids start at zero and increase on completion.
  const child = spawn(executable, [
    '--interactive', '--bundlePath', bundle, '--featureFlags', '{}', '--minLogLevel', 'error',
  ], {env, stdio: ['pipe', 'pipe', 'inherit']});
  let pending;
  let failure;
  let nextId = 0;
  const phasePrefix = 'MIRAGE_PHASES_' + randomUUID() + ' ';

  function fail(error) {
    failure ??= error;
    if (pending) {
      clearTimeout(pending.timer);
      pending.reject(failure);
      pending = undefined;
    }
  }

  const closed = new Promise(resolve => {
    child.once('close', (code, signal) => {
      fail(new Error(`Fantom tester closed (${signal ?? code})`));
      resolve();
    });
  });
  child.on('error', fail);
  child.stdin.on('error', fail);

  readline.createInterface({input: child.stdout}).on('line', line => {
    if (pending && line.startsWith(nativePhasePrefix)) {
      try {
        const {phase, durationMs} = JSON.parse(line.slice(nativePhasePrefix.length));
        if (typeof phase !== 'string' || !/^native_[a-z_]+$/.test(phase) ||
            !Number.isFinite(durationMs) || durationMs < 0) {
          throw new Error('Invalid native capture phase');
        }
        pending.phases ??= {};
        pending.phases[phase] = (pending.phases[phase] ?? 0) + durationMs;
      } catch (error) {
        pending.error = error;
      }
      return;
    }
    let message;
    try {
      message = JSON.parse(line);
    } catch {
      process.stderr.write(line + '\n');
      return;
    }
    switch (message?.type) {
      case 'console-log':
        if (pending && message.message.startsWith(phasePrefix)) {
          pending.phases = {...pending.phases, ...JSON.parse(message.message.slice(phasePrefix.length))};
        } else {
          process.stderr.write(message.message + '\n');
        }
        break;
      case 'repl-error':
        if (pending) pending.error = new Error(message.stack || message.message);
        break;
      case 'repl-eval-complete': {
        if (!pending || pending.id !== message.id) {
          fail(new Error(`Unexpected Fantom frame id ${message.id}`));
          child.kill();
          break;
        }
        const current = pending;
        pending = undefined;
        clearTimeout(current.timer);
        if (current.error) current.reject(current.error);
        else current.resolve(current.phases);
        break;
      }
    }
  });

  return {
    pid: child.pid,
    capture(output) {
      const target = JSON.stringify(output);
      if (process.env.MIRAGE_SESSION_PHASES !== '1') return this.evaluate(`globalThis.__mirageCapture(${target});\n`);
      return this.evaluate(`(() => {
        const phases = {};
        globalThis.__mirageCapture(${target}, (name, durationMs) => { phases[name] = durationMs; });
        console.log(${JSON.stringify(phasePrefix)} + JSON.stringify(phases));
      })();\n`);
    },
    evaluate(source) {
      if (failure) return Promise.reject(failure);
      if (pending) return Promise.reject(new Error('A Fantom frame is already pending'));
      const payload = Buffer.from(source);
      if (payload.length > 64 * 1024 * 1024) {
        return Promise.reject(new Error('Fantom frame exceeds 64 MiB'));
      }
      return new Promise((resolve, reject) => {
        const timer = setTimeout(() => {
          fail(new Error(`Fantom frame timed out after ${timeoutMs} ms`));
          child.kill('SIGKILL');
        }, timeoutMs);
        pending = {id: nextId++, resolve, reject, timer};
        child.stdin.write(String(payload.length) + '\n');
        child.stdin.write(payload);
      });
    },
    async close() {
      child.stdin.end();
      const force = setTimeout(() => child.kill('SIGKILL'), 1000);
      await closed;
      clearTimeout(force);
    },
    get failed() {
      return failure != null;
    },
  };
}

function reply(value) {
  return new Promise((resolve, reject) => {
    process.stdout.write(JSON.stringify(value) + '\n', error => error ? reject(error) : resolve());
  });
}

async function render(tester, job, outputDirectory, id, publisher) {
  const start = performance.now();
  const temporary = publisher?.captureFile ?? path.join(job, 'capture.png');
  const output = path.join(outputDirectory, id + '.png');
  const staged = publisher ? null : path.join(outputDirectory, `.mirage-${randomUUID()}`);
  await fs.rm(temporary, {force: true});
  try {
    const frameStart = performance.now();
    let phases = await tester.capture(temporary);
    const frameMs = performance.now() - frameStart;
    const readStart = nativeTiming ? performance.now() : 0;
    if (publisher) {
      const metadata = await publisher.readHeader(temporary);
      if (nativeTiming) {
        phases ??= {};
        phases.host_png_read_io = performance.now() - readStart;
      }
      const publishStart = nativeTiming ? performance.now() : 0;
      const pngPublication = await publisher.publish(temporary, output);
      if (nativeTiming) phases.host_png_publish_io = performance.now() - publishStart;
      return {type: 'rendered', id, output, ...metadata, pngPublication, frameMs,
        renderMs: performance.now() - start, phases};
    }
    const png = await fs.readFile(temporary);
    if (nativeTiming) {
      phases ??= {};
      phases.host_png_read_io = performance.now() - readStart;
    }
    if (png.length < 45 || png.readBigUInt64BE() !== 0x89504e470d0a1a0an ||
        png.toString('ascii', 12, 16) !== 'IHDR') {
      throw new Error('Fantom did not produce a PNG');
    }
    const publishStart = nativeTiming ? performance.now() : 0;
    await fs.writeFile(staged, png, {flag: 'wx'});
    // Publish atomically and preserve any pre-existing output.
    await fs.link(staged, output);
    if (nativeTiming) phases.host_png_publish_io = performance.now() - publishStart;
    return {
      type: 'rendered', id, output, pngSize: [png.readUInt32BE(16), png.readUInt32BE(20)],
      pngBytes: png.length, frameMs, renderMs: performance.now() - start, phases,
    };
  } finally {
    if (staged) await fs.rm(staged, {force: true});
  }
}

async function startTester(testerPath, bundlePath, timeoutMs, env) {
  const tester = openTester(testerPath, bundlePath, timeoutMs, env);
  try {
    const constants = {
      isOSS, isRunningFromCI: isCI, runBenchmarks: false, fantomConfigSummary: '',
      jsHeapSnapshotOutputPathTemplate: '', jsHeapSnapshotOutputPathTemplateToken: '',
      jsTraceOutputPath: null, hostPlatform: getHostPlatform(),
    };
    await tester.evaluate(`globalThis.$$ReplConfigure$$(${JSON.stringify({colors: false, constants})});\n`);
    return tester;
  } catch (error) {
    await tester.close();
    throw error;
  }
}

const loadFixture = (tester, bundle) => tester.evaluate(bundle + '\n;globalThis.$$ReplReport$$();\n');

async function main() {
  const [job, testerPath, outputDirectory, sourcePath] = process.argv.slice(2);
  const timeoutMs = Number(process.env.MIRAGE_FRAME_TIMEOUT_MS ?? 30_000);
  if (!Number.isSafeInteger(timeoutMs) || timeoutMs < 1 || timeoutMs > 2_147_483_647) {
    throw new Error('MIRAGE_FRAME_TIMEOUT_MS must be a positive timeout in milliseconds');
  }

  const phases = {};
  let tester;
  let publisher;
  try {
    publisher = await createPngPublisher(process.env.MIRAGE_EXPERIMENT_PNG_PUBLICATION, job, outputDirectory);
    let source = await fixtureSource(sourcePath);
    await stageSource(job, source);
    let start = performance.now();
    await startMetroServer();
    phases.metroStartupMs = performance.now() - start;
    const encoding = await resolvePreviewEncoding(testerPath, process.env);
    const bundlePath = path.join(job, 'warmup.bundle.js');
    start = performance.now();
    await buildWarmupBundle(bundlePath);
    phases.warmupBundleMs = performance.now() - start;

    start = performance.now();
    tester = await startTester(testerPath, bundlePath, timeoutMs, encoding.environment);
    phases.runtimeStartupMs = performance.now() - start;
    start = performance.now();
    const fixture = await fixtureBundle(job, source.revision, timeoutMs);
    phases.fixtureBundleMs = performance.now() - start;
    start = performance.now();
    await loadFixture(tester, fixture);
    phases.fixtureLoadMs = performance.now() - start;
    await reply({type: 'ready', testerPid: tester.pid, hostPid: process.pid, revision: source.revision,
      phases, pngEncoding: encoding.settings});

    async function reload(id) {
      const next = await fixtureSource(sourcePath);
      if (next.revision === source.revision) return {type: 'unchanged', id, revision: source.revision};
      const start = performance.now();
      await stageSource(job, next);
      const bundle = await fixtureBundle(job, next.revision, timeoutMs);
      const metroIncrementalMs = performance.now() - start;
      const runtimeStart = performance.now();
      const replacement = await startTester(testerPath, bundlePath, timeoutMs, encoding.environment);
      try {
        await loadFixture(replacement, bundle);
      } catch (error) {
        await replacement.close();
        throw error;
      }
      const fixtureRuntimeMs = performance.now() - runtimeStart;
      await tester.close();
      tester = replacement;
      source = next;
      return {type: 'reloaded', id, revision: source.revision, testerPid: tester.pid, metroIncrementalMs, fixtureRuntimeMs};
    }

    const input = readline.createInterface({input: process.stdin, crlfDelay: Infinity});
    try {
      for await (const line of input) {
        let id = null;
        let response;
        try {
          const request = JSON.parse(line);
          id = request?.id;
          if (typeof id !== 'string' || !/^[A-Za-z0-9_-]{1,80}$/.test(id)) {
            id = null;
            throw new Error('id must contain 1–80 letters, digits, underscores or hyphens');
          }
          switch (request.type ?? 'render') {
            case 'render': response = await render(tester, job, outputDirectory, id, publisher); break;
            case 'reload': response = await reload(id); break;
            default: throw new Error('request type must be render or reload');
          }
        } catch (error) {
          response = {type: 'error', id: id ?? null, message: error.message};
        }
        await reply(response);
        if (tester.failed) throw new Error('Fantom session can no longer evaluate frames');
      }
    } finally {
      input.close();
    }
  } finally {
    try {
      if (tester) await tester.close();
      await stopMetroServer();
    } finally {
      await publisher?.close();
    }
  }
}

main().then(
  () => process.exit(0),
  error => {
    console.error(error);
    process.exit(1);
  },
);
