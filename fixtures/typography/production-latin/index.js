import React from 'react';
import {Text, TextInput, View} from 'react-native';

const sections = [
  {id: 'system', title: 'Profile details', fontFamily: undefined},
  {id: 'inter', title: 'Profile details', fontFamily: 'Inter'},
  {id: 'roboto', title: 'Profile details', fontFamily: 'Roboto'},
];
const alignments = ['top', 'center', 'bottom'];
const ink = '#142d55';

function emit(id, kind, value) {
  console.log('MIRAGE_PRODUCTION_TYPE ' + JSON.stringify({id, kind, value}));
}

function measured(id) {
  return {onLayout: event => emit(id, 'layout', event.nativeEvent.layout)};
}

function textStyle(fontFamily, fontSize) {
  return {fontFamily, fontSize, color: ink};
}

const field = {
  borderRadius: 6,
  borderWidth: 1,
  borderColor: '#b6c4d8',
  backgroundColor: '#ffffff',
  paddingHorizontal: 8,
  paddingVertical: 0,
};

export default function ProductionLatin() {
  return (
    <View style={{flex: 1, backgroundColor: '#f5f8fd'}}>
      {sections.map(({id, title, fontFamily}, index) => (
        <View key={id} style={{position: 'absolute', top: 92, left: 15 + 125 * index, width: 116}}>
          <Text style={{fontSize: 11}}>{id}</Text>
          <Text
            {...measured(id + '-wrap')}
            onTextLayout={event => emit(id + '-wrap', 'lines', event.nativeEvent.lines)}
            style={{...textStyle(fontFamily, 17), fontWeight: '600', lineHeight: 22}}
          >{title + ' and delivery'}</Text>
          <TextInput
            {...measured(id + '-placeholder')}
            value=""
            editable={false}
            placeholder="Enter name"
            placeholderTextColor={ink}
            underlineColorAndroid="transparent"
            style={{...field, ...textStyle(fontFamily, 15), height: 43, marginTop: 5}}
          />
          <TextInput
            {...measured(id + '-entered')}
            value="Emma Brooks"
            editable={false}
            underlineColorAndroid="transparent"
            style={{...field, ...textStyle(fontFamily, 15), height: 43, marginTop: 6}}
          />
        </View>
      ))}
      {alignments.map((alignment, index) => (
        <View key={alignment} style={{position: 'absolute', top: 350, left: 15 + 125 * index, width: 116}}>
          <Text style={{fontSize: 11}}>{alignment}</Text>
          <TextInput
            {...measured('align-' + alignment)}
            value={'North gate\nOffice 14'}
            multiline
            editable={false}
            underlineColorAndroid="transparent"
            style={{...field, ...textStyle('Inter', 15), height: 95, textAlignVertical: alignment}}
          />
        </View>
      ))}
      <View style={{position: 'absolute', top: 521, left: 15, width: 335, alignItems: 'flex-start', gap: 6}}>
        {['iiiiiiii', 'WWWWWWWW', '••••••••'].map((value, index) => (
          <TextInput
            key={index}
            {...measured('masked-' + index)}
            value={value}
            secureTextEntry={index < 2}
            editable={false}
            underlineColorAndroid="transparent"
            style={{...field, ...textStyle('Inter', 18), height: 42}}
          />
        ))}
      </View>
    </View>
  );
}
