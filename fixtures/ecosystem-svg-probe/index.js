// SPDX-License-Identifier: MIT
import * as React from 'react';
import {Platform, View, processColor} from 'react-native';
import SvgIos from './package/src/fabric/IOSSvgViewNativeComponent';
import SvgAndroid from './package/src/fabric/AndroidSvgViewNativeComponent';
import Path from './package/src/fabric/PathNativeComponent';

const Svg = Platform.OS === 'ios' ? SvgIos : SvgAndroid;

export default function SvgProbe() {
  return (
    <View style={{width: 24, height: 24, backgroundColor: '#fff'}}>
      <Svg bbWidth={24} bbHeight={24} vbWidth={24} vbHeight={24} style={{width: 24, height: 24}}>
        <Path d="M0 0 L24 0 L24 24 L0 24 Z" fill={{type: 0, payload: processColor('#f00')}} />
      </Svg>
    </View>
  );
}
