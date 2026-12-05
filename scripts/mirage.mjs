#!/usr/bin/env node
import {createHash} from 'node:crypto';
import {createReadStream} from 'node:fs';
import {
  access, chmod, mkdir, mkdtemp, readFile, realpath, rename, rm, symlink, writeFile,
} from 'node:fs/promises';
import {constants} from 'node:fs';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {basename, dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';

const project = fileURLToPath(new URL('..', import.meta.url));
const upstream = resolve(process.env.MIRAGE_RN_ROOT ?? '.build/react-native');
const runtimeHome = resolve(process.env.MIRAGE_RUNTIME_HOME ?? '.build/runtimes');
const revision = /^FANTOM_REVISION=([0-9a-f]{40})$/m.exec(
  await readFile(join(project, 'scripts/fantom.env'), 'utf8'),
)[1];

const usage = `Usage:
  mirage.mjs install --version vX.Y.Z
  mirage.mjs install --archive PATH --checksum PATH
  mirage.mjs session --fixture device|DIRECTORY --output DIRECTORY [--encoding fast|baseline]
    [--profile PRESET|PATH.json] [--mode device|screen|component] [--size WIDTHxHEIGHT] [--density SCALE]
    [--font-manifest PATH.json]
  mirage.mjs render --fixture device|DIRECTORY --output PATH.png
    [--profile PRESET|PATH.json] [--mode device|screen|component] [--size WIDTHxHEIGHT]
    [--density SCALE] [--font-manifest PATH.json] [--layout PATH.json] [--diagnostics PATH.json]`;

async function run(program, args, env, nativeLog) {
  const child = spawn(program, args, {
    env,
    stdio: nativeLog ? ['ignore', 'pipe', 'pipe'] : 'inherit',
  });
  if (nativeLog) {
    createInterface({input: child.stdout}).on('line', nativeLog);
    createInterface({input: child.stderr}).on('line', nativeLog);
  }
  return new Promise((done, fail) => {
    child.on('error', fail);
    child.on('close', code => done(code ?? 1));
  });
}

async function command(program, args, env) {
  if (await run(program, args, env) !== 0) {
    throw new Error(`${program} failed`);
  }
}

async function install(values) {
  if (process.platform !== 'linux' || process.arch !== 'x64') {
    throw new Error('Precompiled Mirage requires Linux x86-64.');
  }
  const {version, archive: localArchive, checksum: localChecksum} = values;
  const tagged = version !== undefined;
  if (tagged ? localArchive || localChecksum : !localArchive || !localChecksum) {
    throw new Error('Specify a release version or a local archive with a checksum file.');
  }
  if (tagged && !/^v\d+\.\d+\.\d+(?:-[a-zA-Z0-9]+(?:[.-][a-zA-Z0-9]+)*)?$/.test(version)) {
    throw new Error('Expected a Mirage release tag such as v0.1.0.');
  }
  await mkdir(runtimeHome, {recursive: true});
  const staging = await mkdtemp(join(runtimeHome, '.install-'));
  try {
    const asset = `mirage-runtime-${version}-linux-x86_64.tar.gz`;
    const archive = tagged ? join(staging, asset) : resolve(localArchive);
    const checksum = tagged ? `${archive}.sha256` : resolve(localChecksum);
    if (tagged) {
      const base = `https://github.com/dannyyy-jimenez/react-native-mirage/releases/download/${version}/${asset}`;
      for (const [url, path] of [[`${base}.sha256`, checksum], [base, archive]]) {
        await command('curl', ['--fail', '--silent', '--show-error', '--location',
          '--proto', '=https', '--proto-redir', '=https', '--output', path, url]);
      }
    }
    const match = /^([0-9a-f]{64})(?: [ *][^\r\n]+)?$/.exec(
      (await readFile(checksum, 'utf8')).trim(),
    );
    const hash = createHash('sha256');
    for await (const chunk of createReadStream(archive)) hash.update(chunk);
    if (!match || match[1] !== hash.digest('hex')) {
      throw new Error('Mirage runtime archive SHA-256 does not match.');
    }
    const packageRoot = join(staging, 'runtime');
    await mkdir(packageRoot);
    await command('python3', [join(project, 'scripts/unpack-runtime.py'), archive, packageRoot]);
    const metadata = await readFile(join(packageRoot, 'build-metadata.txt'), 'utf8');
    if (!metadata.split('\n').includes(`react_native_revision=${revision}`)) {
      throw new Error('Runtime was built against a different Fantom revision.');
    }
    for (const binary of ['fantom_tester', 'libhermesvm.so', 'libjsi.so']) {
      await chmod(join(packageRoot, binary), 0o755);
    }

    const env = {...process.env, MIRAGE_RN_ROOT: upstream};
    const dependencies = join(upstream, 'node_modules/.yarn-integrity');
    if (!await access(dependencies, constants.R_OK).then(() => true, () => false)) {
      await command(join(project, 'scripts/build-linux.sh'), ['--deps-only'], env);
    }
    let checkout;
    const gitStatus = await run('git', ['-C', upstream, 'rev-parse', 'HEAD'], env, line => {
      if (/^[0-9a-f]{40}$/.test(line)) checkout = line;
    });
    if (gitStatus !== 0 || checkout !== revision) {
      throw new Error('The JavaScript checkout does not match the pinned Fantom revision.');
    }
    const patch = join(project, 'runtime/fantom-runtime-path.patch');
    const git = ['-C', upstream, 'apply'];
    if (await run('git', [...git, '--reverse', '--check', patch], env, () => {}) !== 0) {
      await command('git', [...git, patch], env);
    }
    let missingLibrary = false;
    const linkage = await run('ldd', [join(packageRoot, 'fantom_tester')], {
      ...env,
      LD_LIBRARY_PATH: [packageRoot, env.MIRAGE_RUNTIME_LIBRARY_PATH].filter(Boolean).join(':'),
    }, line => {
      if (line.includes('not found')) {
        missingLibrary = true;
        console.error(line.trim());
      }
    });
    if (linkage !== 0 || missingLibrary) {
      throw new Error('Runtime dependencies are missing. Use Ubuntu 22.04 with libicu70 and libstdc++6, or equivalent ABI-compatible libraries.');
    }

    // Publish the package and switch the selection only after verification.
    const destination = join(runtimeHome, basename(staging).replace('.install-', 'runtime-'));
    await rename(packageRoot, destination);
    const selection = join(staging, 'current');
    await symlink(destination, selection);
    await rename(selection, join(runtimeHome, 'current'));
    console.log(`Installed Mirage runtime in ${destination}`);
  } finally {
    await rm(staging, {recursive: true, force: true});
  }
}

async function render(values) {
  const {output, layout, diagnostics} = values;
  const result = {schemaVersion: 1, status: 'failed', diagnostics: []};
  const report = (code, message) => {
    if (!result.diagnostics.some(entry => entry.code === code)) {
      result.diagnostics.push({code, message});
      console.error(message);
    }
  };
  const paths = [output, layout, diagnostics].filter(Boolean).map(path => resolve(path));
  if (new Set(paths).size !== paths.length) {
    throw new Error('PNG, layout and diagnostics require separate output files.');
  }
  if (diagnostics && !diagnostics.endsWith('.json')) {
    throw new Error('Diagnostics output must be a .json file.');
  }
  try {
    await renderFixture(values, report, result);
  } catch (error) {
    if (!result.diagnostics.length) report('RENDER_FAILED', error.message);
    throw error;
  } finally {
    if (diagnostics) await writeJson(diagnostics, result);
  }
}

async function writeJson(path, value) {
  await mkdir(dirname(resolve(path)), {recursive: true});
  await writeFile(path, `${JSON.stringify(value, null, 2)}\n`);
}

async function deviceEnvironment({fixture, profile, mode, size, density, 'font-manifest': fontManifest}) {
  if (fixture !== 'device') {
    await access(join(resolve(fixture), 'index.js'), constants.R_OK).catch(() => {
      throw new Error('Fixture entry is missing. Supply a directory with a readable index.js.');
    });
  }
  const runtime = await realpath(join(runtimeHome, 'current')).catch(() => {
    throw new Error('No precompiled runtime selected. Run mirage.mjs install first.');
  });
  const env = {
    ...process.env,
    MIRAGE_RN_ROOT: upstream,
    MIRAGE_RUNTIME_ROOT: runtime,
    MIRAGE_RENDER_MODE: mode,
    MIRAGE_DEVICE_PROFILE: profile ?? join(project, 'profiles/iphone-16-pro.json'),
    MIRAGE_COMPONENT_SIZE: size ?? '',
    MIRAGE_WARM_RENDERS: '1',
  };
  delete env.MIRAGE_PIXEL_DENSITY;
  if (density !== undefined) env.MIRAGE_PIXEL_DENSITY = density;
  if (fontManifest !== undefined) env.MIRAGE_FONT_MANIFEST = resolve(fontManifest);
  return env;
}

async function session({fixture, output, profile, mode = 'device', size, density, encoding, 'font-manifest': fontManifest}) {
  if (!fixture || !output || !['device', 'screen', 'component'].includes(mode) ||
      (mode === 'component' ? !size : size !== undefined)) {
    throw new Error('Expected a fixture, output directory, valid mode and component size where applicable.');
  }
  const env = await deviceEnvironment({fixture, profile, mode, size, density, 'font-manifest': fontManifest});
  if (encoding !== undefined) {
    if (!['fast', 'baseline'].includes(encoding)) throw new Error('Expected fast or baseline encoding.');
    env.MIRAGE_PREVIEW_ENCODING = encoding;
  }
  const status = await run(join(project, 'scripts/render.sh'), ['--session', output, fixture], env);
  if (status !== 0) throw new Error('Persistent Fantom session failed.');
}

async function renderFixture({fixture, output, profile, mode = 'device', size, density, layout, 'font-manifest': fontManifest}, report, result) {
  if (!fixture || !output?.endsWith('.png') ||
      !['device', 'screen', 'component'].includes(mode) ||
      (mode === 'component' ? !size : size !== undefined) ||
      (layout && !layout.endsWith('.json'))) {
    throw new Error('Expected a fixture, PNG output, valid mode and component size where applicable.');
  }
  const env = await deviceEnvironment({fixture, profile, mode, size, density, 'font-manifest': fontManifest});
  delete env.MIRAGE_REPORT_LAYOUT;
  if (layout !== undefined) env.MIRAGE_REPORT_LAYOUT = '1';
  let layoutJson;
  const status = await run(join(project, 'scripts/render.sh'), [output, fixture], env, line => {
    const marker = line.indexOf('MIRAGE_LAYOUT ');
    if (layout && marker !== -1) {
      layoutJson = line.slice(marker + 'MIRAGE_LAYOUT '.length);
    } else {
      console.error(line);
    }
    if (/Font manifest paths must|Expected a version 1 font manifest|Font \d+ (?:requires|must be|failed SHA-256)/.test(line)) {
      report('INVALID_FONT_MANIFEST', 'Font manifest validation failed. Check paths, face metadata, and SHA-256 values.');
    } else if (/Fantom screenshots support local PNG/.test(line)) {
      report('UNSUPPORTED_ASSET', 'Unsupported asset source. Use a local PNG fixture or a PNG data URI.');
    } else if (/Cannot decode Fantom PNG|could not find a bundled file|Unable to resolve module .*\.(?:png|jpe?g|svg|gif|webp)/i.test(line)) {
      report('ASSET_UNAVAILABLE', 'Missing, unreadable or unsupported image asset. Fantom requires a decodable PNG.');
    }
  });
  if (status !== 0) throw new Error('Fantom render failed; inspect the preceding runtime diagnostics.');
  result.png = resolve(output);
  if (layout) {
    try {
      const tree = JSON.parse(layoutJson);
      if (!Object.keys(tree?.props ?? {}).some(key => key.startsWith('layoutMetrics-'))) {
        throw new Error('Runtime did not expose Fabric layout metrics.');
      }
      await writeJson(layout, tree);
      result.layout = resolve(layout);
    } catch (error) {
      report('LAYOUT_UNAVAILABLE', `PNG rendered, but layout output is unavailable. ${error.message}`);
      throw error;
    }
  }
  result.status = 'rendered';
  report('PARTIAL_NATIVE_COVERAGE', 'Native chrome, shadows, unsupported native views and platform effects may be absent. See SUPPORTED_FEATURES.md.');
  console.log(resolve(output));
}

const [subcommand, ...args] = process.argv.slice(2);
const handlers = {install, render, session};
const flags = {
  install: ['version', 'archive', 'checksum'],
  session: ['fixture', 'output', 'profile', 'mode', 'size', 'density', 'encoding', 'font-manifest'],
  render: ['fixture', 'output', 'profile', 'mode', 'size', 'density', 'font-manifest', 'layout', 'diagnostics'],
};
try {
  if (!subcommand || subcommand === '--help') {
    console.log(usage);
  } else if (Object.hasOwn(handlers, subcommand)) {
    if (args.length === 1 && args[0] === '--help') {
      console.log(usage);
    } else {
      const options = Object.fromEntries(flags[subcommand].map(name => [name, {type: 'string'}]));
      const {values} = parseArgs({args, options});
      await handlers[subcommand](values);
    }
  } else {
    throw new Error(`Unknown command: ${subcommand}\n${usage}`);
  }
} catch (error) {
  console.error(`Mirage: ${error.message}`);
  process.exitCode = 1;
}
