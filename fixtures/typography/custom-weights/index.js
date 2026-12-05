import * as React from 'react';
import {Text, View} from 'react-native';

const weights = ['400', '500', '600', '700'];
const names = {400: 'Lato-Regular', 500: 'Lato-Medium', 600: 'Lato-SemiBold', 700: 'Lato-Bold'};
const backgroundColor = '#F2F5F9';
const color = '#162B4D';
const sample = 'Wavy Øffi 07';

function face(weight, aliased) {
  return aliased
    ? {fontFamily: names[weight]}
    : {fontFamily: 'Lato', fontWeight: weight};
}

function emit(id, kind, value) {
  console.log('MIRAGE_LATO ' + JSON.stringify({id, kind, value}));
}

function Specimen({weight, index, aliased}) {
  const mode = aliased ? 'direct' : 'family';
  const id = mode + '-' + weight;
  return (
    <View style={{
      position: 'absolute', left: aliased ? 20 : 216, top: 100 + index * 118,
      width: 166, height: 94, backgroundColor: '#FFFFFF', padding: 8,
    }}>
      <Text style={{fontSize: 11, color}}>{id}</Text>
      <Text
        onLayout={event => emit(id, 'layout', event.nativeEvent.layout)}
        onTextLayout={event => emit(id, 'lines', event.nativeEvent.lines)}
        style={{fontSize: 24, color, ...(weight === 'mixed' ? {} : face(weight, aliased))}}>
        {weight === 'mixed'
          ? <><Text style={face('500', aliased)}>Go Øffi</Text><Text style={face('600', aliased)}> East 07</Text></>
          : sample}
      </Text>
    </View>
  );
}

export default function CustomWeights({includeDirectControls = false}) {
  const modes = includeDirectControls ? [true, false] : [false];
  return (
    <View testID="mirage-lato-probe" style={{flex: 1, backgroundColor}}>
      {[...weights, 'mixed'].flatMap((weight, index) =>
        modes.map(aliased => (
          <Specimen key={weight + aliased} weight={weight} index={index} aliased={aliased} />
        )))}
    </View>
  );
}
