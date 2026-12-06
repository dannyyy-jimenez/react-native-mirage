// SPDX-License-Identifier: MIT
import * as React from 'react';
import {Image, View} from 'react-native';
import {SafeAreaProvider, SafeAreaView, useSafeAreaFrame, useSafeAreaInsets} from 'react-native-safe-area-context';

const metrics = {
  insets: {top: 7, right: 0, bottom: 0, left: 5},
  frame: {x: 0, y: 0, width: 120, height: 54},
};
const colors = {
  background: '#f5f1e9',
  top: '#c63044',
  bottom: '#1c815c',
  sibling: '#244dcb',
};
const tile = {width: 20, height: 20};

function Tiles() {
  const insets = useSafeAreaInsets();
  const frame = useSafeAreaFrame();
  if (insets.top !== metrics.insets.top || frame.width !== metrics.frame.width) {
    throw new Error('Fixture lost the provider metrics');
  }
  return (
    <SafeAreaView edges={['top', 'left']} style={{paddingTop: 3}}>
      <View style={[tile, {backgroundColor: colors.top}]} />
      <View style={[tile, {backgroundColor: colors.bottom}]} />
    </SafeAreaView>
  );
}

export default function EcosystemFixture() {
  return (
    <View style={{flex: 1, backgroundColor: colors.background}}>
      <View style={{height: 54, flexDirection: 'row'}}>
        <SafeAreaProvider initialMetrics={metrics} testID="ecosystem-provider">
          <Tiles />
        </SafeAreaProvider>
        <View style={{width: 40, backgroundColor: colors.sibling}} />
      </View>
      <Image
        accessibilityLabel="Metro registered density asset"
        source={require('./checker.png')}
        resizeMode="stretch"
        style={{width: 32, height: 32, margin: 4}}
      />
    </View>
  );
}
