const fs = require('node:fs');
const path = require('node:path');

const devicePresets = new Map([
  ['ios.iphone16Pro', 'iphone-16-pro-chrome.json'],
  ['android.reference15', 'android-15-reference-chrome.json'],
]);

function validChrome(profile) {
  const {platform, screen, orientation, systemChrome} = profile;
  if (systemChrome?.rendering === 'transparent') return true;
  const preset = platform === 'ios' ? 'iphone-16-pro' : 'android-15-reference';
  return systemChrome?.rendering === 'modeled' && systemChrome.preset === preset &&
    orientation === 'portrait' && screen.width === 402 && screen.height === 874 &&
    typeof systemChrome.time === 'string' && /^(?:[1-9]|1[0-2]):[0-5]\d$/.test(systemChrome.time);
}

function loadProfile(file, densityOverride, mode, componentSize) {
  const preset = devicePresets.get(file);
  const profilePath = preset ? path.join(__dirname, '../profiles', preset) : file;
  const profile = JSON.parse(fs.readFileSync(profilePath, 'utf8'));
  const {
    schemaVersion, id, platform, osVersion, screen, window, fontScale,
    safeAreaInsets, orientation, appearance, locale, layoutDirection, statusBar,
    androidApiLevel,
  } = profile;
  const pixelDensity = densityOverride == null ? profile.pixelDensity : Number(densityOverride);
  const positive = value => Number.isFinite(value) && value > 0;
  const nonnegative = value => Number.isFinite(value) && value >= 0;
  if (schemaVersion !== 1 || typeof id !== 'string' || !id ||
      !['ios', 'android'].includes(platform) || typeof osVersion !== 'string' || !osVersion ||
      (platform === 'android' && !(Number.isSafeInteger(androidApiLevel) && androidApiLevel > 0)) ||
      !positive(screen?.width) || !positive(screen?.height) ||
      !positive(window?.width) || !positive(window?.height) ||
      !nonnegative(window?.x) || !nonnegative(window?.y) ||
      window.x + window.width > screen.width || window.y + window.height > screen.height ||
      !positive(pixelDensity) || !positive(fontScale) ||
      !['top', 'right', 'bottom', 'left'].every(edge => nonnegative(safeAreaInsets?.[edge])) ||
      safeAreaInsets.left + safeAreaInsets.right >= window.width ||
      safeAreaInsets.top + safeAreaInsets.bottom >= window.height ||
      !['portrait', 'landscape'].includes(orientation) ||
      (orientation === 'portrait' ? screen.width > screen.height : screen.width < screen.height) ||
      !['light', 'dark'].includes(appearance) ||
      typeof locale !== 'string' || !locale || !['ltr', 'rtl'].includes(layoutDirection) ||
      typeof statusBar?.visible !== 'boolean' || !nonnegative(statusBar?.height) ||
      statusBar.height > window.height || !['default', 'dark-content', 'light-content'].includes(statusBar?.style) ||
      !validChrome(profile)) {
    throw new Error('Invalid DeviceProfile v1 values.');
  }
  Intl.getCanonicalLocales(locale);
  if (!['component', 'screen', 'device'].includes(mode)) {
    throw new Error('MIRAGE_RENDER_MODE must be component, screen, or device.');
  }
  let viewport = mode === 'device' ? screen : window;
  if (mode === 'component') {
    const size = /^(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)$/.exec(componentSize ?? '');
    if (!size || !positive(Number(size[1])) || !positive(Number(size[2]))) {
      throw new Error('Component mode requires MIRAGE_COMPONENT_SIZE=WIDTHxHEIGHT.');
    }
    viewport = {width: Number(size[1]), height: Number(size[2])};
  }
  if (Math.ceil(viewport.width * pixelDensity) * Math.ceil(viewport.height * pixelDensity) > 64 * 1024 * 1024) {
    throw new Error('Viewport exceeds Fantom’s 64 Mi-pixel screenshot limit.');
  }
  return {profile: {...profile, pixelDensity}, mode, viewport};
}

module.exports = {loadProfile};
