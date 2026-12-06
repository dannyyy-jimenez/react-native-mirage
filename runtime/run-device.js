const React = require('react');
const RN = require('react-native');
const Fantom = require('@react-native/fantom');
const {DeviceChrome, registerClockFont} = require('./mirage-device-chrome');
const {ProfileSafeAreaProvider} = require('./mirage-safe-area');

const zeroInsets = {top: 0, right: 0, bottom: 0, left: 0};

function configure(profile) {
  const {Platform, Appearance, I18nManager} = RN;
  const {platform, osVersion, locale, layoutDirection} = profile;
  const version = platform === 'ios' ? osVersion : profile.androidApiLevel;
  Platform.OS = platform;
  Platform.select = choices => platform in choices ? choices[platform] :
    'native' in choices ? choices.native : choices.default;
  Object.defineProperty(Platform, 'Version', {configurable: true, get: () => version});
  Platform.__constants = {...Platform.constants,
    Version: version, Release: osVersion, osVersion, systemName: platform === 'ios' ? 'iOS' : 'Android',
    interfaceIdiom: 'phone', forceTouchAvailable: false, Model: profile.id};
  Appearance.getColorScheme = () => profile.appearance;
  const constants = {...I18nManager.getConstants(), isRTL: layoutDirection === 'rtl', localeIdentifier: locale};
  I18nManager.getConstants = () => constants;
  I18nManager.isRTL = constants.isRTL;

  globalThis.__MIRAGE_DEVICE_PROFILE__ = profile;
  globalThis.__MIRAGE_INITIAL_WINDOW_METRICS__ = {
    frame: profile.window, insets: profile.safeAreaInsets,
  };
}

function setDimensions(profile) {
  const metrics = {scale: profile.pixelDensity, fontScale: profile.fontScale};
  RN.Dimensions.set({
    screen: {width: profile.screen.width, height: profile.screen.height, ...metrics},
    window: {width: profile.window.width, height: profile.window.height, ...metrics},
  });
}

exports.createCapture = function createCapture({profile, mode, viewport}, getFixture, flushNativeEvents = false) {
  configure(profile);
  setDimensions(profile);
  if (mode === 'device' && profile.platform === 'ios' &&
      profile.systemChrome.rendering === 'modeled' && profile.statusBar.visible) {
    registerClockFont();
  }
  const Fixture = getFixture();
  return (output, record, reportLayout = false) => {
    let started = record ? performance.now() : 0;
    const root = Fantom.createRoot({viewportWidth: viewport.width, viewportHeight: viewport.height,
      devicePixelRatio: profile.pixelDensity, fontScale: profile.fontScale});
    if (record) record('surface_prepare', performance.now() - started);
    try {
      setDimensions(profile);
      const modeFrame = mode === 'component' ? {x: 0, y: 0, ...viewport} : profile.window;
      const insets = mode === 'component' ? zeroInsets : profile.safeAreaInsets;
      const windowStyle = mode === 'device' ? {
        position: 'absolute', left: profile.window.x, top: profile.window.y,
        width: profile.window.width, height: profile.window.height,
      } : {flex: 1};
      // The root scope sets Yoga direction. The window wrapper keeps its physical screen origin.
      if (record) started = performance.now();
      Fantom.runTask(() => root.render(
        React.createElement(RN.View, {style: {flex: 1, direction: 'ltr'}},
          React.createElement(RN.View, {style: [windowStyle, {direction: profile.layoutDirection}]},
            React.createElement(ProfileSafeAreaProvider, {initialMetrics: {insets, frame: modeFrame}},
              React.createElement(Fixture, {deviceProfile: profile, renderMode: mode}))),
          mode === 'device' && profile.systemChrome.rendering === 'modeled'
            ? React.createElement(DeviceChrome, {profile}) : null)));
      if (flushNativeEvents) Fantom.flushAllNativeEvents();
      if (record) {
        record('sync_render_and_mount', performance.now() - started);
        started = performance.now();
      }
      const screenshot = root.takeScreenshot();
      if (record) {
        record('rasterization', performance.now() - started);
        started = performance.now();
      }
      screenshot.saveToFile(output);
      if (record) record('png_encode_and_write', performance.now() - started);
      if (reportLayout) {
        const tree = root.getRenderedOutput({includeRoot: true, includeLayoutMetrics: true}).toJSON();
        console.log('MIRAGE_LAYOUT ' + JSON.stringify(tree));
      }
    } finally {
      if (record) started = performance.now();
      root.destroy();
      if (record) record('surface_teardown', performance.now() - started);
    }
  };
};
