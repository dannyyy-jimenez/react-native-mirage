import * as React from 'react';
import {Dimensions, PixelRatio, Platform, StatusBar} from 'react-native';
import {
  SafeAreaProvider,
  useSafeAreaFrame,
  useSafeAreaInsets,
} from 'react-native-safe-area-context';
import Sheet from './Sheet';
import suite from './suite.json';

const capturePageUrl = process.env.EXPO_PUBLIC_MIRAGE_CAPTURE_PAGE_URL;

function Reference() {
  const [page, setPage] = React.useState(0);
  const frame = useSafeAreaFrame();
  const insets = useSafeAreaInsets();
  React.useEffect(() => {
    console.log(
      'MIRAGE_ANDROID_REFERENCE ' +
        JSON.stringify({
          platform: Platform.OS,
          apiLevel: Platform.Version,
          release: Platform.constants.Release,
          screen: Dimensions.get('screen'),
          window: Dimensions.get('window'),
          frame,
          insets,
          density: PixelRatio.get(),
          fontScale: PixelRatio.getFontScale(),
          fabric:
            typeof global.nativeFabricUIManager?.createNode === 'function',
        }),
    );
  }, [frame, insets]);
  React.useEffect(() => {
    if (!capturePageUrl) return;
    let active = true;
    let timer;
    async function readCapturePage() {
      try {
        const response = await fetch(capturePageUrl);
        if (response.ok) {
          const id = await response.text();
          const index = suite.findIndex((sheet) => sheet.id === id);
          if (active && index !== -1) setPage(index);
        }
      } catch {
        // The capture server starts after Expo Go launches the fixture.
      }
      if (active) timer = setTimeout(readCapturePage, 500);
    }
    readCapturePage();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, []);
  return (
    <>
      <StatusBar barStyle="dark-content" />
      <Sheet
        pageIndex={page}
        captureNativeSwitch
        onNext={() => setPage((previous) => (previous + 1) % suite.length)}
      />
    </>
  );
}

export default function App() {
  return (
    <SafeAreaProvider>
      <Reference />
    </SafeAreaProvider>
  );
}
