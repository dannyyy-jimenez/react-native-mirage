import * as React from 'react';
import {useFonts} from 'expo-font';
import {Dimensions, PixelRatio, Platform, StatusBar} from 'react-native';
import Specimen from './Specimen';

const fonts = {
  MirageDejaVuRegular: require('./DejaVuSans.ttf'),
  MirageDejaVuBold: require('./DejaVuSans-Bold.ttf'),
};

const faces = {
  regular: {fontFamily: 'MirageDejaVuRegular'},
  bold: {fontFamily: 'MirageDejaVuBold'},
};

export default function App() {
  const [ready, error] = useFonts(fonts);
  React.useEffect(() => {
    if (!ready) return;
    console.log('MIRAGE_TYPE_PROFILE ' + JSON.stringify({
      platform: Platform.OS,
      version: Platform.Version,
      screen: Dimensions.get('screen'),
      window: Dimensions.get('window'),
      density: PixelRatio.get(),
      fontScale: PixelRatio.getFontScale(),
      fabric: typeof global.nativeFabricUIManager?.createNode === 'function',
      fonts: Object.keys(fonts),
    }));
  }, [ready]);
  if (error) throw error;
  if (!ready) return null;
  return (
    <>
      <StatusBar barStyle="dark-content" />
      <Specimen faces={faces} />
    </>
  );
}
