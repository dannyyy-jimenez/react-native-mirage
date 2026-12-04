import * as React from 'react';
import {Image, View} from 'react-native';
import fixture from './cases.json';
import {checker} from './asset.js';

const ink = '#183B70';
const gold = '#E9AC2D';
const position = {position: 'absolute'};
const rectangle = {...position, left: 16, top: 16, width: 112, height: 72};
const border = {borderColor: ink, borderWidth: 5, backgroundColor: gold};

function samples() {
  return {
    solid: <View style={[rectangle, {backgroundColor: ink}]} />,
    fractional: <View style={[rectangle, {
      left: 16.2, top: 16.2, width: 111.7, height: 72.2, backgroundColor: ink,
    }]} />,
    'solid-border': <View style={[rectangle, border]} />,
    'rounded-border': <View style={[rectangle, border, {
      borderBottomRightRadius: 27, borderTopLeftRadius: 21, borderTopRightRadius: 13,
    }]} />,
    'rounded-clip': (
      <View style={[rectangle, {overflow: 'hidden', borderRadius: 22, backgroundColor: ink}]}>
        <View style={[position, {left: 37, top: -8, width: 88, height: 92, backgroundColor: gold}]} />
      </View>
    ),
    'opacity-overlap': (
      <View style={[rectangle, {opacity: 0.55}]} needsOffscreenAlphaCompositing>
        <View style={[position, {left: 0, top: 0, width: 77, height: 55, backgroundColor: ink}]} />
        <View style={[position, {left: 33, top: 15, width: 77, height: 55, backgroundColor: gold}]} />
      </View>
    ),
    rotate: <View style={[rectangle, {
      left: 31, top: 27, width: 84, height: 49, backgroundColor: ink, transform: [{rotate: '13deg'}],
    }]} />,
    'image-cover': <Image resizeMode="cover" source={{uri: checker}} style={rectangle} />,
  };
}

export default function Specimen() {
  const content = samples();
  return (
    <View testID="mirage-raster-probe" style={{flex: 1, backgroundColor: fixture.background}}>
      {fixture.cases.map(({id, rectDp: [left, top, width, height]}) => (
        <View key={id} style={[position, {left, top, width, height}]}>
          {content[id]}
        </View>
      ))}
    </View>
  );
}
