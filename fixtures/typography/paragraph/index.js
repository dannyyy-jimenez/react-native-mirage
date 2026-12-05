import * as React from 'react';
import {Text, View} from 'react-native';
import manifest from './cases.json';

const slate = '#162B4D';
const style = {fontFamily: 'DejaVu Sans', fontSize: 20, color: slate};
const rtl = {writingDirection: 'rtl', textAlign: 'right'};
const ltr = {writingDirection: 'ltr', textAlign: 'left'};

const specimens = {
  'latin-ligatures': {
    content: 'office affine riffle',
  },
  'combining-marks': {
    content: 'A\u030A e\u0301 co\u0308te n\u0303',
  },
  'arabic-shaping': {
    style: rtl,
    content: 'مرحبا من محطة الشمال',
  },
  hebrew: {
    style: rtl,
    content: 'שלום בתחנת צפון',
  },
  'mixed-french-arabic': {
    style: ltr,
    content: <>Départ 07 — <Text style={{color: '#AF362A'}}>محطة شمال</Text> / voie 2</>,
  },
  'japanese-wrap': {
    style: {...ltr, fontFamily: 'M PLUS 1p'},
    content: '北口のホームから電車に乗ります。次の停車駅を確認します。',
  },
  'emoji-zwj': {
    style: {...ltr, fontFamily: 'Noto Emoji', fontSize: 23},
    content: '👩‍💻 👨‍👩‍👧‍👦',
  },
  'nested-attributes': {
    style: {...ltr, lineHeight: 29},
    content: <>Zone <Text style={{fontSize: 24, color: '#185F50'}}>11<Text style={{fontSize: 15}}>A</Text></Text> — <Text style={{letterSpacing: 0.8}}>north gate</Text></>,
  },
  'plain-holdout': {
    style: {...ltr, fontSize: 17},
    content: <>Lyon <Text style={{color: '#185F50'}}>Part-Dieu</Text> · 18:04</>,
  },
  'mixed-holdout': {
    style: ltr,
    content: <>A <Text style={{color: '#AF362A'}}>תחנה</Text> / محطة ٥ ABC</>,
  },
};

function emit(id, kind, value) {
  console.log('MIRAGE_PARAGRAPH ' + JSON.stringify({id, kind, value}));
}

export default function Paragraph() {
  const {x: padding, y: top, width, height} = manifest.regionDp;
  return (
    <View testID="mirage-paragraph-ready" style={{flex: 1, backgroundColor: '#F2F5F9'}}>
      <View style={{position: 'absolute', left: 20, top: 80, width: 8, height: 8, backgroundColor: '#18694C'}} />
      {manifest.cases.map(({id, x, y}) => {
        const specimen = specimens[id];
        return (
          <View key={id} style={{position: 'absolute', left: x, top: y, width: 166, height: 126, backgroundColor: 'white'}}>
            <Text style={{...style, position: 'absolute', left: padding, top: 6, fontSize: 11}}>{id}</Text>
            <View style={{position: 'absolute', left: padding, top, width, height, overflow: 'hidden'}}>
              <Text
                nativeID={id}
                style={{...style, ...specimen.style}}
                onLayout={event => emit(id, 'layout', event.nativeEvent.layout)}
                onTextLayout={event => emit(id, 'lines', event.nativeEvent.lines)}>
                {specimen.content}
              </Text>
            </View>
          </View>
        );
      })}
    </View>
  );
}
