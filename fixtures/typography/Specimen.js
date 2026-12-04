import * as React from 'react';
import {StyleSheet, Text, View} from 'react-native';

const sample = 'Walk north past track four and take the ramp.';
const cases = [
  {id: 'wrap', value: sample, width: 108},
  {id: 'line-height', value: sample, width: 108, style: {lineHeight: 23}},
  {id: 'regular', value: 'Mirage Ag09', face: 'regular'},
  {id: 'bold', value: 'Mirage Ag09', face: 'bold'},
  {id: 'ligatures', value: 'office affinity'},
  {id: 'combining-marks', value: 'Cafe\u0301 A\u030A'},
  {id: 'arabic', value: 'محطة الشمال ٤'},
  {id: 'mixed-direction', value: 'North محطة ٤ / Z'},
  {id: 'long-word', value: 'northstationdepartures', width: 88},
  {id: 'no-font-padding', value: sample, width: 108, style: {includeFontPadding: false}},
];

function emit(caseId, event, payload) {
  console.log('MIRAGE_TYPE ' + JSON.stringify({caseId, event, payload}));
}

export default function Specimen({faces}) {
  return (
    <View style={styles.screen}>
      {cases.map(({id, value, face = 'regular', width = 155, style}, index) => (
        <View
          key={id}
          style={[styles.card, {left: index % 2 === 0 ? 10 : 205, top: 90 + Math.floor(index / 2) * 142}]}>
          <Text style={[styles.title, faces.regular]}>{id}</Text>
          <View style={styles.canvas}>
            <Text
              allowFontScaling={false}
              style={[styles.text, faces[face], {width}, style]}
              onLayout={({nativeEvent}) => emit(id, 'bounds', nativeEvent.layout)}
              onTextLayout={({nativeEvent}) => emit(id, 'lines', nativeEvent.lines)}>
              {value}
            </Text>
          </View>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {flex: 1, backgroundColor: '#F3F6FB'},
  card: {position: 'absolute', width: 187, height: 124, backgroundColor: '#FFFFFF'},
  title: {position: 'absolute', left: 10, top: 6, color: '#172442', fontSize: 12},
  canvas: {position: 'absolute', top: 26, left: 10, right: 10, bottom: 1},
  text: {color: '#172442', fontSize: 14},
});
