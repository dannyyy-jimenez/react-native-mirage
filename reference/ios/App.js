import * as React from 'react';
import {Appearance, Dimensions, PixelRatio, Platform, StatusBar, View} from 'react-native';
import {SafeAreaProvider, useSafeAreaFrame, useSafeAreaInsets} from 'react-native-safe-area-context';
import DeviceFixture from './DeviceFixture';

function Reference() {
  const insets = useSafeAreaInsets();
  const frame = useSafeAreaFrame();
  React.useEffect(() => {
    console.log('MIRAGE_REFERENCE ' + JSON.stringify({
      osVersion: Platform.Version, screen: Dimensions.get('screen'), window: Dimensions.get('window'),
      density: PixelRatio.get(), fontScale: PixelRatio.getFontScale(), frame, insets,
      appearance: Appearance.getColorScheme(), locale: Intl.DateTimeFormat().resolvedOptions().locale,
      fabric: typeof global.nativeFabricUIManager?.createNode === 'function',
    }));
  }, [frame, insets]);
  return <View testID="mirage-device-reference" style={{flex:1}}><StatusBar barStyle="light-content" /><DeviceFixture /></View>;
}
export default function App() {
  return <SafeAreaProvider><Reference /></SafeAreaProvider>;
}
