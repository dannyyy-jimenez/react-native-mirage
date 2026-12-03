const React = require('react');
const {I18nManager, Platform, TurboModuleRegistry, View} = require('react-native');
const ImportedPlatform = require('react-native/Libraries/Utilities/Platform').default;
const raw = TurboModuleRegistry.get('PlatformConstants')?.getConstants();
console.log('MIRAGE_PLATFORM_PROBE ' + JSON.stringify({
  jsIsRTL: I18nManager.isRTL,
  nativeIsRTL: TurboModuleRegistry.get('I18nManager')?.getConstants()?.isRTL ?? null,
  profileLocale: I18nManager.getConstants().localeIdentifier ?? null,
  intlDefaultLocale: globalThis.Intl?.DateTimeFormat().resolvedOptions().locale ?? null,
  profileOS: Platform.OS,
  profileVersion: Platform.Version,
  directModuleIsShared: ImportedPlatform === Platform,
  directModuleOS: ImportedPlatform?.OS,
  directModuleVersion: ImportedPlatform?.Version ?? null,
  hostVersion: raw?.Version ?? null,
  hostOsVersion: raw?.osVersion ?? null,
  hostUiMode: raw?.uiMode ?? null,
  statusBarManager: TurboModuleRegistry.get('StatusBarManager') != null,
  fabric: typeof global.nativeFabricUIManager?.createNode === 'function',
}));
exports.default = function Fixture() {
  return React.createElement(View, {style: {flex: 1, backgroundColor: '#365B7A'}},
    React.createElement(View, {style: {alignSelf: 'flex-start', backgroundColor: '#F5B041', width: 16, height: 16}}));
};
