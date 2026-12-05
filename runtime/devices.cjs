const {execFile} = require('node:child_process');
const {resolve} = require('node:path');
const {promisify} = require('node:util');

const renderFile = promisify(execFile);
const project = resolve(__dirname, '..');

function device(profile) {
  return Object.freeze({
    async render(fixture, {output}) {
      const file = resolve(output);
      const env = {...process.env, MIRAGE_DEVICE_PROFILE: profile, MIRAGE_RENDER_MODE: 'device'};
      delete env.MIRAGE_PIXEL_DENSITY;
      await renderFile(resolve(project, 'scripts/render.sh'), [file, fixture], {
        env,
      });
      return file;
    },
  });
}

module.exports = Object.freeze({
  ios: Object.freeze({iphone16Pro: device('ios.iphone16Pro')}),
  android: Object.freeze({reference15: device('android.reference15')}),
});
