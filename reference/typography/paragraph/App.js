import * as React from 'react';
import {useFonts} from 'expo-font';
import {Dimensions, PixelRatio, Platform, StatusBar} from 'react-native';
import Paragraph from './Paragraph';

const fonts = {
  'DejaVu Sans': require('./fonts/DejaVuSans.ttf'),
  'M PLUS 1p': require('./fonts/MPLUS1p-Regular.ttf'),
  'Noto Emoji': require('./fonts/NotoEmoji.ttf'),
};

export default function App() {
  const [ready, error] = useFonts(fonts);
  React.useEffect(() => {
    if (!ready) return;
    console.log('MIRAGE_PARAGRAPH_PROFILE ' + JSON.stringify({
      platform: Platform.OS,
      os: Platform.Version,
      reactNative: Platform.constants.reactNativeVersion,
      viewport: Dimensions.get('window'),
      screen: Dimensions.get('screen'),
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
      <Paragraph />
    </>
  );
}
