import assert from 'node:assert/strict';
import {execFile} from 'node:child_process';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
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
    env.MIRAGE_DEVICE_PROFILE = JSON.stringify({
      ...profile,
      platform,
      osVersion: '15',
      androidApiLevel: 35,
    });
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
