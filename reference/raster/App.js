import * as React from 'react';
import {Dimensions, PixelRatio, Platform, StatusBar} from 'react-native';
import Specimen from './Specimen';

export default function App() {
  React.useEffect(() => {
    console.log('MIRAGE_RASTER_PROFILE ' + JSON.stringify({
      os: Platform.Version,
      reactNative: Platform.constants.reactNativeVersion,
      screen: Dimensions.get('screen'),
      window: Dimensions.get('window'),
      pixelDensity: PixelRatio.get(),
      fabric: typeof global.nativeFabricUIManager?.createNode === 'function',
    }));
  }, []);
  return (
    <>
      <StatusBar barStyle="dark-content" />
      <Specimen />
    </>
  );
}
