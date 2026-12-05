// SPDX-License-Identifier: MIT

import { spawn, execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { mkdir, mkdtemp, open, readFile, rm, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';

const phasePrefix = 'MIRAGE_BENCHMARK ';
const gaugePrefix = 'MIRAGE_BENCHMARK_GAUGE ';
const pngSignature = Buffer.from('89504e470d0a1a0a', 'hex');
const standardPhases = [
  'metro_cold_bundling', 'metro_incremental_bundling', 'runtime_initialization',
  'react_reconciliation', 'fabric_commit', 'yoga_layout', 'mounting_transaction',
  'rasterization', 'png_encoding', 'warm_end_to_end',
];

function summarize(values) {
  const sorted = values.toSorted((a, b) => a - b);
  const percentile = fraction => sorted[Math.ceil(sorted.length * fraction) - 1] ?? null;
  return { count: sorted.length, p50: percentile(0.5), p95: percentile(0.95), p99: percentile(0.99) };
}

function validateScenario(scenario) {
  const {
    name, argv, samples, concurrency = 1, timeoutMs = 120_000, expectedOutput,
    requiredPhases = [], warmupInvocations = 0, cwd, expectedPngSize,
  } = scenario;
  if (
    typeof name !== 'string' || !name.trim() ||
    !Array.isArray(argv) || !argv.length ||
    argv.some(arg => typeof arg !== 'string') || !argv[0] ||
    !Number.isSafeInteger(samples) || samples < 1 ||
    !Number.isSafeInteger(warmupInvocations) || warmupInvocations < 0 ||
    !Number.isSafeInteger(concurrency) || concurrency < 1 || concurrency > samples ||
    !Number.isSafeInteger(timeoutMs) || timeoutMs < 1 || timeoutMs > 2_147_483_647 ||
    !Array.isArray(requiredPhases) || requiredPhases.some(phase => typeof phase !== 'string' || !phase.trim()) ||
    (cwd !== undefined && (typeof cwd !== 'string' || !cwd.trim())) ||
    !['png', 'none'].includes(expectedOutput) ||
    (expectedOutput === 'png' && !argv.some(arg => arg.includes('{output}'))) ||
    (expectedPngSize !== undefined && (expectedOutput !== 'png' ||
      !Array.isArray(expectedPngSize) || expectedPngSize.length !== 2 ||
      expectedPngSize.some(size => !Number.isSafeInteger(size) || size < 1 || size > 0x7fffffff))) ||
    !['cold', 'warm', 'mixed'].includes(scenario.cacheState) ||
    typeof scenario.cacheDetails !== 'string' || !scenario.cacheDetails.trim() ||
    typeof scenario.buildConfiguration !== 'string' || !scenario.buildConfiguration.trim()
  ) {
    throw new Error(`invalid scenario ${name ?? '(unnamed)'}`);
  }
}

async function execute(binary, scenario, index, temporaryRoot) {
  const cwd = scenario.cwd ?? process.cwd();
  const temporary = await mkdtemp(path.join(temporaryRoot, 'sample-'));
  const output = path.join(temporary, 'render.png');
  const usagePath = path.join(temporary, 'usage.json');
  const stdoutPath = path.join(temporary, 'stdout.log');
  const stdout = await open(stdoutPath, 'w');
  const stderrFile = await open(path.join(temporary, 'stderr.log'), 'w+');
  const argv = scenario.argv.map(arg => arg.replaceAll('{output}', () => output).replaceAll('{index}', String(index)));
  const phases = [];
  const gauges = [];
  const errors = [];
  let timedOut = false;
  let usage = null;
  let pngSha256 = null;
  let pngSize = null;
  let pngBytes = null;
  const start = performance.now();
  const child = spawn(binary, [usagePath, ...argv], {
    cwd, detached: true, stdio: ['ignore', stdout.fd, stderrFile.fd],
  });
  const timer = setTimeout(() => {
    timedOut = true;
    if (child.pid) {
      try {
        process.kill(-child.pid, 'SIGKILL');
      } catch (error) {
        if (error.code !== 'ESRCH') {
          errors.push(error.message);
        }
      }
    }
  }, scenario.timeoutMs ?? 120_000);

  const result = await new Promise(resolve => {
    child.once('error', error => errors.push(error.message));
    child.once('close', (exitCode, signal) => resolve({ exitCode, signal }));
  });
  const wallMs = performance.now() - start;
  clearTimeout(timer);
  await stdout.close();
  const { size } = await stderrFile.stat();
  const stderrTail = Buffer.alloc(Math.min(size, 4000));
  await stderrFile.read(stderrTail, 0, stderrTail.length, size - stderrTail.length);
  await stderrFile.close();
  const stderr = stderrTail.toString('utf8');
  const lines = createInterface({ input: createReadStream(stdoutPath), crlfDelay: Infinity });
  for await (const line of lines) {
    if (line.startsWith(gaugePrefix)) {
      try {
        const {metric, value, afterRequest} = JSON.parse(line.slice(gaugePrefix.length));
        if (typeof metric !== 'string' || !metric.trim() || !Number.isFinite(value) || value < 0 ||
            !Number.isSafeInteger(afterRequest) || afterRequest < 0) {
          throw new Error('invalid metric, value or request count');
        }
        gauges.push({metric, value, afterRequest});
      } catch (error) {
        errors.push(`invalid gauge telemetry: ${error.message}`);
      }
      continue;
    }
    if (!line.startsWith(phasePrefix)) {
      continue;
    }
    try {
      const { phase, durationMs } = JSON.parse(line.slice(phasePrefix.length));
      if (typeof phase !== 'string' || !phase.trim() || !Number.isFinite(durationMs) || durationMs < 0) {
        throw new Error('invalid phase or duration');
      }
      phases.push({ phase, durationMs });
    } catch (error) {
      errors.push(`invalid phase telemetry: ${error.message}`);
    }
  }
  if (timedOut) {
    errors.push('command timed out');
  }
  if (result.exitCode !== 0) {
    errors.push(`command exited with ${result.signal ?? result.exitCode}`);
  }
  for (const phase of scenario.requiredPhases ?? []) {
    if (!phases.some(entry => entry.phase === phase)) {
      errors.push(`missing required phase ${phase}`);
    }
  }
  try {
    usage = JSON.parse(await readFile(usagePath, 'utf8'));
  } catch (error) {
    errors.push(`process usage unavailable: ${error.message}`);
  }
  if (scenario.expectedOutput === 'png' && !timedOut) {
    try {
      const png = await readFile(output);
      if (png.length < 45 || !png.subarray(0, 8).equals(pngSignature) || png.toString('ascii', 12, 16) !== 'IHDR') {
        throw new Error('invalid PNG header');
      }
      pngSize = [png.readUInt32BE(16), png.readUInt32BE(20)];
      pngBytes = png.length;
      pngSha256 = createHash('sha256').update(png).digest('hex');
      if (scenario.expectedPngSize?.some((size, axis) => size !== pngSize[axis])) {
        errors.push(`PNG size ${pngSize.join('×')} differs from expected ${scenario.expectedPngSize.join('×')}`);
      }
    } catch (error) {
      errors.push(`PNG unavailable: ${error.message}`);
    }
  }
  await rm(temporary, { recursive: true, force: true });
  return {
    index, status: errors.length ? 'failed' : 'passed', ...result, errors, stderr, phases, wallMs,
    ...usage, cpuPercentOfOneCore: usage ? (usage.userCpuMs + usage.systemCpuMs) / wallMs * 100 : null,
    pngSize, pngBytes, pngSha256,
    ...(gauges.length ? {gauges} : {}),
  };
}

async function measure(binary, scenario, temporaryRoot) {
  const warmups = [];
  for (let index = 0; index < (scenario.warmupInvocations ?? 0); index++) {
    warmups.push(await execute(binary, scenario, -index - 1, temporaryRoot));
  }
  const samples = [];
  let nextSample = 0;
  const start = performance.now();
  await Promise.all(Array.from({ length: scenario.concurrency ?? 1 }, async () => {
    while (nextSample < scenario.samples) {
      const index = nextSample++;
      samples[index] = await execute(binary, scenario, index, temporaryRoot);
    }
  }));
  const wallMs = performance.now() - start;
  const passed = samples.filter(sample => sample.status === 'passed');
  const timingsByPhase = new Map(standardPhases.map(phase => [phase, []]));
  for (const sample of passed) {
    for (const { phase, durationMs } of sample.phases) {
      if (!timingsByPhase.has(phase)) {
        timingsByPhase.set(phase, []);
      }
      timingsByPhase.get(phase).push(durationMs);
    }
  }
  return {
    scenario,
    attempted: samples.length,
    passed: passed.length,
    failed: samples.length - passed.length,
    successfulInvocationsPerSecond: passed.length / wallMs * 1000,
    batchWallMs: wallMs,
    wallMs: summarize(passed.map(sample => sample.wallMs)),
    peakRssKiB: summarize(passed.map(sample => sample.peakRssKiB)),
    cpuPercentOfOneCore: summarize(passed.map(sample => sample.cpuPercentOfOneCore)),
    phasesMs: Object.fromEntries([...timingsByPhase].map(([phase, values]) => [phase, summarize(values)])),
    warmups,
    samples,
  };
}

async function main() {
  const [configPath, reportPath] = process.argv.slice(2);
  if (!configPath || !reportPath || process.argv.length !== 4 || process.platform !== 'linux') {
    throw new Error('usage on Linux: node benchmarks/run.mjs CONFIG.json REPORT.json');
  }
  const config = JSON.parse(await readFile(configPath, 'utf8'));
  if (!Array.isArray(config.scenarios) || !config.scenarios.length) {
    throw new Error('config must contain one or more scenarios');
  }
  config.scenarios.forEach(validateScenario);
  const directory = await mkdtemp(path.join(os.tmpdir(), 'mirage-benchmark-'));
  try {
    const binary = path.join(directory, 'process-usage');
    const compiler = process.env.CXX || 'c++';
    execFileSync(compiler, [
      '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
      fileURLToPath(new URL('./process-usage.cpp', import.meta.url)), '-o', binary,
    ], { stdio: 'inherit' });
    const compilerVersionPath = path.join(directory, 'compiler-version.txt');
    const compilerVersion = await open(compilerVersionPath, 'w');
    try {
      execFileSync(compiler, ['--version'], { stdio: ['ignore', compilerVersion.fd, 'inherit'] });
    } finally {
      await compilerVersion.close();
    }
    const cpuModels = [...new Set(os.cpus().map(cpu => cpu.model))];
    const linuxStatus = await readFile('/proc/self/status', 'utf8');
    const report = {
      schemaVersion: 1,
      startedAt: new Date().toISOString(),
      hardware: {
        architecture: os.arch(), kernel: os.release(), cpuModels, logicalCpus: os.cpus().length,
        availableParallelism: os.availableParallelism(), totalMemoryBytes: os.totalmem(),
        cpuAffinity: linuxStatus.match(/^Cpus_allowed_list:\s*(.+)$/m)?.[1] ?? null,
      },
      nodeVersion: process.version,
      supervisorCompiler: (await readFile(compilerVersionPath, 'utf8')).split('\n', 1)[0],
      results: [],
    };
    for (const scenario of config.scenarios) {
      report.results.push(await measure(binary, scenario, directory));
    }
    await mkdir(path.dirname(path.resolve(reportPath)), { recursive: true });
    await writeFile(reportPath, JSON.stringify(report, null, 2) + '\n');
    if (report.results.some(result => result.failed > 0 || result.warmups.some(sample => sample.status === 'failed'))) {
      process.exitCode = 1;
    }
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
