import * as React from 'react';
import {useFonts} from 'expo-font';
import {Dimensions, PixelRatio, Platform, StatusBar} from 'react-native';
import CustomWeights from './CustomWeights';

const fonts = {
  MirageLato400: require('./Lato-Regular.ttf'),
  MirageLato500: require('./Lato-Medium.ttf'),
  MirageLato600: require('./Lato-SemiBold.ttf'),
  MirageLato700: require('./Lato-Bold.ttf'),
};

export default function App() {
  const [ready, error] = useFonts(fonts);
  React.useEffect(() => {
    if (!ready) return;
    console.log('MIRAGE_LATO_PROFILE ' + JSON.stringify({
      platform: Platform.OS, os: Platform.Version, reactNative: Platform.constants.reactNativeVersion,
      screen: Dimensions.get('screen'), density: PixelRatio.get(),
      fontScale: PixelRatio.getFontScale(), fabric: typeof global.nativeFabricUIManager?.createNode === 'function',
    }));
  }, [ready]);
  if (error) throw error;
  if (!ready) return null;
  return (
    <>
      <StatusBar barStyle="dark-content" />
      <CustomWeights includeDirectControls />
    </>
  );
}
