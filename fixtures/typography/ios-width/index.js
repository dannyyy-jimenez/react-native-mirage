import React from 'react';
import {Text, View} from 'react-native';

const specimens = [
  {id: 'intrinsic', content: 'office'},
  {id: 'soft-wrap', content: 'office space reserved'},
  {id: 'hard-break', content: 'office\nspace'},
  {id: 'mixed-breaks', content: 'office\nspace reserved late'},
  {id: 'center-soft-wrap', content: 'left center right', alignment: 'center'},
  {id: 'rtl-soft-wrap', content: 'مرحبا من محطة الشمال', direction: 'rtl', alignment: 'right'},
  {id: 'fractional-width', content: 'chime station signal', width: 117.8},
  {id: 'truncated', content: 'office space reserved', numberOfLines: 1},
];

function report(id, kind, value) {
  console.log('MIRAGE_IOS_WIDTH ' + JSON.stringify({id, kind, value}));
}

export default function IosWidth() {
  return (
    <View style={{backgroundColor: '#F5F8FC', flex: 1, padding: 16}}>
      {specimens.map(({id, content, direction, alignment, width = 118, numberOfLines}, index) => (
        <View key={id} style={{
          position: 'absolute',
          left: 20 + (index % 2) * 180,
          top: 80 + Math.floor(index / 2) * 170,
          width: 150,
        }}>
          <Text style={{fontFamily: 'DejaVu Sans', fontSize: 10, color: '#22304C'}}>{id}</Text>
          <View style={{width, alignItems: 'flex-start', backgroundColor: '#F0DCC0'}}>
            <Text
              nativeID={id}
              numberOfLines={numberOfLines}
              style={{
                fontFamily: 'DejaVu Sans',
                fontSize: 20,
                writingDirection: direction,
                textAlign: alignment,
                color: '#183658',
                backgroundColor: '#D1E8FC',
              }}
              onLayout={event => report(id, 'layout', event.nativeEvent.layout)}
              onTextLayout={event => report(id, 'lines', event.nativeEvent.lines)}
            >{content}</Text>
          </View>
        </View>
      ))}
    </View>
  );
}
