const React = require('react');
const {Image, Text, View} = require('react-native');

function block(x, y, width, height, color, radius = 0, extra = {}) {
  return React.createElement(View, {key: JSON.stringify([x, y, width, height]), style: {
    position: 'absolute', left: x, top: y, width, height, backgroundColor: color,
    borderRadius: radius, ...extra,
  }});
}

// Strokes are drawn by Fantom at the selected profile density.
function wifi(x, y, color) {
  return [
    ...[18, 12, 6].map((size, index) => block(
      x + (18 - size) / 2, y + index * 4, size, size, 'transparent', size / 2,
      {borderWidth: 2, borderColor: 'transparent', borderTopColor: color},
    )),
    block(x + 7.5, y + 10.5, 3, 3, color, 1.5),
  ];
}

function statusIcon(key, source, color, left, top, width, height) {
  return React.createElement(Image, {key, source,
    resizeMode: 'stretch',
    style: {position: 'absolute', left, top, width, height, tintColor: color}});
}

exports.registerClockFont = function registerClockFont() {
  const NativeFantom = require('../packages/react-native/src/private/testing/fantom/specs/NativeFantom').default;
  const font = require('./MirageClock.ttf');
  NativeFantom.registerFont(Image.resolveAssetSource(font).uri);
};

function iosStatus(color) {
  return [
    ...[6, 9, 12, 14].map((height, index) => block(285 + index * 5.7, 40 - height, 3.4, height, color, 1.5)),
    statusIcon('wifi', require('./wifi-ios.png'), color, 935 / 3, 71 / 3, 22, 17),
    block(340.5, 25.2, 26.5, 13.7, color, 4),
    statusIcon('battery-cap', require('./battery-ios.png'), color, 1102 / 3, 88 / 3, 8 / 3, 17 / 3),
  ];
}

function androidStatus(color) {
  return [
    block(44, 7, 10, 10, 'transparent', 1, {borderWidth: 1, borderColor: color}),
    block(46, 6, 10, 10, 'transparent', 1, {borderWidth: 1, borderColor: color}),
    ...wifi(329, 6, color),
    block(346.5, 6, 12, 12, 'transparent', 0, {borderBottomWidth: 12,
      borderLeftWidth: 12, borderBottomColor: color, borderLeftColor: 'transparent'}),
    block(366, 7, 7.5, 11, color, 1),
    block(368, 5.5, 3.5, 2, color, 0.5),
  ];
}

exports.DeviceChrome = function DeviceChrome({profile}) {
  const {platform, screen, statusBar, systemChrome, appearance} = profile;
  const ios = platform === 'ios';
  const dark = statusBar.style === 'dark-content' ||
    (statusBar.style === 'default' && appearance === 'light');
  const color = dark ? (ios ? '#000000' : '#5f6368') : '#ffffff';
  const children = [];
  if (statusBar.visible) {
    children.push(React.createElement(Text, {key: 'clock', allowFontScaling: false,
      style: {position: 'absolute', left: ios ? 55 : 12, top: ios ? 20 : 3,
        color, fontSize: ios ? 17 : 14, lineHeight: ios ? 20 : 17,
        ...(ios ? {fontFamily: 'Mirage Clock', letterSpacing: -0.05} : {}),
        includeFontPadding: false}},
    systemChrome.time));
    children.push(...(ios ? iosStatus(color) : androidStatus(color)));
  }
  // The measured iOS simulator frame has no visible bottom indicator.
  if (!ios) {
    children.push(block((screen.width - 108) / 2, screen.height - 13, 108, 4, color, 2));
  }
  return React.createElement(View, {pointerEvents: 'none', accessible: false,
    style: {position: 'absolute', left: 0, top: 0, width: screen.width, height: screen.height,
      direction: 'ltr'}}, ...children);
};
