import * as React from 'react';
import {Dimensions, PixelRatio, Platform, StatusBar} from 'react-native';
import {SafeAreaProvider, useSafeAreaFrame, useSafeAreaInsets} from 'react-native-safe-area-context';
import Sheet from './Sheet';
import suite from './suite.json';

function Reference() {
  const [page, setPage] = React.useState(0);
  const frame = useSafeAreaFrame();
  const insets = useSafeAreaInsets();
  React.useEffect(() => {
    console.log('MIRAGE_ANDROID_REFERENCE ' + JSON.stringify({
      platform: Platform.OS, apiLevel: Platform.Version,
      release: Platform.constants.Release,
      screen: Dimensions.get('screen'), window: Dimensions.get('window'), frame, insets,
      density: PixelRatio.get(), fontScale: PixelRatio.getFontScale(),
      fabric: typeof global.nativeFabricUIManager?.createNode === 'function',
    }));
  }, [frame, insets]);
  return (
    <>
      <StatusBar barStyle="dark-content" />
      <Sheet pageIndex={page} captureNativeSwitch onNext={() => setPage((page + 1) % suite.length)} />
    </>
  );
}

export default function App() {
  return <SafeAreaProvider><Reference /></SafeAreaProvider>;
}
