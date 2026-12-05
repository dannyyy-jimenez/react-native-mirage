import * as React from 'react';
import {StatusBar} from 'react-native';
import {SafeAreaProvider} from 'react-native-safe-area-context';
import Sheet from './Sheet';
import suite from './suite.json';

export default function FidelityApp() {
  const [page, setPage] = React.useState(0);
  return (
    <SafeAreaProvider>
      <StatusBar barStyle="dark-content" />
      <Sheet
        pageIndex={page}
        captureNativeSwitch
        onNext={() => setPage((page + 1) % suite.length)}
      />
    </SafeAreaProvider>
  );
}
