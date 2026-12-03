// SPDX-License-Identifier: MIT

const {spawn} = require('node:child_process');
const {randomUUID} = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const readline = require('node:readline');

const upstream = process.cwd();
const fantom = path.join(upstream, 'private/react-native-fantom');
require(path.join(upstream, 'scripts/shared/babelRegister')).registerForMonorepo();
const {buildWarmupBundle, fetchDeltaBundle} = require(path.join(fantom, 'repl/replBundling'));
const {startMetroServer, stopMetroServer} = require(path.join(fantom, 'repl/replMetro'));
const {isCI, isOSS} = require(path.join(fantom, 'runner/EnvironmentOptions'));
const {default: getHostPlatform} = require(path.join(fantom, 'runner/getHostPlatform'));

function openTester(executable, bundle, timeoutMs) {
  // Fantom's --interactive tester accepts UTF-8 source frames prefixed with
  // their byte length. Frame ids start at zero and increase on completion.
  const child = spawn(executable, [
    '--interactive', '--bundlePath', bundle, '--featureFlags', '{}', '--minLogLevel', 'error',
  ], {stdio: ['pipe', 'pipe', 'inherit']});
  let pending;
  let failure;
  let nextId = 0;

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
    let message;
    try {
      message = JSON.parse(line);
    } catch {
      process.stderr.write(line + '\n');
      return;
    }
    switch (message?.type) {
      case 'console-log':
        process.stderr.write(message.message + '\n');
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
        else current.resolve();
        break;
      }
    }
  });

  return {
    pid: child.pid,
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

async function render(tester, job, outputDirectory, id) {
  const start = performance.now();
  const temporary = path.join(job, 'capture.png');
  const output = path.join(outputDirectory, id + '.png');
  const staged = path.join(outputDirectory, `.mirage-${randomUUID()}`);
  await fs.rm(temporary, {force: true});
  try {
    const frameStart = performance.now();
    await tester.evaluate(`globalThis.__mirageCapture(${JSON.stringify(temporary)});\n`);
    const frameMs = performance.now() - frameStart;
    const png = await fs.readFile(temporary);
    if (png.length < 45 || png.readBigUInt64BE() !== 0x89504e470d0a1a0an ||
        png.toString('ascii', 12, 16) !== 'IHDR') {
      throw new Error('Fantom did not produce a PNG');
    }
    await fs.writeFile(staged, png, {flag: 'wx'});
    // Publish atomically and preserve any pre-existing output.
    await fs.link(staged, output);
    return {
      type: 'rendered', id, output, pngSize: [png.readUInt32BE(16), png.readUInt32BE(20)],
      pngBytes: png.length, frameMs, renderMs: performance.now() - start,
    };
  } finally {
    await fs.rm(staged, {force: true});
  }
}

async function main() {
  const [job, testerPath, outputDirectory] = process.argv.slice(2);
  const timeoutMs = Number(process.env.MIRAGE_FRAME_TIMEOUT_MS ?? 30_000);
  if (!Number.isSafeInteger(timeoutMs) || timeoutMs < 1 || timeoutMs > 2_147_483_647) {
    throw new Error('MIRAGE_FRAME_TIMEOUT_MS must be a positive timeout in milliseconds');
  }

  const phases = {};
  let tester;
  try {
    let start = performance.now();
    await startMetroServer();
    phases.metroStartupMs = performance.now() - start;
    const bundlePath = path.join(job, 'warmup.bundle.js');
    start = performance.now();
    await buildWarmupBundle(bundlePath);
    phases.warmupBundleMs = performance.now() - start;

    start = performance.now();
    tester = openTester(testerPath, bundlePath, timeoutMs);
    const constants = {
      isOSS, isRunningFromCI: isCI, runBenchmarks: false, fantomConfigSummary: '',
      jsHeapSnapshotOutputPathTemplate: '', jsHeapSnapshotOutputPathTemplateToken: '',
      jsTraceOutputPath: null, hostPlatform: getHostPlatform(),
    };
    await tester.evaluate(`globalThis.$$ReplConfigure$$(${JSON.stringify({colors: false, constants})});\n`);
    phases.runtimeStartupMs = performance.now() - start;
    start = performance.now();
    const fixture = await fetchDeltaBundle(path.join(job, 'entry.js'));
    phases.fixtureBundleMs = performance.now() - start;
    start = performance.now();
    await tester.evaluate(fixture + '\n;globalThis.$$ReplReport$$();\n');
    phases.fixtureLoadMs = performance.now() - start;
    await reply({type: 'ready', testerPid: tester.pid, phases});

    const input = readline.createInterface({input: process.stdin, crlfDelay: Infinity});
    try {
      for await (const line of input) {
        let id = null;
        let response;
        try {
          id = JSON.parse(line)?.id;
          if (typeof id !== 'string' || !/^[A-Za-z0-9_-]{1,80}$/.test(id)) {
            id = null;
            throw new Error('id must contain 1–80 letters, digits, underscores or hyphens');
          }
          response = await render(tester, job, outputDirectory, id);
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
    if (tester) await tester.close();
    await stopMetroServer();
  }
}

main().then(
  () => process.exit(0),
  error => {
    console.error(error);
    process.exit(1);
  },
);
