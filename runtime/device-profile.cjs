const fs = require('node:fs');

function loadProfile(file, densityOverride, mode, componentSize) {
  const profile = JSON.parse(fs.readFileSync(file, 'utf8'));
  const {
    schemaVersion, id, platform, osVersion, screen, window, fontScale,
    safeAreaInsets, orientation, appearance, locale, layoutDirection, statusBar,
    systemChrome, androidApiLevel,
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
      systemChrome?.rendering !== 'transparent') {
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
