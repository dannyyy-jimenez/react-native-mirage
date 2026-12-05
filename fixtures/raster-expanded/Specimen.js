import * as React from 'react';
import {Image, View} from 'react-native';
import fixture from './cases.json';
import {checker} from './asset';

const navy = '#183B70';
const gold = '#E9AC2D';
const position = {position: 'absolute'};
const box = {...position, left: 16, top: 16, width: 88, height: 66};
const border = {borderColor: navy, backgroundColor: gold};
const centeredSmallBox = {...position, left: 36, top: 23, width: 15, height: 12};
const image = {uri: checker};

function clip(backgroundColor, overflow) {
  return (
    <View style={[box, {backgroundColor, overflow, borderRadius: 22}]}>
      <View style={[position, {left: 22, top: -5, width: 76, height: 81, backgroundColor: gold}]} />
    </View>
  );
}

const tiles = {
  solid: <View style={[box, {backgroundColor: navy}]} />,
  'straight-border': <View style={[box, border, {borderWidth: 4}]} />,
  'rounded-fill': <View style={[box, {backgroundColor: navy, borderRadius: 22}]} />,
  'round-border-thin': <View style={[box, border, {borderRadius: 22, borderWidth: 2}]} />,
  'round-border-thick': <View style={[box, border, {borderRadius: 22, borderWidth: 8}]} />,
  'asymmetric-border': (
    <View style={[box, border, {
      borderTopLeftRadius: 27, borderTopRightRadius: 13, borderBottomRightRadius: 22, borderWidth: 4,
    }]} />
  ),
  'rounded-clip-transparent': clip('transparent', 'hidden'),
  'rounded-clip-background': clip(navy, 'hidden'),
  'rounded-overflow-visible': clip(navy, 'visible'),
  'cover-magnified': <Image resizeMode="cover" source={image} style={box} />,
  'contain-magnified': <Image resizeMode="contain" source={image} style={box} />,
  'stretch-magnified': <Image resizeMode="stretch" source={image} style={box} />,
  'cover-minified': <Image resizeMode="cover" source={image} style={centeredSmallBox} />,
  'contain-minified': <Image resizeMode="contain" source={image} style={centeredSmallBox} />,
  'stretch-minified': <Image resizeMode="stretch" source={image} style={centeredSmallBox} />,
};

export default function Specimen() {
  return (
    <View testID="mirage-raster-probe" style={{flex: 1, backgroundColor: fixture.background}}>
      {fixture.cases.map(({id, rectDp: [left, top, width, height]}) => (
        <View key={id} style={[position, {left, top, width, height}]}>
          {tiles[id]}
        </View>
      ))}
    </View>
  );
}
