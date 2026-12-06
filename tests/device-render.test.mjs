import assert from 'node:assert/strict';
import {execFile} from 'node:child_process';
import {mkdir, mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {test} from 'node:test';
import {fileURLToPath} from 'node:url';
import {promisify} from 'node:util';

const run = promisify(execFile);
const project = fileURLToPath(new URL('../', import.meta.url));
const portraitProfile = join(project, 'profiles', 'iphone-16-pro.json');
const colors = {
  viewport: [16, 24, 32, 255],
  iosHeader: [37, 75, 154, 255],
  androidHeader: [40, 120, 72, 255],
  completed: [245, 176, 65, 255],
  remaining: [173, 185, 210, 255],
  body: [243, 246, 251, 255],
  marker: [198, 66, 54, 255],
  footer: [23, 36, 66, 255],
};
const viewportWidth = 402;
const viewportHeight = 874;
const safeTop = 62;
const safeBottom = 34;
const bodyTop = safeTop + 56 + 12;

// Keep PNG decoding in Pillow, which the standalone fidelity harness already uses.
const decode = [
  'import struct, sys',
  'from PIL import Image',
  'with Image.open(sys.argv[1]) as png:',
  '    if png.format != "PNG":',
  '        raise ValueError("expected a PNG")',
  '    rgba = png.convert("RGBA")',
  '    sys.stdout.buffer.write(struct.pack(">II", *rgba.size))',
  '    sys.stdout.buffer.write(rgba.tobytes())',
].join('\n');

async function render(density, platform, output) {
  const env = {
    ...process.env,
    MIRAGE_RENDER_MODE: 'device',
    MIRAGE_PIXEL_DENSITY: String(density),
    MIRAGE_WARM_RENDERS: '1',
  };
  delete env.MIRAGE_DEVICE_PROFILE;
  if (platform === 'android') {
    const profile = JSON.parse(await readFile(portraitProfile, 'utf8'));
    const androidProfile = join(output, '..', 'android.json');
    await writeFile(androidProfile, JSON.stringify({...profile, platform, osVersion: '15', androidApiLevel: 35}));
    env.MIRAGE_DEVICE_PROFILE = androidProfile;
  }
  await run(join(project, 'scripts', 'render.sh'), [output, 'device'], {
    cwd: project,
    env,
  });
  const {stdout} = await run(process.env.MIRAGE_PYTHON || 'python3',
    ['-c', decode, output], {encoding: 'buffer', maxBuffer: 16 * 1024 * 1024});
  return {width: stdout.readUInt32BE(0), height: stdout.readUInt32BE(4), pixels: stdout.subarray(8)};
}

function checkGeometry({width, height, pixels}, density, platform) {
  const px = dp => Math.round(dp * density);
  assert.deepEqual([width, height], [viewportWidth * density, viewportHeight * density]);
  assert.equal(pixels.length, width * height * 4);
  const at = (x, y, color, description) => {
    assert.ok(x >= 0 && x < width && y >= 0 && y < height);
    const index = (y * width + x) * 4;
    assert.deepEqual([...pixels.subarray(index, index + 4)], color,
      `${description} at (${x}, ${y})`);
  };

  const header = platform === 'ios' ? colors.iosHeader : colors.androidHeader;
  at(0, px(safeTop) - 1, colors.viewport, 'Last pixel of the top safe area');
  at(0, px(safeTop), header, 'First pixel of the platform-specific header');
  at(width - 1, px(safeTop + 56) - 1, header, 'Header spans the entire safe width');
  const seam = px(viewportWidth / 3);
  at(seam - 1, px(safeTop + 60), colors.completed, 'Last pixel of the flex:1 progress segment');
  at(seam, px(safeTop + 60), colors.remaining, 'First pixel of the flex:2 progress segment');

  const markerLeft = px(12.25);
  const markerRight = px(12.25 + 6.5);
  const markerTop = px(bodyTop + 1.25);
  const markerBottom = px(bodyTop + 1.25 + 7.5);
  at(markerLeft - 1, markerTop, colors.body, 'Pixel before the rounded marker left edge');
  at(markerLeft, markerTop, colors.marker, 'First pixel inside the rounded marker');
  at(markerRight - 1, markerBottom - 1, colors.marker, 'Last pixel inside the rounded marker');
  at(markerRight, markerBottom - 1, colors.body, 'Pixel after the rounded marker right edge');
  at(markerLeft, markerTop - 1, colors.body, 'Pixel above the rounded marker');
  at(markerLeft, markerBottom, colors.body, 'Pixel below the rounded marker');

  const safeEnd = px(viewportHeight - safeBottom);
  at(width - 1, safeEnd - 1, colors.footer, 'Last pixel of the footer');
  at(width - 1, safeEnd, colors.viewport, 'First pixel of the bottom safe area');
}

for (const [platform, density] of [['ios', 1], ['ios', 2], ['ios', 3], ['android', 2]]) {
  test(`device fixture paints expected ${platform} geometry at ${density}x`, async (context) => {
    const directory = await mkdtemp(join(tmpdir(), 'mirage-device-test-'));
    context.after(() => rm(directory, {recursive: true, force: true}));
    const image = await render(density, platform, join(directory, 'device.png'));
    checkGeometry(image, density, platform);
  });
}

test('all modes preserve profile metrics and resolve fixture platform files', async (context) => {
  const directory = await mkdtemp(join(tmpdir(), 'mirage-device-modes-'));
  context.after(() => rm(directory, {recursive: true, force: true}));
  const fixture = join(directory, 'fixture');
  await mkdir(fixture);
  await writeFile(join(fixture, 'branch.ios.js'), "module.exports = 'ios';");
  await writeFile(join(fixture, 'branch.android.js'), "module.exports = 'android';");
  await writeFile(join(fixture, 'index.js'), `
    const React = require('react');
    const {Dimensions, PixelRatio, Platform, View, useWindowDimensions, useColorScheme} = require('react-native');
    const {useSafeAreaInsets} = require('react-native-safe-area-context');
    if (Dimensions.get('window').width !== 380 || Dimensions.get('screen').width !== 402 ||
        PixelRatio.get() !== 2 || PixelRatio.getFontScale() !== 1.2 || Platform.OS !== 'ios' ||
        Platform.Version !== '27.0' || Platform.select({ios:1, android:2}) !== 1 ||
        require('./branch') !== 'ios') throw new Error('Profile not available before fixture import.');
    exports.default = function Fixture({renderMode}) {
      const window = useWindowDimensions();
      const insets = useSafeAreaInsets();
      if (window.width !== 380 || window.height !== 820 || window.scale !== 2 ||
          window.fontScale !== 1.2 || insets.top !== (renderMode === 'component' ? 0 : 62) ||
          useColorScheme() !== 'dark') {
        throw new Error('Mismatched hook metrics.');
      }
      return React.createElement(View, {style:{flex:1, width:'50%', backgroundColor:'#417BCD'}});
    };
  `);
  const profile = JSON.parse(await readFile(portraitProfile, 'utf8'));
  const filename = join(directory, 'profile.json');
  await writeFile(filename, JSON.stringify({...profile, appearance: 'dark', fontScale: 1.2,
    window: {x: 11, y: 24, width: 380, height: 820}}));
  for (const [mode, width, height, left, top, filledWidth] of [
    ['component', 246, 160, 0, 0, 123],
    ['screen', 760, 1640, 0, 0, 380],
    ['device', 804, 1748, 22, 48, 380],
  ]) {
    const png = join(directory, mode + '.png');
    await run(join(project, 'scripts', 'render.sh'), [png, fixture], {
      cwd: project,
      env: {...process.env, MIRAGE_RENDER_MODE: mode, MIRAGE_PIXEL_DENSITY: '2',
        MIRAGE_DEVICE_PROFILE: filename, MIRAGE_COMPONENT_SIZE: '123x80', MIRAGE_WARM_RENDERS: '1'},
    });
    const {stdout} = await run(process.env.MIRAGE_PYTHON || 'python3',
      ['-c', decode, png], {encoding: 'buffer', maxBuffer: 16 * 1024 * 1024});
    assert.deepEqual([stdout.readUInt32BE(0), stdout.readUInt32BE(4)], [width, height]);
    const alpha = (x, y) => stdout[8 + (y * width + x) * 4 + 3];
    assert.equal(alpha(left, top), 255);
    assert.equal(alpha(left + filledWidth - 1, top), 255);
    assert.equal(alpha(left + filledWidth, top), 0);
    if (top) assert.equal(alpha(left, top - 1), 0);
  }
});

test('named device preset paints Android gesture chrome at native density', async (context) => {
  const directory = await mkdtemp(join(tmpdir(), 'mirage-chrome-test-'));
  context.after(() => rm(directory, {recursive: true, force: true}));
  const fixture = join(directory, 'fixture');
  await mkdir(fixture);
  await writeFile(join(fixture, 'index.js'), `
    const React = require('react');
    const {View} = require('react-native');
    exports.default = () => React.createElement(View, {style: {flex: 1, backgroundColor: '#ffffff'}});
  `);
  const {android} = await import('../runtime/devices.cjs').then(module => module.default);
  const output = await android.reference15.render(fixture, {output: join(directory, 'android.png')});
  await run(process.env.MIRAGE_PYTHON || 'python3', ['-c', [
    'from PIL import Image',
    'import sys',
    'image = Image.open(sys.argv[1]).convert("RGB")',
    'assert image.size == (1206, 2622)',
    'assert image.getpixel((603, 2589)) == (95, 99, 104)',
    'assert image.getpixel((603, 2560)) == (255, 255, 255)',
    'assert image.getpixel((603, 1200)) == (255, 255, 255)',
  ].join('\n'), output]);
});

test('app safe-area provider retains flex geometry and Metro selects the matching local asset', async context => {
  const directory = await mkdtemp(join(tmpdir(), 'mirage-ecosystem-'));
  context.after(() => rm(directory, {recursive: true, force: true}));
  for (const [density, assetColor] of [[1, [249, 153, 60, 255]], [3, [32, 188, 184, 255]]]) {
    const png = join(directory, `ecosystem-${density}.png`);
    await run(join(project, 'scripts', 'render.sh'), [png, 'fixtures/ecosystem'], {
      cwd: project,
      env: {...process.env, MIRAGE_DEVICE_PROFILE: portraitProfile, MIRAGE_RENDER_MODE: 'component',
        MIRAGE_PIXEL_DENSITY: String(density), MIRAGE_COMPONENT_SIZE: '160x110', MIRAGE_WARM_RENDERS: '1'},
    });
    const {stdout} = await run(process.env.MIRAGE_PYTHON || 'python3',
      ['-c', decode, png], {encoding: 'buffer', maxBuffer: 16 * 1024 * 1024});
    const width = stdout.readUInt32BE(0);
    assert.deepEqual([width, stdout.readUInt32BE(4)], [160 * density, 110 * density]);
    const pixel = (x, y) => {
      const offset = 8 + (y * width + x) * density * 4;
      return [...stdout.subarray(offset, offset + 4)];
    };
    assert.deepEqual(pixel(119, 5), [245, 241, 233, 255], 'provider flex box reaches the sibling');
    assert.deepEqual(pixel(120, 5), [36, 77, 203, 255], 'sibling begins at the expected Yoga position');
    assert.deepEqual(pixel(5, 11), [198, 48, 68, 255], 'top tile honors inset plus numeric padding');
    assert.deepEqual(pixel(5, 31), [28, 129, 92, 255], 'bottom tile honors the same container');
    assert.deepEqual(pixel(8, 62), assetColor, 'Metro chooses the local PNG for this density');
  }
});
